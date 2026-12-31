"""aiosd: the AIOS AI system service.

Owns the language model and the llama.cpp runtime. Apps reach it over the system D-Bus
(org.aios.Assistant). The service runs without network access (systemd PrivateNetwork=yes);
llama-server listens on loopback inside that private namespace only. The model loads on the
first request and unloads after a few idle minutes so an 8 GB machine stays smooth.
"""
import hashlib, http.client, json, os, shutil, signal, subprocess, sys, threading, time, uuid
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib
from .common import BUS_NAME, OBJ_PATH, IFACE, MODELS_DIR, system_config, fix_alphabet, bus_type
from .prompts import system_prompt, INTENT_SCHEMA

STATE_DIR = os.environ.get("STATE_DIRECTORY", "/var/lib/aiosd")
RUNTIME_BINS = [os.environ.get("AIOS_LLAMA_SERVER", "/usr/lib/aios/runtime/bin/llama-server"), "llama-server"]

XML = f"""<node><interface name="{IFACE}">
  <method name="Ask"><arg type="s" name="messages_json" direction="in"/><arg type="s" name="language" direction="in"/>
    <arg type="s" name="mode" direction="in"/><arg type="s" name="request_id" direction="out"/></method>
  <method name="Cancel"><arg type="s" name="request_id" direction="in"/></method>
  <method name="Status"><arg type="a{{sv}}" name="status" direction="out"/></method>
  <method name="Unload"/>
  <signal name="Chunk"><arg type="s" name="request_id"/><arg type="s" name="text"/></signal>
  <signal name="Finished"><arg type="s" name="request_id"/><arg type="s" name="text"/></signal>
  <signal name="Failed"><arg type="s" name="request_id"/><arg type="s" name="code"/></signal>
</interface></node>"""


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def mem_kb(field):
    with open("/proc/meminfo") as f:
        for line in f:
            if line.startswith(field + ":"):
                return int(line.split()[1])
    return 0


def load_manifest():
    try:
        with open(os.path.join(MODELS_DIR, "manifest.json"), encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {"llm": []}


def pick_model(conf):
    """The configured model, or by installed RAM: the biggest one whose min_ram_gb fits."""
    models = [m for m in load_manifest().get("llm", []) if os.path.exists(os.path.join(MODELS_DIR, m["file"]))]
    if not models:
        return None
    name = conf.get("model", "name")
    for m in models:
        if m["name"] == name:
            return m
    ram_gb = mem_kb("MemTotal") / 1048576
    fitting = [m for m in models if m.get("min_ram_gb", 0) <= ram_gb + 0.5] or models
    return max(fitting, key=lambda m: m.get("min_ram_gb", 0))


def verified(path, sha256):
    """Check the model file against its SHA-256 once; remember the result by inode, size and mtime."""
    st = os.stat(path)
    key = f"{st.st_ino}:{st.st_size}:{int(st.st_mtime)}"
    cache = os.path.join(STATE_DIR, "verified.json")
    try:
        with open(cache) as f:
            done = json.load(f)
    except (OSError, ValueError):
        done = {}
    if done.get(path) == key:
        return True
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(8 << 20), b""):
            h.update(b)
    if h.hexdigest() != sha256:
        return False
    done[path] = key
    try:
        with open(cache + ".tmp", "w") as f:
            json.dump(done, f)
        os.replace(cache + ".tmp", cache)
    except OSError:
        pass
    return True


