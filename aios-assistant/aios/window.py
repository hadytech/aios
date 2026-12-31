"""AIOS Assistant window (GTK 4 + libadwaita).

Two pages: "Assistant" (an animated orb that listens, thinks and speaks, with the conversation) and
"Computer" (live processor, memory, disk and network use). Everything runs on this computer.
Commands in answers get a Copy button and a Run in Terminal button; running always asks first.
"""
import collections, json, math, os, random, re, shlex, shutil, subprocess, sys, time
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango
from .common import _, answer_language, user_settings, save_user_settings, user_dir
from .client import Assistant, error_text

APP_ID = "org.aios.Assistant"
CODE_RE = re.compile(r"```[a-zA-Z0-9_-]*\n(.*?)```", re.S)
HISTORY_MAX = 40
TEAL = (0.10, 0.70, 0.76)
TEAL_LIGHT = (0.45, 0.92, 0.95)
GOLD = (0.89, 0.69, 0.29)
NAVY = (0.05, 0.09, 0.22)

CSS = """
window.aios { background: linear-gradient(180deg, #0d1838 0%, #08112a 100%); color: #f0f4fa; }
window.aios headerbar { background: transparent; box-shadow: none; color: #f0f4fa; }
.aios-bubble { padding: 11px 15px; border-radius: 18px; }
.aios-user { background: alpha(#19b3c2, 0.22); border-bottom-right-radius: 5px; }
.aios-bot { background: alpha(#ffffff, 0.07); border-bottom-left-radius: 5px; }
.aios-code { font-family: "IBM Plex Mono", monospace; padding: 9px 11px; border-radius: 10px; background: alpha(#000000, 0.35); }
.aios-hint { opacity: 0.6; }
.aios-state { font-weight: 600; letter-spacing: 0.3px; }
.aios-bar { background: alpha(#ffffff, 0.07); border-radius: 26px; padding: 4px 6px; }
.aios-bar entry { background: transparent; box-shadow: none; outline: none; border: none; }
.aios-mic { min-width: 44px; min-height: 44px; }
.aios-card { background: alpha(#ffffff, 0.06); border-radius: 18px; padding: 14px 16px; }
.aios-card-title { font-size: 11px; font-weight: 700; letter-spacing: 1.2px; opacity: 0.65; }
.aios-big { font-size: 30px; font-weight: 800; }
.aios-sub { opacity: 0.7; font-size: 12px; }
.aios-chip { background: alpha(#ffffff, 0.08); border-radius: 12px; padding: 3px 10px; }
.aios-suggest { background: alpha(#ffffff, 0.07); border-radius: 16px; padding: 7px 14px; }
.aios-suggest:hover { background: alpha(#19b3c2, 0.25); }
"""

# ----------------------------------------------------------------------------- history


def history_path():
    return os.path.join(user_dir("data"), "assistant-history.json")


def load_history():
    if not user_settings().get("remember", True):
        return []
    try:
        with open(history_path(), encoding="utf-8") as f:
            h = json.load(f)
        return h[-HISTORY_MAX:] if isinstance(h, list) else []
    except (OSError, ValueError):
        return []


def save_history(h):
    if not user_settings().get("remember", True):
        return
    with open(history_path() + ".tmp", "w", encoding="utf-8") as f:
        json.dump(h[-HISTORY_MAX:], f, ensure_ascii=False)
    os.replace(history_path() + ".tmp", history_path())


def open_terminal_with(command):
    """Open the terminal and run the command there, visibly, as the user. Called only after the user confirms."""
    script = f"printf '\\033[1m$ %s\\033[0m\\n' {shlex.quote(command)}; {command}; exec \"${{SHELL:-bash}}\""
    for term in (["kgx", "--"], ["gnome-terminal", "--"], ["x-terminal-emulator", "-e"]):
        if shutil.which(term[0]):
            subprocess.Popen(term + ["bash", "-c", script], start_new_session=True)
            return True
    return False


def fade_in(widget, ms=320):
    widget.set_opacity(0)
    anim = Adw.TimedAnimation.new(widget, 0.0, 1.0, ms, Adw.CallbackAnimationTarget.new(lambda v: widget.set_opacity(v)))
    anim.set_easing(Adw.Easing.EASE_OUT_CUBIC)
    anim.play()


# ----------------------------------------------------------------------------- the orb


