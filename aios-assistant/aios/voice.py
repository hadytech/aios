"""aios-voice: the owner-only voice assistant (systemd user service, session D-Bus org.aios.Voice).

Flow for every command:
  shortcut (Super+Alt+Space) or wake word  ->  record until the speaker stops
  ->  voice match against the owner's voiceprint (ECAPA model, cosine similarity)
  ->  replay check  ->  speech to text (whisper.cpp)  ->  intent (local rules, then aiosd)
  ->  action by level  ->  spoken and shown reply  ->  log line.

Levels: everyday actions (open an app, volume, media, settings panels, questions) need a
voice match. Personal actions (anything that runs a command) also need an unlocked screen
and a click on the screen. Protected actions (passwords, sudo, deleting, firewall,
encryption, attack tools, the voiceprint) are never done by voice.
"""
import base64, datetime, hashlib, json, os, re, shutil, subprocess, sys, tempfile, threading, time, wave
import numpy as np
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib
from .common import _, N_, MODELS_DIR, answer_language, user_dir, user_settings, system_language, fix_alphabet
from . import intents

SR = 16000
BUS = "org.aios.Voice"
PATH = "/org/aios/Voice"
IFACE = "org.aios.Voice1"
RUNTIME = "/usr/lib/aios/runtime/bin"
XML = f"""<node><interface name="{IFACE}">
 <method name="Status"><arg type="a{{sv}}" direction="out"/></method>
 <method name="Listen"/>
 <method name="EnrollStart"><arg type="as" direction="out"/></method>
 <method name="EnrollRecord"><arg type="u" direction="in"/><arg type="b" direction="out"/><arg type="s" direction="out"/></method>
 <method name="EnrollFinish"><arg type="b" direction="out"/><arg type="s" direction="out"/></method>
 <method name="DeleteVoiceprint"/>
 <method name="RecentLog"><arg type="u" direction="in"/><arg type="as" direction="out"/></method>
 <signal name="StateChanged"><arg type="s" name="state"/><arg type="s" name="text"/></signal>
</interface></node>"""

ENROLL_SENTENCES = {
    "uz@xorazm": ["Män bu kompyuterning egäsi.", "Bügün hava yaxşı, işlärim köp.", "Xiva, Urganç vä Hazarasp Xorazmdä.",
                  "Bir, iki, üç, dört, beş, altı, yeddi, säkkiz.", "Aqıllı yordamçı, mening avazımnı tanı."],
    "uz": ["Men bu kompyuterning egasiman.", "Bugun havo yaxşi, işlarim köp.", "Toşkent, Samarqand va Buxoro Özbekistonda.",
           "Bir, ikki, uç, tört, beş, olti, yetti, sakkiz.", "Aqlli yordamçi, mening ovozimni tani."],
    "tk": ["Men bu kompýuteriň eýesi.", "Şu gün howa gowy, işim köp.", "Aşgabat, Daşoguz we Mary Türkmenistanda.",
           "Bir, iki, üç, dört, bäş, alty, ýedi, sekiz.", "Akylly kömekçi, meniň sesimi tanaý."],
}


def now():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")


def notify(summary, body=""):
    try:
        Gio.bus_get_sync(Gio.BusType.SESSION, None).call_sync(
            "org.freedesktop.Notifications", "/org/freedesktop/Notifications", "org.freedesktop.Notifications", "Notify",
            GLib.Variant("(susssasa{sv}i)", ("AIOS", 0, "org.aios.Assistant", summary, body, [], {}, 5000)),
            None, Gio.DBusCallFlags.NONE, 2000, None)
    except GLib.Error:
        pass


def screen_locked():
    try:
        r = Gio.bus_get_sync(Gio.BusType.SESSION, None).call_sync(
            "org.gnome.ScreenSaver", "/org/gnome/ScreenSaver", "org.gnome.ScreenSaver", "GetActive",
            None, GLib.VariantType("(b)"), Gio.DBusCallFlags.NONE, 2000, None)
        return r.unpack()[0]
    except GLib.Error:
        return True  # if we cannot tell, treat it as locked