class Runtime:
    """Starts llama-server on demand and stops it when idle."""

    def __init__(self, conf):
        self.conf = conf
        self.port = conf.getint("service", "port")
        self.proc = None
        self.model = None
        self.last_used = 0.0
        self.lock = threading.Lock()

    def running(self):
        return self.proc is not None and self.proc.poll() is None

    def ensure(self):
        with self.lock:
            self.last_used = time.time()
            if self.running():
                return None
            m = pick_model(self.conf)
            if not m:
                return "no-model"
            path = os.path.join(MODELS_DIR, m["file"])
            need_kb = int(m.get("ram_mb", 3200)) * 1024
            if mem_kb("MemAvailable") < need_kb:
                return "no-memory"
            if not verified(path, m["sha256"]):
                log("model checksum mismatch:", path)
                return "model-check-failed"
            exe = next((b for b in RUNTIME_BINS if shutil.which(b)), None)
            if not exe:
                return "no-runtime"
            threads = self.conf.getint("model", "threads") or max(2, min(8, (os.cpu_count() or 4) // 2))
            args = [exe, "-m", path, "--host", "127.0.0.1", "--port", str(self.port),
                    "-c", self.conf.get("model", "context"), "-t", str(threads),
                    "--parallel", "1", "--no-webui"]
            # CPU only: it works on every computer, makes no GPU noise or heat, and cannot fail on a driver.
            args += ["--device", "none", "-ngl", "0"]
            log("starting", " ".join(args))
            self.proc = subprocess.Popen(args, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, start_new_session=True)
            self.model = m
            deadline = time.time() + 180
            while time.time() < deadline:
                if self.proc.poll() is not None:
                    err = self.proc.stderr.read().decode(errors="replace")[-2000:]
                    log("llama-server exited:", err)
                    self.proc = None
                    return "model-load-failed"
                try:
                    c = http.client.HTTPConnection("127.0.0.1", self.port, timeout=2)
                    c.request("GET", "/health")
                    if c.getresponse().status == 200:
                        return None
                except OSError:
                    pass
                time.sleep(0.5)
            self.stop()
            return "model-load-failed"

    def stop(self):
        with self.lock:
            if self.running():
                os.killpg(self.proc.pid, signal.SIGTERM)
                try:
                    self.proc.wait(10)
                except subprocess.TimeoutExpired:
                    os.killpg(self.proc.pid, signal.SIGKILL)
            self.proc = None

    def idle_check(self):
        if self.running() and time.time() - self.last_used > self.conf.getint("service", "idle_unload_seconds"):
            log("unloading model after idle time")
            self.stop()
        return True


class Service:
    def __init__(self):
        self.conf = system_config()
        self.rt = Runtime(self.conf)
        self.gen_lock = threading.Lock()
        self.cancelled = set()
        self.conn = None

    # -- D-Bus plumbing
    def on_bus(self, conn, name):
        self.conn = conn
        node = Gio.DBusNodeInfo.new_for_xml(XML)
        conn.register_object(OBJ_PATH, node.interfaces[0], self.on_call, None, None)

    def caller_uid(self, sender):
        r = self.conn.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus",
                                "GetConnectionUnixUser", GLib.Variant("(s)", (sender,)), GLib.VariantType("(u)"),
                                Gio.DBusCallFlags.NONE, -1, None)
        return r.unpack()[0]

    def emit(self, dest, name, *args):
        GLib.idle_add(lambda: (self.conn.emit_signal(dest, OBJ_PATH, IFACE, name,
                                                     GLib.Variant("(" + "s" * len(args) + ")", args)), False)[1])

    def on_call(self, conn, sender, path, iface, method, params, inv):
        try:
            uid = self.caller_uid(sender)
            if uid != 0 and uid < 1000 and os.environ.get("AIOS_BUS") != "session":
                inv.return_dbus_error("org.aios.Assistant.Error.Denied", "not allowed")
                return
            if method == "Ask":
                messages_json, lang, mode = params.unpack()
                rid = uuid.uuid4().hex
                threading.Thread(target=self.generate, args=(sender, rid, messages_json, lang, mode), daemon=True).start()
                inv.return_value(GLib.Variant("(s)", (rid,)))
            elif method == "Cancel":
                self.cancelled.add(params.unpack()[0])
                inv.return_value(None)
            elif method == "Unload":
                threading.Thread(target=self.rt.stop, daemon=True).start()
                inv.return_value(None)
            elif method == "Status":
                m = self.rt.model or pick_model(self.conf) or {}
                st = {"loaded": GLib.Variant("b", self.rt.running()),
                      "model": GLib.Variant("s", m.get("label", m.get("name", ""))),
                      "model_size": GLib.Variant("t", int(m.get("size", 0))),
                      "memory_limit": GLib.Variant("t", self.memory_limit()),
                      "idle_unload_seconds": GLib.Variant("u", self.conf.getint("service", "idle_unload_seconds")),
                      "offline": GLib.Variant("b", True)}
                inv.return_value(GLib.Variant("(a{sv})", (st,)))
        except Exception as e:  # never let one bad call stop the service
            log("call failed:", repr(e))
            inv.return_dbus_error("org.aios.Assistant.Error.Failed", str(e))

    @staticmethod
    def memory_limit():
        try:
            with open("/sys/fs/cgroup" + open("/proc/self/cgroup").read().split("::")[-1].strip() + "/memory.max") as f:
                v = f.read().strip()
            return 0 if v == "max" else int(v)
        except (OSError, ValueError):
            return 0

    # -- generation
    def generate(self, dest, rid, messages_json, lang, mode):
        try:
            msgs = json.loads(messages_json)
            assert isinstance(msgs, list)
        except Exception:
            self.emit(dest, "Failed", rid, "bad-request")
            return
        try:
            err = self.rt.ensure()
        except Exception as e:
            log("could not start the model:", repr(e))
            err = "model-load-failed"
        if err:
            self.emit(dest, "Failed", rid, err)
            return
        body = {"messages": [{"role": "system", "content": system_prompt(mode, lang)}] +
                            [{"role": m.get("role", "user"), "content": str(m.get("content", ""))[:16000]} for m in msgs[-12:]],
                "temperature": 0.2 if mode != "chat" else 0.5, "max_tokens": 1024, "cache_prompt": True}
        if mode == "intent":
            body["response_format"] = {"type": "json_schema", "json_schema": {"name": "intent", "schema": INTENT_SCHEMA}}
            body["max_tokens"] = 200
        else:
            body["stream"] = True
        with self.gen_lock:
            raw = ""
            sent = 0
            try:
                c = http.client.HTTPConnection("127.0.0.1", self.rt.port, timeout=300)
                c.request("POST", "/v1/chat/completions", json.dumps(body), {"Content-Type": "application/json"})
                r = c.getresponse()
                if r.status != 200:
                    self.emit(dest, "Failed", rid, "model-error")
                    return
                if mode == "intent":
                    raw = json.loads(r.read())["choices"][0]["message"]["content"]
                    self.emit(dest, "Finished", rid, raw)
                    return
                for line in r:
                    if rid in self.cancelled:
                        self.cancelled.discard(rid)
                        c.close()
                        self.emit(dest, "Failed", rid, "cancelled")
                        return
                    line = line.strip()
                    if not line.startswith(b"data:"):
                        continue
                    data = line[5:].strip()
                    if data == b"[DONE]":
                        break
                    try:
                        delta = json.loads(data)["choices"][0]["delta"].get("content") or ""
                    except (ValueError, KeyError, IndexError):
                        continue
                    raw += delta
                    shown = fix_alphabet(raw, lang)
                    safe = len(shown) - 3          # hold back a few letters: "s" may still become "ş"
                    if safe > sent:
                        self.emit(dest, "Chunk", rid, shown[sent:safe])
                        sent = safe
                    self.rt.last_used = time.time()
                final = fix_alphabet(raw, lang)
                if len(final) > sent:
                    self.emit(dest, "Chunk", rid, final[sent:])
                self.emit(dest, "Finished", rid, final)
            except OSError as e:
                log("generation failed:", repr(e))
                self.emit(dest, "Failed", rid, "model-error")
            finally:
                self.rt.last_used = time.time()


def main():
    os.makedirs(STATE_DIR, exist_ok=True)
    svc = Service()
    Gio.bus_own_name(bus_type(), BUS_NAME, Gio.BusNameOwnerFlags.NONE, svc.on_bus, None,
                     lambda *a: (log("could not own", BUS_NAME), loop.quit()))
    GLib.timeout_add_seconds(30, svc.rt.idle_check)
    loop = GLib.MainLoop()
    for s in (signal.SIGTERM, signal.SIGINT):
        GLib.unix_signal_add(GLib.PRIORITY_DEFAULT, s, lambda: (svc.rt.stop(), loop.quit(), False)[-1])
    loop.run()


if __name__ == "__main__":
    main()