class Orb(Gtk.DrawingArea):
    """A living orb. idle: slow breathing. listening: ripples that follow the voice. thinking: orbiting
    light. speaking: a waving ring. Changes between states glide; nothing jumps."""
    STATES = ("idle", "listening", "thinking", "speaking")

    def __init__(self, size=190):
        super().__init__()
        self.size = size
        self.set_content_width(size)
        self.set_content_height(size)
        self.set_hexpand(True)
        self.state = "idle"
        self.mix = {s: (1.0 if s == "idle" else 0.0) for s in self.STATES}
        self.level = 0.0
        self.target_level = 0.0
        self.t = 0.0
        self.last = None
        self.set_draw_func(self.draw)
        self.add_tick_callback(self.tick)

    def set_state(self, s):
        self.state = s if s in self.STATES else "idle"

    def set_size(self, px):
        self.size = px
        self.set_content_width(px)
        self.set_content_height(px)

    def tick(self, widget, clock):
        now = clock.get_frame_time() / 1e6
        dt = 0.016 if self.last is None else min(0.1, now - self.last)
        self.last = now
        self.t += dt
        k = 1 - math.exp(-dt * 6.0)
        for s in self.STATES:
            self.mix[s] += ((1.0 if s == self.state else 0.0) - self.mix[s]) * k
        # a voice-like level: slow swell plus quick jitter, only while listening or speaking
        active = self.mix["listening"] + self.mix["speaking"]
        if random.random() < dt * 9:
            self.target_level = active * (0.25 + 0.75 * random.random() * (0.6 + 0.4 * math.sin(self.t * 2.3) ** 2))
        self.level += (self.target_level - self.level) * (1 - math.exp(-dt * 10))
        self.queue_draw()
        return GLib.SOURCE_CONTINUE

    def draw(self, area, cr, w, h):
        import cairo
        cx, cy = w / 2, h / 2
        base = min(w, h) * 0.25
        t = self.t
        m = self.mix
        breath = 1 + 0.035 * math.sin(t * 1.5) * (m["idle"] + 0.4)
        r = base * breath * (1 + 0.16 * self.level + 0.05 * m["thinking"] * math.sin(t * 5))
        # outer glow
        g = cairo.RadialGradient(cx, cy, r * 0.6, cx, cy, r * (2.5 + 0.8 * self.level))
        g.add_color_stop_rgba(0, *TEAL, 0.38 + 0.2 * self.level)
        g.add_color_stop_rgba(1, *TEAL, 0.0)
        cr.set_source(g)
        cr.arc(cx, cy, r * 3.0, 0, 2 * math.pi)
        cr.fill()
        # listening ripples
        if m["listening"] > 0.02:
            for i in range(3):
                p = (t * 0.7 + i / 3.0) % 1.0
                cr.set_source_rgba(*TEAL_LIGHT, (1 - p) * 0.55 * m["listening"])
                cr.set_line_width(2.2)
                cr.arc(cx, cy, r * (1.05 + p * (0.9 + self.level)), 0, 2 * math.pi)
                cr.stroke()
        # thinking: orbiting lights
        if m["thinking"] > 0.02:
            for i in range(3):
                a = t * (2.2 + i * 0.5) + i * 2.1
                rr = r * (1.38 + 0.06 * i)
                x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
                dg = cairo.RadialGradient(x, y, 0, x, y, r * 0.28)
                col = GOLD if i == 1 else TEAL_LIGHT
                dg.add_color_stop_rgba(0, *col, 0.95 * m["thinking"])
                dg.add_color_stop_rgba(1, *col, 0.0)
                cr.set_source(dg)
                cr.arc(x, y, r * 0.28, 0, 2 * math.pi)
                cr.fill()
        # speaking: waving ring
        if m["speaking"] > 0.02:
            cr.set_source_rgba(*GOLD, 0.85 * m["speaking"])
            cr.set_line_width(2.4)
            n = 90
            for i in range(n + 1):
                a = 2 * math.pi * i / n
                amp = r * 0.07 * (0.3 + self.level * 1.6) * math.sin(a * 6 + t * 7) + r * 0.03 * math.sin(a * 11 - t * 5)
                rr = r * 1.22 + amp * m["speaking"]
                x, y = cx + rr * math.cos(a), cy + rr * math.sin(a)
                cr.line_to(x, y) if i else cr.move_to(x, y)
            cr.close_path()
            cr.stroke()
        # the orb: three soft moving blobs under a glass sphere
        cr.save()
        cr.arc(cx, cy, r, 0, 2 * math.pi)
        cr.clip()
        bg = cairo.RadialGradient(cx - r * 0.3, cy - r * 0.4, r * 0.1, cx, cy, r * 1.05)
        bg.add_color_stop_rgb(0, 0.30, 0.82, 0.88)
        bg.add_color_stop_rgb(0.55, *TEAL)
        bg.add_color_stop_rgb(1, 0.05, 0.22, 0.45)
        cr.set_source(bg)
        cr.paint()
        speed = 0.5 + 1.8 * m["thinking"] + 0.8 * (m["listening"] + m["speaking"])
        for i, col in enumerate((TEAL_LIGHT, GOLD, (0.40, 0.55, 1.0))):
            a = t * speed * (0.7 + 0.3 * i) + i * 2.1
            bx, by = cx + r * 0.42 * math.cos(a), cy + r * 0.42 * math.sin(a * 1.3)
            bb = cairo.RadialGradient(bx, by, 0, bx, by, r * (0.75 + 0.2 * self.level))
            bb.add_color_stop_rgba(0, *col, 0.55)
            bb.add_color_stop_rgba(1, *col, 0.0)
            cr.set_source(bb)
            cr.paint()
        cr.restore()
        # glass highlight
        hg = cairo.RadialGradient(cx - r * 0.35, cy - r * 0.5, 0, cx - r * 0.35, cy - r * 0.5, r * 0.7)
        hg.add_color_stop_rgba(0, 1, 1, 1, 0.55)
        hg.add_color_stop_rgba(1, 1, 1, 1, 0.0)
        cr.set_source(hg)
        cr.arc(cx, cy, r, 0, 2 * math.pi)
        cr.fill()
        cr.set_source_rgba(1, 1, 1, 0.25)
        cr.set_line_width(1.2)
        cr.arc(cx, cy, r, 0, 2 * math.pi)
        cr.stroke()