# ---------------------------------------------------------------- audio
def record(max_seconds=8.0, silence=0.9, min_seconds=0.8):
    """Record from the default microphone until the speaker pauses. Returns float32 mono 16 kHz."""
    cmd = ["pw-record", "--rate", str(SR), "--channels", "1", "--format", "s16", "-"]
    if not shutil.which("pw-record"):
        cmd = ["parecord", "--raw", "--rate", str(SR), "--channels", "1", "--format", "s16le"]
    p = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
    chunks, quiet, started, t0 = [], 0.0, False, time.time()
    noise = None
    try:
        while time.time() - t0 < max_seconds:
            b = p.stdout.read(SR // 10 * 2)  # 100 ms
            if not b:
                break
            x = np.frombuffer(b, dtype="<i2").astype(np.float32) / 32768.0
            chunks.append(x)
            rms = float(np.sqrt(np.mean(x * x)) + 1e-9)
            if noise is None or len(chunks) <= 3:
                noise = rms if noise is None else min(noise, rms)
                continue
            loud = rms > max(0.012, noise * 3.0)
            if loud:
                started, quiet = True, 0.0
            elif started:
                quiet += 0.1
                if quiet >= silence and time.time() - t0 >= min_seconds:
                    break
    finally:
        p.terminate()
        try:
            p.wait(2)
        except subprocess.TimeoutExpired:
            p.kill()
    wav = np.concatenate(chunks) if chunks else np.zeros(0, np.float32)
    return wav if started else np.zeros(0, np.float32)


def write_wav(path, wav):
    with wave.open(path, "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
        w.writeframes((np.clip(wav, -1, 1) * 32767).astype("<i2").tobytes())


# ---------------------------------------------------------------- voice match
class SpeakerModel:
    def __init__(self):
        import onnxruntime as ort
        man = json.load(open(os.path.join(MODELS_DIR, "manifest.json"), encoding="utf-8"))
        m = man["speaker"]
        path = os.path.join(MODELS_DIR, m["file"])
        self.check(path, m["sha256"])
        so = ort.SessionOptions()
        so.intra_op_num_threads = 2
        self.s = ort.InferenceSession(path, so, providers=["CPUExecutionProvider"])
        self.inp = self.s.get_inputs()
        self.raw = len(self.inp[0].shape) == 2   # (batch, samples) or (batch, frames, 80)

    @staticmethod
    def check(path, sha):
        h = hashlib.sha256()
        with open(path, "rb") as f:
            for b in iter(lambda: f.read(8 << 20), b""):
                h.update(b)
        if h.hexdigest() != sha:
            raise RuntimeError("voice model checksum mismatch")

    def embed(self, wav):
        if self.raw:
            feeds = {self.inp[0].name: wav[None, :].astype(np.float32)}
        else:
            from .fbank import fbank
            feeds = {self.inp[0].name: fbank(wav)[None, :, :]}
        for extra in self.inp[1:]:       # optional relative-length input
            feeds[extra.name] = np.ones((1,), np.float32)
        e = np.asarray(self.s.run(None, feeds)[0], dtype=np.float32).reshape(-1)
        return e / (np.linalg.norm(e) + 1e-9)


class Voiceprint:
    """The owner's voiceprint, encrypted with a key kept in the login keyring."""
    path = property(lambda self: os.path.join(user_dir("data"), "voiceprint.bin"))

    @staticmethod
    def _key(create=False):
        attrs = ["application", "org.aios.Voice", "item", "voiceprint-key"]
        try:
            k = subprocess.run(["secret-tool", "lookup"] + attrs, capture_output=True, text=True, timeout=10).stdout.strip()
            if k or not create:
                return base64.b64decode(k) if k else None
            k = base64.b64encode(os.urandom(32)).decode()
            subprocess.run(["secret-tool", "store", "--label=AIOS voiceprint key"] + attrs, input=k, text=True, check=True, timeout=10)
            return base64.b64decode(k)
        except (OSError, subprocess.SubprocessError, ValueError):
            return None

    def save(self, emb):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        key = self._key(create=True)
        if key is None:
            raise RuntimeError("keyring unavailable")
        nonce = os.urandom(12)
        data = nonce + AESGCM(key).encrypt(nonce, emb.astype(np.float32).tobytes(), b"aios-voiceprint-v1")
        fd = os.open(self.path + ".tmp", os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
        with os.fdopen(fd, "wb") as f:
            f.write(data)
        os.replace(self.path + ".tmp", self.path)

    def load(self):
        from cryptography.hazmat.primitives.ciphers.aead import AESGCM
        try:
            data = open(self.path, "rb").read()
        except OSError:
            return None
        key = self._key()
        if key is None:
            return None
        try:
            raw = AESGCM(key).decrypt(data[:12], data[12:], b"aios-voiceprint-v1")
        except Exception:
            return None
        return np.frombuffer(raw, dtype=np.float32)

    def delete(self):
        try:
            with open(self.path, "r+b") as f:
                f.write(os.urandom(os.path.getsize(self.path)))
            os.remove(self.path)
        except OSError:
            pass
        subprocess.run(["secret-tool", "clear", "application", "org.aios.Voice", "item", "voiceprint-key"],
                       capture_output=True, timeout=10)


# ---------------------------------------------------------------- speech
ASR_PACK = {"uz": "uz", "uz@xorazm": "uz", "tk": "tk"}   # Khorezmian is heard with the Uzbek model by default
ASR_CONTEXT = ("aç och aç açing oching yap yop ovoz ses avaz kötär päsäyt öçir keyingi oldingi pauza davom "
               "terminal brauzer fayllar sazlamalar sozlamalar yordamçı yordamçi kömekçi wifi bluetooth")


def manifest():
    with open(os.path.join(MODELS_DIR, "manifest.json"), encoding="utf-8") as f:
        return json.load(f)


def transcribe(wav, lang):
    """Speech to text with TinyASR (Telegram, GPL-3.0): small (about 46 MB in memory), fast, and the
    strongest open model for Uzbek and Turkmen. Whisper is used only if TinyASR is missing."""
    man = manifest()
    asr = os.path.join(RUNTIME, "aios-asr")
    s = user_settings()
    pack = ASR_PACK.get(lang, "uz")
    if lang == "uz@xorazm":
        pack = s.get("stt_language_xorazm", "uz")
    packs = {m["lang"]: m for m in man.get("asr", [])}
    with tempfile.TemporaryDirectory(prefix="aios-voice-") as d:
        f = os.path.join(d, "in.wav")
        write_wav(f, wav)
        if os.path.exists(asr) and pack in packs and "vad" in man:
            model = os.path.join(MODELS_DIR, packs[pack]["file"])
            vad = os.path.join(MODELS_DIR, man["vad"]["file"])
            r = subprocess.run([asr, "-m", model, "-v", vad, "-l", pack, "-t", str(min(4, os.cpu_count() or 2)),
                                "-c", ASR_CONTEXT, f], capture_output=True, text=True, timeout=30)
            if r.returncode == 0:
                return fix_alphabet(" ".join(r.stdout.split()), "uz" if pack == "uz" else "tk").strip()
        exe = os.path.join(RUNTIME, "whisper-cli")
        if "stt" in man and os.path.exists(exe):
            model = os.path.join(MODELS_DIR, man["stt"]["file"])
            r = subprocess.run([exe, "-m", model, "-f", f, "-l", pack, "-nt", "-np"], capture_output=True, text=True, timeout=60)
            return fix_alphabet(" ".join(r.stdout.split()), lang).strip()
    return None


TTS_VOICE = {"uz": "uz", "uz@xorazm": "tk", "tk": "tk"}


def speak(text, lang):
    if not text or not user_settings().get("spoken_replies", True):
        return
    text = re.sub(r"```.*?```", "", text, flags=re.S)[:600]
    piper = os.path.join(RUNTIME, "piper")
    voice = os.path.join(MODELS_DIR, f"piper-{lang}.onnx")
    if os.path.exists(piper) and os.path.exists(voice):
        p1 = subprocess.Popen([piper, "-m", voice, "--output-raw"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL)
        p2 = subprocess.Popen(["pw-play", "--rate", "22050", "--channels", "1", "--format", "s16", "-"], stdin=p1.stdout)
        p1.stdin.write(text.encode()); p1.stdin.close(); p2.wait(60)
    elif shutil.which("espeak-ng"):
        speed = int(160 * float(user_settings().get("speaking_speed", 1.0)))
        subprocess.run(["espeak-ng", "-v", TTS_VOICE.get(lang, "uz"), "-s", str(speed), text], timeout=60)


# ---------------------------------------------------------------- the service
class VoiceService:
    def __init__(self):
        self.lock = threading.Lock()
        self.model = None
        self.vp = Voiceprint()
        self.enroll = []
        self.recent = []            # (time, embedding, audio hash) of recent commands, for the replay check
        self.conn = None
        self.ai = None

    def speaker(self):
        if self.model is None:
            self.model = SpeakerModel()
        return self.model

    def log(self, heard, score, action, result):
        line = {"time": now(), "heard": heard, "score": round(float(score), 3), "action": action, "result": result}
        with open(os.path.join(user_dir("state"), "voice-log.jsonl"), "a", encoding="utf-8") as f:
            f.write(json.dumps(line, ensure_ascii=False) + "\n")

    def state(self, s, text=""):
        if self.conn:
            GLib.idle_add(lambda: (self.conn.emit_signal(None, PATH, IFACE, "StateChanged", GLib.Variant("(ss)", (s, text))), False)[1])

    # -- the command pipeline
    def listen(self):
        if not self.lock.acquire(blocking=False):
            return
        try:
            self._listen()
        except Exception as e:
            print("voice command failed:", repr(e), file=sys.stderr, flush=True)
            self.state("idle")
        finally:
            self.lock.release()

    def _listen(self):
        lang = answer_language()
        owner = self.vp.load()
        if owner is None:
            notify(_("Voice Assistant"), _("Set Up Voice Match"))
            self.log("", 0, "-", "no voiceprint")
            return
        self.state("listening", _("Listening…"))
        wav = record()
        if len(wav) < SR // 2:
            self.state("idle"); return
        emb = self.speaker().embed(wav)
        score = float(np.dot(emb, owner))
        threshold = float(user_settings().get("voice_threshold", 0.35))
        if score < threshold:
            self.state("idle", _("Voice not recognized. Command ignored."))
            notify(_("Voice not recognized. Command ignored."))
            self.log("", score, "-", "not the owner")
            return
        q = np.round(wav[: len(wav) // 1600 * 1600].reshape(-1, 1600).std(axis=1), 3).tobytes()
        h = hashlib.sha256(q).hexdigest()
        t = time.time()
        self.recent = [r for r in self.recent if t - r[0] < 3600]
        if any(r[2] == h or float(np.dot(r[1], emb)) > 0.995 for r in self.recent):
            self.state("idle", _("This sounded like a recording. Command ignored."))
            notify(_("This sounded like a recording. Command ignored."))
            self.log("", score, "-", "replay")
            return
        self.recent.append((t, emb, h))
        self.state("thinking", _("Thinking…"))
        text = transcribe(wav, lang)
        if not text:
            self.state("idle"); self.log("", score, "-", "nothing heard"); return
        self.state("heard", text)
        intent = intents.match(text) or self.ask_intent(text, lang)
        self.act(intent, text, score, lang)

    def ask_intent(self, text, lang):
        from .client import Assistant
        self.ai = self.ai or Assistant()
        out, err = self.ai.ask_sync([{"role": "user", "content": text}], lang, "intent", timeout=60)
        try:
            return json.loads(out) if not err else {"action": "ask", "args": {"question": text}}
        except ValueError:
            return {"action": "ask", "args": {"question": text}}

    def act(self, intent, heard, score, lang):
        action, args = intent.get("action", "none"), intent.get("args") or {}
        if not intents.is_safe(heard, allow_mute=(action == "volume")):
            action = "protected"   # the model's reading never overrides the word check
        if action not in intents.LEVEL:
            action = "protected"
        level = intents.LEVEL.get(action, "protected")
        locked = screen_locked()
        if level == "protected":
            msg = _("Refused: %s") % heard
            self.say(_("I can't do this by voice. Do it on the screen."), lang)
            notify(msg); self.log(heard, score, action, "refused"); return
        if level == "personal" and locked:
            self.say(_("Unlock the screen to do this"), lang)
            self.log(heard, score, action, "locked"); return
        if locked and action != "ask":
            self.say(_("Unlock the screen to do this"), lang)
            self.log(heard, score, action, "locked"); return
        ok, reply = intents.perform(action, args, lang)
        if action == "ask":
            reply = self.answer(args.get("question") or heard, lang)
        elif action == "run_command":
            # never run by voice: show it in the assistant window, where the user clicks to run
            subprocess.Popen(["aios-assistant", "--explain", args.get("command", heard)], start_new_session=True)
            reply = _("The command is on the screen. Check it before you run it.")
        if not reply:
            reply = intent.get("say") or (_("Done: %s") % heard if ok else _("Refused: %s") % heard)
        self.say(fix_alphabet(reply, lang), lang)
        self.log(heard, score, action, "done" if ok else "failed")

    def answer(self, question, lang):
        from .client import Assistant, error_text
        self.ai = self.ai or Assistant()
        out, err = self.ai.ask_sync([{"role": "user", "content": question + "\n\n" + _("(Answer in two or three short spoken sentences.)")}], lang, "chat", timeout=120)
        return error_text(err) if err else out

    def say(self, text, lang):
        self.state("speaking", text)
        notify(_("Voice Assistant"), text)
        speak(text, lang)
        self.state("idle")

    # -- enrolment
    def enroll_record(self, i):
        sents = ENROLL_SENTENCES.get(system_language(), ENROLL_SENTENCES["uz@xorazm"])
        if i >= len(sents):
            return False, ""
        wav = record(max_seconds=8.0, silence=1.2, min_seconds=1.5)
        if len(wav) < int(SR * 1.2):
            return False, _("I could not hear you. Please try again closer to the microphone.")
        e = self.speaker().embed(wav)
        if self.enroll and float(np.dot(e, np.mean(self.enroll, axis=0) / np.linalg.norm(np.mean(self.enroll, axis=0)))) < 0.5:
            return False, _("That did not sound like the same voice. Please try again.")
        self.enroll = self.enroll[:i] + [e]
        return True, ""

    def enroll_finish(self):
        if len(self.enroll) < 3:
            return False, _("Please try again")
        m = np.mean(self.enroll, axis=0)
        m = m / np.linalg.norm(m)
        self_scores = [float(np.dot(e, m)) for e in self.enroll]
        s = user_settings()
        # a little below the owner's own lowest score, never looser than 0.30
        s["voice_threshold"] = round(max(0.30, min(self_scores) - 0.20), 3)
        from .common import save_user_settings
        save_user_settings(s)
        try:
            self.vp.save(m)
        except Exception:
            return False, _("The voiceprint could not be saved. Unlock the login keyring and try again.")
        self.enroll = []
        return True, _("Voice match is ready")

    # -- D-Bus
    def on_call(self, conn, sender, path, iface, method, params, inv):
        try:
            if method == "Status":
                st = {"enrolled": GLib.Variant("b", os.path.exists(self.vp.path)),
                      "wake_word": GLib.Variant("s", user_settings().get("wake_word", "Hey AIOS")),
                      "threshold": GLib.Variant("d", float(user_settings().get("voice_threshold", 0.35)))}
                inv.return_value(GLib.Variant("(a{sv})", (st,)))
            elif method == "Listen":
                threading.Thread(target=self.listen, daemon=True).start()
                inv.return_value(None)
            elif method == "EnrollStart":
                self.enroll = []
                inv.return_value(GLib.Variant("(as)", (ENROLL_SENTENCES.get(system_language(), ENROLL_SENTENCES["uz@xorazm"]),)))
            elif method == "EnrollRecord":
                i = params.unpack()[0]
                def work():
                    try:
                        ok, msg = self.enroll_record(i)
                    except Exception as e:
                        ok, msg = False, _("The voice model could not be loaded.")
                        print(repr(e), file=sys.stderr, flush=True)
                    GLib.idle_add(lambda: (inv.return_value(GLib.Variant("(bs)", (ok, msg))), False)[1])
                threading.Thread(target=work, daemon=True).start()
            elif method == "EnrollFinish":
                inv.return_value(GLib.Variant("(bs)", self.enroll_finish()))
            elif method == "DeleteVoiceprint":
                self.vp.delete()
                inv.return_value(None)
            elif method == "RecentLog":
                n = params.unpack()[0]
                try:
                    lines = open(os.path.join(user_dir("state"), "voice-log.jsonl"), encoding="utf-8").read().splitlines()[-n:]
                except OSError:
                    lines = []
                out = []
                for l in lines:
                    try:
                        d = json.loads(l)
                        out.append(f'{d["time"]} · {d.get("heard") or "-"} · {d.get("result")}')
                    except ValueError:
                        pass
                inv.return_value(GLib.Variant("(as)", (out,)))
        except Exception as e:
            inv.return_dbus_error("org.aios.Voice.Error.Failed", str(e))


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "listen":   # the keyboard shortcut runs: aios-voice listen
        Gio.bus_get_sync(Gio.BusType.SESSION, None).call_sync(BUS, PATH, IFACE, "Listen", None, None, Gio.DBusCallFlags.NONE, 5000, None)
        return 0
    svc = VoiceService()
    node = Gio.DBusNodeInfo.new_for_xml(XML)
    loop = GLib.MainLoop()
    def acquired(conn, name):
        svc.conn = conn
        conn.register_object(PATH, node.interfaces[0], svc.on_call, None, None)
    Gio.bus_own_name(Gio.BusType.SESSION, BUS, Gio.BusNameOwnerFlags.NONE, acquired, None, lambda *a: loop.quit())
    loop.run()


if __name__ == "__main__":
    sys.exit(main())