# ----------------------------------------------------------------------------- the computer page


def human(n, unit="B"):
    for p in ("", "K", "M", "G", "T"):
        if abs(n) < 1024:
            return (f"{n:.0f} {p}{unit}" if p == "" or n >= 100 else f"{n:.1f} {p}{unit}")
        n /= 1024.0
    return f"{n:.1f} P{unit}"


class Graph(Gtk.DrawingArea):
    """A smooth filled line over the last minute."""

    def __init__(self, color=TEAL, maximum=100.0, points=60, height=64):
        super().__init__()
        self.color, self.maximum = color, maximum
        self.data = collections.deque([0.0] * points, maxlen=points)
        self.shown = collections.deque([0.0] * points, maxlen=points)
        self.set_content_height(height)
        self.set_hexpand(True)
        self.set_draw_func(self.draw)
        self.add_tick_callback(self.tick)

    def push(self, v):
        self.data.append(v)

    def tick(self, widget, clock):
        for i, (a, b) in enumerate(zip(self.shown, self.data)):
            self.shown[i] = a + (b - a) * 0.12
        self.queue_draw()
        return GLib.SOURCE_CONTINUE

    def draw(self, area, cr, w, h):
        import cairo
        n = len(self.shown)
        mx = max(self.maximum, 1e-9) if self.maximum else max(max(self.shown), 1.0)
        pts = [(w * i / (n - 1), h - 3 - (h - 8) * min(1.0, v / mx)) for i, v in enumerate(self.shown)]
        cr.set_source_rgba(1, 1, 1, 0.06)
        cr.set_line_width(1)
        for f in (0.25, 0.5, 0.75):
            cr.move_to(0, h * f)
            cr.line_to(w, h * f)
        cr.stroke()
        cr.move_to(pts[0][0], h)
        for x, y in pts:
            cr.line_to(x, y)
        cr.line_to(w, h)
        cr.close_path()
        g = cairo.LinearGradient(0, 0, 0, h)
        g.add_color_stop_rgba(0, *self.color, 0.45)
        g.add_color_stop_rgba(1, *self.color, 0.02)
        cr.set_source(g)
        cr.fill()
        cr.set_source_rgba(*self.color, 1)
        cr.set_line_width(2)
        cr.set_line_join(cairo.LINE_JOIN_ROUND)
        for i, (x, y) in enumerate(pts):
            cr.line_to(x, y) if i else cr.move_to(x, y)
        cr.stroke()


class Bars(Gtk.DrawingArea):
    """One thin bar for each processor core."""

    def __init__(self, cores):
        super().__init__()
        self.vals = [0.0] * cores
        self.set_content_height(34)
        self.set_hexpand(True)
        self.set_draw_func(self.draw)

    def set_values(self, vals):
        self.vals = list(vals)
        self.queue_draw()

    def draw(self, area, cr, w, h):
        n = max(1, len(self.vals))
        gap = 4
        bw = (w - gap * (n - 1)) / n
        for i, v in enumerate(self.vals):
            x = i * (bw + gap)
            cr.set_source_rgba(1, 1, 1, 0.08)
            cr.rectangle(x, 0, bw, h)
            cr.fill()
            hh = h * min(1.0, v / 100.0)
            r, g, b = TEAL if v < 70 else GOLD if v < 90 else (0.95, 0.35, 0.3)
            cr.set_source_rgb(r, g, b)
            cr.rectangle(x, h - hh, bw, hh)
            cr.fill()


class Card(Gtk.Box):
    def __init__(self, title, color=TEAL, maximum=100.0, graph=True):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        self.add_css_class("aios-card")
        t = Gtk.Label(label=title.upper(), xalign=0)
        t.add_css_class("aios-card-title")
        self.big = Gtk.Label(label="-", xalign=0)
        self.big.add_css_class("aios-big")
        self.sub = Gtk.Label(label="", xalign=0, wrap=True)
        self.sub.add_css_class("aios-sub")
        self.append(t)
        self.append(self.big)
        self.append(self.sub)
        self.graph = Graph(color, maximum) if graph else None
        if self.graph:
            self.append(self.graph)
        self.extra = None


class Stats(Gtk.ScrolledWindow):
    """Live computer use, read from the kernel once a second (psutil)."""

    def __init__(self):
        super().__init__(vexpand=True)
        import psutil
        self.ps = psutil
        self.ps.cpu_percent(percpu=True)
        self.last_io = self.ps.disk_io_counters()
        self.last_net = self.ps.net_io_counters()
        self.last_t = time.time()
        cores = self.ps.cpu_count() or 1
        self.cpu = Card(_("Processor"), TEAL)
        self.cores = Bars(cores)
        self.cpu.append(self.cores)
        self.ram = Card(_("Memory"), GOLD)
        self.disk = Card(_("Disk"), (0.40, 0.55, 1.0), maximum=0)
        self.disk_bar = Gtk.LevelBar(min_value=0, max_value=100, value=0)
        self.disk.append(self.disk_bar)
        self.net = Card(_("Network"), (0.55, 0.85, 0.5), maximum=0)
        self.temp = Card(_("Temperature and power"), (0.95, 0.45, 0.35), graph=False)
        self.ai = Card(_("AI on this computer"), TEAL, graph=False)
        grid = Gtk.Grid(column_spacing=12, row_spacing=12, margin_top=8, margin_bottom=16, margin_start=16, margin_end=16,
                        column_homogeneous=True)
        grid.attach(self.cpu, 0, 0, 2, 1)
        grid.attach(self.ram, 0, 1, 1, 1)
        grid.attach(self.disk, 1, 1, 1, 1)
        grid.attach(self.net, 0, 2, 1, 1)
        grid.attach(self.temp, 1, 2, 1, 1)
        grid.attach(self.ai, 0, 3, 2, 1)
        self.set_child(grid)
        self.running = False

    def start(self):
        if not self.running:
            self.running = True
            self.update()
            GLib.timeout_add(1000, self.update)

    def stop(self):
        self.running = False

    def update(self):
        if not self.running:
            return GLib.SOURCE_REMOVE
        ps = self.ps
        now = time.time()
        dt = max(0.2, now - self.last_t)
        self.last_t = now
        per = ps.cpu_percent(percpu=True)
        total = sum(per) / max(1, len(per))
        self.cpu.big.set_text(f"{total:.0f}%")
        freq = ps.cpu_freq()
        la = os.getloadavg()
        self.cpu.sub.set_text(_("%d cores") % len(per) + (f" · {freq.current/1000:.1f} GHz" if freq and freq.current else "")
                              + f" · " + _("load %.2f") % la[0])
        self.cpu.graph.push(total)
        self.cores.set_values(per)
        vm = ps.virtual_memory()
        sw = ps.swap_memory()
        self.ram.big.set_text(f"{vm.percent:.0f}%")
        self.ram.sub.set_text(_("%s of %s used") % (human(vm.total - vm.available), human(vm.total))
                              + " · " + _("%s free") % human(vm.available)
                              + (f" · " + _("swap %s") % human(sw.used) if sw.total else ""))
        self.ram.graph.push(vm.percent)
        du = ps.disk_usage("/")
        io = ps.disk_io_counters()
        rd = (io.read_bytes - self.last_io.read_bytes) / dt if io and self.last_io else 0
        wr = (io.write_bytes - self.last_io.write_bytes) / dt if io and self.last_io else 0
        self.last_io = io
        self.disk.big.set_text(f"{du.percent:.0f}%")
        self.disk.sub.set_text(_("%s of %s used") % (human(du.used), human(du.total)) + "\n"
                               + _("read %s/s") % human(rd) + " · " + _("write %s/s") % human(wr))
        self.disk.graph.push(rd + wr)
        self.disk_bar.set_value(du.percent)
        nt = ps.net_io_counters()
        down = (nt.bytes_recv - self.last_net.bytes_recv) / dt
        up = (nt.bytes_sent - self.last_net.bytes_sent) / dt
        self.last_net = nt
        self.net.big.set_text(human(down + up) + "/s")
        self.net.sub.set_text("↓ " + human(down) + "/s   ↑ " + human(up) + "/s")
        self.net.graph.push(down + up)
        lines = []
        hot = []
        try:
            temps = ps.sensors_temperatures()
            hot = [t.current for v in temps.values() for t in v if t.current]
            if hot:
                lines.append(_("Hottest part: %.0f °C") % max(hot))
        except (AttributeError, OSError):
            pass
        try:
            b = ps.sensors_battery()
            if b:
                lines.append(_("Battery %.0f%%") % b.percent + (" · " + _("charging") if b.power_plugged else ""))
        except (AttributeError, OSError):
            pass
        up_s = int(now - ps.boot_time())
        lines.append(_("On for %dh %dm") % (up_s // 3600, up_s % 3600 // 60))
        self.temp.big.set_text(f"{max(hot):.0f} °C" if hot else "-")
        self.temp.sub.set_text("\n".join(lines))
        self.update_ai()
        return GLib.SOURCE_CONTINUE

    def update_ai(self):
        mem = 0
        for p in ("/sys/fs/cgroup/system.slice/aiosd.service/memory.current",):
            try:
                mem = int(open(p).read())
            except (OSError, ValueError):
                pass
        self.ai.big.set_text(human(mem) if mem > 50 << 20 else _("Resting"))
        self.ai.sub.set_text(_("The AI loads when you ask and rests when idle. Nothing leaves this computer."))


# ----------------------------------------------------------------------------- chat


class Message(Gtk.Box):
    def __init__(self, window, role, text=""):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.window, self.role = window, role
        self.set_halign(Gtk.Align.END if role == "user" else Gtk.Align.START)
        self.add_css_class("aios-bubble")
        self.add_css_class("aios-user" if role == "user" else "aios-bot")
        self.set_margin_start(56 if role == "user" else 0)
        self.set_margin_end(0 if role == "user" else 56)
        self.text = ""
        self.set_text(text)

    def set_text(self, text):
        self.text = text
        child = self.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.remove(child)
            child = nxt
        pos = 0
        for m in CODE_RE.finditer(text):
            self._label(text[pos:m.start()])
            self._code(m.group(1).rstrip("\n"))
            pos = m.end()
        self._label(text[pos:])

    def _label(self, t):
        t = t.strip("\n")
        if not t:
            return
        lab = Gtk.Label(label=t, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, xalign=0, selectable=True)
        lab.set_max_width_chars(70)
        self.append(lab)

    def _code(self, code):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        lab = Gtk.Label(label=code, xalign=0, selectable=True, wrap=True, wrap_mode=Pango.WrapMode.CHAR)
        lab.add_css_class("aios-code")
        box.append(lab)
        if self.role != "user":
            row = Gtk.Box(spacing=6)
            for label, cb in ((_("Copy"), lambda *_a: Gdk.Display.get_default().get_clipboard().set(code)),
                              (_("Run in Terminal"), lambda *_a: self.window.confirm_run(code)),
                              (_("Explain this command"), lambda *_a: self.window.send(code, "explain-command"))):
                b = Gtk.Button(label=label)
                b.add_css_class("flat")
                b.connect("clicked", cb)
                row.append(b)
            box.append(row)
        self.append(box)


class AssistantWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=_("AIOS Assistant"), default_width=620, default_height=780)
        self.add_css_class("aios")
        self.ai = Assistant()
        self.history = load_history()
        self.current = None
        self.current_msg = None
        self.dots_id = 0
        self.listening = False
        self.toasts = Adw.ToastOverlay()

        # ---- header: page switcher and menu
        self.pages = Adw.ViewStack()
        header = Adw.HeaderBar()
        switcher = Adw.ViewSwitcher(policy=Adw.ViewSwitcherPolicy.WIDE, stack=self.pages)
        header.set_title_widget(switcher)
        menu = Gio.Menu()
        menu.append(_("Summarize this file"), "win.summarize")
        menu.append(_("Clear the conversation"), "win.clear")
        menu.append(_("Voice Assistant"), "win.voice")
        menu.append(_("Assistant settings"), "win.prefs")
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu))
        for name, cb in (("summarize", self.on_summarize), ("clear", self.on_clear),
                         ("voice", lambda *_a: VoiceDialog(self).present(self)),
                         ("prefs", lambda *_a: PrefsDialog(self).present(self))):
            act = Gio.SimpleAction.new(name, None)
            act.connect("activate", cb)
            self.add_action(act)

        # ---- assistant page
        self.orb = Orb(210)
        self.state_label = Gtk.Label(label=_("Ready"))
        self.state_label.add_css_class("aios-state")
        top = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=2, margin_top=4)
        top.append(self.orb)
        top.append(self.state_label)

        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10,
                            margin_top=10, margin_bottom=10, margin_start=14, margin_end=14)
        self.scroller = Gtk.ScrolledWindow(vexpand=True, child=self.list)
        self.suggest = self._suggestions()
        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.CROSSFADE, transition_duration=260)
        self.stack.add_named(self.suggest, "empty")
        self.stack.add_named(self.scroller, "chat")

        self.entry = Gtk.Entry(hexpand=True, placeholder_text=_("Type or say a command"), has_frame=False)
        self.entry.connect("activate", lambda e: self.send(e.get_text()))
        self.mic = Gtk.Button(icon_name="audio-input-microphone-symbolic", tooltip_text=_("Speak (Super+Alt+Space)"))
        self.mic.add_css_class("circular")
        self.mic.add_css_class("aios-mic")
        self.mic.connect("clicked", lambda *_a: self.on_mic())
        self.send_btn = Gtk.Button(icon_name="go-up-symbolic", tooltip_text=_("Send"))
        self.send_btn.add_css_class("suggested-action")
        self.send_btn.add_css_class("circular")
        self.send_btn.add_css_class("aios-mic")
        self.send_btn.connect("clicked", lambda *_a: self.on_send_clicked())
        self.modes = ["chat", "explain-command", "explain-error", "suggest-command"]
        self.mode_dd = Gtk.DropDown.new_from_strings([_("Ask"), _("Explain this command"), _("Explain this error"), _("Suggest a command")])
        self.mode_dd.add_css_class("flat")
        bar = Gtk.Box(spacing=6, margin_top=4, margin_bottom=4, margin_start=12, margin_end=12)
        bar.add_css_class("aios-bar")
        bar.append(self.mode_dd)
        bar.append(self.entry)
        bar.append(self.mic)
        bar.append(self.send_btn)
        bar_wrap = Gtk.Box(margin_start=12, margin_end=12, margin_top=6, margin_bottom=2)
        bar_wrap.append(bar)
        bar.set_hexpand(True)
        hint = Gtk.Label(label=_("No data is sent to the internet"), margin_bottom=8)
        hint.add_css_class("caption")
        hint.add_css_class("aios-hint")

        chat = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        chat.append(top)
        chat.append(self.stack)
        chat.append(bar_wrap)
        chat.append(hint)
        self.pages.add_titled_with_icon(chat, "assistant", _("Assistant"), "weather-clear-symbolic")

        # ---- computer page
        try:
            self.stats = Stats()
            self.pages.add_titled_with_icon(self.stats, "computer", _("Computer"), "utilities-system-monitor-symbolic")
            self.pages.connect("notify::visible-child-name", self.on_page)
        except Exception as e:   # psutil missing: the assistant still works
            print("computer page off:", repr(e), file=sys.stderr)
            self.stats = None

        tv = Adw.ToolbarView(content=self.pages)
        tv.set_top_bar_style(Adw.ToolbarStyle.FLAT)
        tv.add_top_bar(header)
        self.toasts.set_child(tv)
        self.set_content(self.toasts)

        for m in self.history:
            self.list.append(Message(self, m["role"], m["content"]))
        self.show_chat(bool(self.history), animate=False)
        self.set_status()
        self.connect_voice()
        self.ai.warm_up()

    # ---- states
    def set_status(self, state=None, text=None):
        names = {"idle": _("Ready"), "listening": _("Listening…"), "thinking": _("Thinking…"), "speaking": _("Speaking…")}
        st = state or ("thinking" if self.current else "listening" if self.listening else "idle")
        self.orb.set_state(st)
        self.state_label.set_text(text or names.get(st, ""))

    def on_page(self, *_a):
        if not self.stats:
            return
        (self.stats.start if self.pages.get_visible_child_name() == "computer" else self.stats.stop)()

    def show_chat(self, chat, animate=True):
        self.stack.set_visible_child_name("chat" if chat else "empty")
        target = 120 if chat else 210
        if not animate:
            self.orb.set_size(target)
            return
        start = self.orb.size
        a = Adw.TimedAnimation.new(self.orb, start, target, 500, Adw.CallbackAnimationTarget.new(lambda v: self.orb.set_size(int(v))))
        a.set_easing(Adw.Easing.EASE_OUT_CUBIC)
        a.play()

    def _suggestions(self):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, valign=Gtk.Align.CENTER, halign=Gtk.Align.CENTER, vexpand=True)
        title = Gtk.Label(label=_("Ask anything. Everything stays on this computer."), wrap=True, justify=Gtk.Justification.CENTER)
        title.add_css_class("title-4")
        box.append(title)
        for q in (_("What is using my memory?"), _("Explain the command: ls -la"), _("How do I scan my own network with nmap?")):
            b = Gtk.Button(label=q)
            b.add_css_class("aios-suggest")
            b.add_css_class("flat")
            b.connect("clicked", lambda _b, q=q: self.send(q))
            box.append(b)
        return box

    # ---- voice
    def connect_voice(self):
        try:
            self.vbus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
            self.vbus.signal_subscribe("org.aios.Voice", "org.aios.Voice1", "StateChanged", "/org/aios/Voice", None,
                                       Gio.DBusSignalFlags.NONE, self.on_voice_state)
        except GLib.Error:
            self.vbus = None

    def on_voice_state(self, conn, sender, path, iface, name, params):
        state, text = params.unpack()
        if state == "listening":
            self.listening = True
            self.set_status("listening", text)
            self.mic.add_css_class("suggested-action")
        elif state == "thinking":
            self.set_status("thinking", text)
        elif state == "heard":
            self.show_chat(True)
            self.stack.set_visible_child_name("chat")
            self._add("user", text)
            self.set_status("thinking", _("Thinking…"))
        elif state == "speaking":
            self.show_chat(True)
            self._add("assistant", text)
            self.set_status("speaking", _("Speaking…"))
        elif state == "idle":
            self.listening = False
            self.mic.remove_css_class("suggested-action")
            self.set_status("idle", text or None)

    def on_mic(self):
        if not self.vbus:
            self.toasts.add_toast(Adw.Toast(title=_("The voice service is not running")))
            return
        self.listening = True
        self.set_status("listening")
        def done(src, res):
            try:
                src.call_finish(res)
            except GLib.Error:
                self.listening = False
                self.set_status("idle")
                self.toasts.add_toast(Adw.Toast(title=_("The voice service is not running")))
        self.vbus.call("org.aios.Voice", "/org/aios/Voice", "org.aios.Voice1", "Listen", None, None,
                       Gio.DBusCallFlags.NONE, 130000, None, done)

    def _add(self, role, text):
        m = Message(self, role, text)
        self.list.append(m)
        fade_in(m)
        self.scroll_end()
        return m

    def scroll_end(self):
        adj = self.scroller.get_vadjustment()
        GLib.idle_add(lambda: (adj.set_value(adj.get_upper()), False)[1])

    def on_send_clicked(self):
        if self.current:
            self.ai.cancel(self.current)
        else:
            self.send(self.entry.get_text())

    def _dots(self):
        m = self.current_msg
        if not m or m.text.strip(".") != "":
            self.dots_id = 0
            return GLib.SOURCE_REMOVE
        self.dot_n = (getattr(self, "dot_n", 0) + 1) % 3
        m.set_text("." * (self.dot_n + 1))
        return GLib.SOURCE_CONTINUE

    def send(self, text, mode=None):
        text = text.strip()
        if not text or self.current:
            return
        mode = mode or self.modes[self.mode_dd.get_selected()]
        self.entry.set_text("")
        self.pages.set_visible_child_name("assistant")
        self.show_chat(True)
        self._add("user", text)
        self.history.append({"role": "user", "content": text})
        self.current_msg = self._add("assistant", ".")
        self.dots_id = GLib.timeout_add(350, self._dots)
        self.send_btn.set_icon_name("media-playback-stop-symbolic")
        msgs = self.history[-12:] if mode == "chat" else [{"role": "user", "content": text}]
        self._buf = ""
        self.current = self.ai.ask(msgs, answer_language(), mode, self.on_chunk, self.on_done, self.on_error)
        if self.current is None:
            self.on_error("no-service")
            return
        self.set_status("thinking")

    def on_chunk(self, t):
        if not self._buf:
            self.set_status("speaking", _("Answering…"))
        self._buf += t
        self.current_msg.set_text(self._buf)
        self.scroll_end()

    def on_done(self, text):
        self.current_msg.set_text(text)
        self.history.append({"role": "assistant", "content": text})
        save_history(self.history)
        self._finish()

    def on_error(self, code):
        self.current_msg.set_text(error_text(code))
        if self.history and self.history[-1]["role"] == "user":
            self.history.pop()
        self._finish()

    def _finish(self):
        self.current = None
        self.send_btn.set_icon_name("go-up-symbolic")
        self.set_status("idle")
        self.scroll_end()

    def confirm_run(self, command):
        d = Adw.AlertDialog(heading=_("Run in Terminal"), body=_("The assistant wants to run: %s") % command)
        d.add_response("deny", _("Deny"))
        d.add_response("allow", _("Allow once"))
        d.set_response_appearance("allow", Adw.ResponseAppearance.SUGGESTED)
        d.set_default_response("deny")
        d.set_close_response("deny")
        def done(dlg, res):
            if dlg.choose_finish(res) == "allow" and not open_terminal_with(command):
                self.toasts.add_toast(Adw.Toast(title=_("No terminal app found")))
        d.choose(self, None, done)

    def on_summarize(self, *_a):
        fd = Gtk.FileDialog(title=_("Summarize this file"))
        def done(dlg, res):
            try:
                f = dlg.open_finish(res)
            except GLib.Error:
                return
            try:
                with open(f.get_path(), encoding="utf-8", errors="replace") as fh:
                    text = fh.read(12000)
            except OSError:
                self.toasts.add_toast(Adw.Toast(title=_("This file could not be read")))
                return
            self.send(f"{os.path.basename(f.get_path())}\n\n{text}", "summarize")
        fd.open(self, None, done)

    def on_clear(self, *_a):
        self.history = []
        save_history(self.history)
        child = self.list.get_first_child()
        while child:
            nxt = child.get_next_sibling()
            self.list.remove(child)
            child = nxt
        self.show_chat(False)


# ----------------------------------------------------------------------------- settings and voice


class PrefsDialog(Adw.PreferencesDialog):
    def __init__(self, win):
        super().__init__(title=_("Assistant settings"))
        self.win = win
        s = user_settings()
        page = Adw.PreferencesPage(title=_("AIOS Assistant"), icon_name="org.aios.Assistant")
        g = Adw.PreferencesGroup(title=_("Language of answers"))
        langs = ["system", "uz", "tk"]
        row = Adw.ComboRow(title=_("Language of answers"),
                           model=Gtk.StringList.new([_("Same as the system"), _("Uzbek"), _("Turkmen")]))
        row.set_selected(langs.index(s.get("answer_language", "system")) if s.get("answer_language") in langs else 0)
        row.connect("notify::selected", lambda r, *_a: self._set("answer_language", langs[r.get_selected()]))
        g.add(row)
        page.add(g)
        g2 = Adw.PreferencesGroup(title=_("Privacy"), description=_("No data is sent to the internet"))
        mem = Adw.SwitchRow(title=_("Assistant memory"), subtitle=_("Keep the conversation on this computer between sessions"),
                            active=s.get("remember", True))
        mem.connect("notify::active", lambda r, *_a: self._set("remember", r.get_active()))
        g2.add(mem)
        spoken = Adw.SwitchRow(title=_("Spoken replies"), subtitle=_("The assistant answers out loud to voice commands"),
                               active=s.get("spoken_replies", True))
        spoken.connect("notify::active", lambda r, *_a: self._set("spoken_replies", r.get_active()))
        g2.add(spoken)
        unload = Adw.ActionRow(title=_("Free the memory now"), subtitle=_("The AI loads again on the next question"))
        b = Gtk.Button(label=_("Free"), valign=Gtk.Align.CENTER)
        b.connect("clicked", lambda *_a: win.ai.unload())
        unload.add_suffix(b)
        g2.add(unload)
        page.add(g2)
        self.add(page)

    def _set(self, k, v):
        s = user_settings()
        s[k] = v
        save_user_settings(s)


class VoiceDialog(Adw.Dialog):
    """Voice match setup and the voice action log. Talks to the aios-voice user service."""

    def __init__(self, win):
        super().__init__(title=_("Voice Assistant"), content_width=460, content_height=560)
        self.win = win
        self.bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
        self.nav = Adw.NavigationView()
        self.set_child(self.nav)
        self.nav.add(self._main_page())

    def _call(self, method, args=None, out=None, timeout=60000):
        try:
            r = self.bus.call_sync("org.aios.Voice", "/org/aios/Voice", "org.aios.Voice1", method, args,
                                   GLib.VariantType(out) if out else None, Gio.DBusCallFlags.NONE, timeout, None)
            return r.unpack() if r else ()
        except GLib.Error:
            return None

    def _main_page(self):
        st = self._call("Status", None, "(a{sv})")
        st = st[0] if st else {}
        page = Adw.PreferencesPage()
        g = Adw.PreferencesGroup(description=_("Voice commands work right away. Voice match makes them obey only your voice."))
        if st.get("enrolled"):
            g.add(Adw.ActionRow(title=_("Voice match is ready"), icon_name="emblem-ok-symbolic"))
        retrain = Adw.ButtonRow(title=_("Retrain Voiceprint") if st.get("enrolled") else _("Set Up Voice Match"))
        retrain.connect("activated", lambda *_a: self._enroll())
        g.add(retrain)
        if st.get("enrolled"):
            delete = Adw.ButtonRow(title=_("Delete Voiceprint"))
            delete.add_css_class("destructive-action")
            delete.connect("activated", lambda *_a: (self._call("DeleteVoiceprint"), self.close()))
            g.add(delete)
        page.add(g)
        g2 = Adw.PreferencesGroup(title=_("How to speak to it"))
        g2.add(Adw.ActionRow(title=_("Press Super+Alt+Space and speak"),
                             subtitle=_("The microphone opens only after you press the keys")))
        page.add(g2)
        g3 = Adw.PreferencesGroup(title=_("Voice action log"))
        log = self._call("RecentLog", GLib.Variant("(u)", (20,)), "(as)")
        for line in (log[0] if log else [])[::-1]:
            g3.add(Adw.ActionRow(title=line, title_lines=2))
        page.add(g3)
        return Adw.NavigationPage(title=_("Voice Assistant"), child=self._with_header(page))

    @staticmethod
    def _with_header(child):
        tv = Adw.ToolbarView(content=child)
        tv.add_top_bar(Adw.HeaderBar())
        return tv

    def _enroll(self):
        r = self._call("EnrollStart", None, "(as)")
        if not r:
            self.win.toasts.add_toast(Adw.Toast(title=_("The voice service is not running")))
            return
        sentences = r[0]
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=18, margin_top=24, margin_bottom=24,
                      margin_start=24, margin_end=24, valign=Gtk.Align.CENTER)
        orb = Orb(150)
        counter = Gtk.Label()
        counter.add_css_class("dim-label")
        say = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER)
        say.add_css_class("title-2")
        info = Gtk.Label(label=_("Read the sentence on the screen aloud"), wrap=True)
        rec = Gtk.Button(label=_("Record"), halign=Gtk.Align.CENTER)
        rec.add_css_class("pill")
        rec.add_css_class("suggested-action")
        for w in (orb, counter, say, info, rec):
            box.append(w)
        state = {"i": 0}

        def show():
            i = state["i"]
            counter.set_text(_("Sentence %d of %d") % (i + 1, len(sentences)))
            say.set_text(sentences[i])

        def record(*_a):
            rec.set_sensitive(False)
            orb.set_state("listening")
            info.set_text(_("Listening…"))
            def work():
                res = self._call("EnrollRecord", GLib.Variant("(u)", (state["i"],)), "(bs)", 30000)
                GLib.idle_add(after, res)
            import threading
            threading.Thread(target=work, daemon=True).start()

        def after(res):
            rec.set_sensitive(True)
            orb.set_state("idle")
            ok, msg = res if res else (False, _("The voice service is not running"))
            if not ok:
                info.set_text(msg or _("Please try again"))
                return False
            state["i"] += 1
            if state["i"] >= len(sentences):
                done = self._call("EnrollFinish", None, "(bs)")
                info.set_text(_("Voice match is ready") if done and done[0] else (done[1] if done else _("Please try again")))
                rec.set_visible(False)
                return False
            info.set_text(_("Read the sentence on the screen aloud"))
            show()
            return False

        rec.connect("clicked", record)
        show()
        self.nav.push(Adw.NavigationPage(title=_("Set Up Voice Match"), child=self._with_header(box)))


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID, flags=Gio.ApplicationFlags.HANDLES_COMMAND_LINE)
        self.win = None

    def do_startup(self):
        Adw.Application.do_startup(self)
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        p = Gtk.CssProvider()
        p.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def do_command_line(self, cl):
        args = cl.get_arguments()[1:]
        if not self.win:
            self.win = AssistantWindow(self)
        self.win.present()
        if args[:1] == ["--computer"]:
            self.win.pages.set_visible_child_name("computer")
        elif len(args) >= 2 and args[0] == "--ask":
            self.win.send(" ".join(args[1:]))
        elif len(args) >= 2 and args[0] == "--explain":
            self.win.send(" ".join(args[1:]), "explain-command")
        return 0


def main():
    return App().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
