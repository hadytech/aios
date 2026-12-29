"""AIOS Assistant window (GTK 4 + libadwaita).

Chat with the built-in AI, explain a command or an error, summarize a file, and set up the
owner's voice. Commands in answers get a Copy button and a Run in Terminal button; running
always asks first and opens a terminal where the user sees the command.
"""
import json, os, re, shlex, shutil, subprocess, sys, time
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, Gtk, Pango
from .common import _, answer_language, user_settings, save_user_settings, user_dir, system_language
from .client import Assistant, error_text

APP_ID = "org.aios.Assistant"
CODE_RE = re.compile(r"```[a-zA-Z0-9_-]*\n(.*?)```", re.S)
HISTORY_MAX = 40

CSS = """
.aios-bubble { padding: 10px 14px; border-radius: 14px; }
.aios-user { background: alpha(@accent_bg_color, 0.18); }
.aios-bot { background: alpha(@window_fg_color, 0.06); }
.aios-code { font-family: "IBM Plex Mono"; padding: 8px 10px; border-radius: 8px;
             background: alpha(@window_fg_color, 0.09); }
.aios-hint { opacity: 0.7; }
"""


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


class Message(Gtk.Box):
    def __init__(self, window, role, text=""):
        super().__init__(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        self.window, self.role = window, role
        self.set_halign(Gtk.Align.END if role == "user" else Gtk.Align.START)
        self.add_css_class("aios-bubble")
        self.add_css_class("aios-user" if role == "user" else "aios-bot")
        self.set_margin_start(48 if role == "user" else 0)
        self.set_margin_end(0 if role == "user" else 48)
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
        l = Gtk.Label(label=t, wrap=True, wrap_mode=Pango.WrapMode.WORD_CHAR, xalign=0, selectable=True)
        l.set_max_width_chars(70)
        self.append(l)

    def _code(self, code):
        box = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        l = Gtk.Label(label=code, xalign=0, selectable=True, wrap=True, wrap_mode=Pango.WrapMode.CHAR)
        l.add_css_class("aios-code")
        box.append(l)
        if self.role != "user":
            row = Gtk.Box(spacing=6)
            copy = Gtk.Button(label=_("Copy"))
            copy.add_css_class("flat")
            copy.connect("clicked", lambda *_a: Gdk.Display.get_default().get_clipboard().set(code))
            row.append(copy)
            run = Gtk.Button(label=_("Run in Terminal"))
            run.add_css_class("flat")
            run.connect("clicked", lambda *_a: self.window.confirm_run(code))
            row.append(run)
            explain = Gtk.Button(label=_("Explain this command"))
            explain.add_css_class("flat")
            explain.connect("clicked", lambda *_a: self.window.send(code, "explain-command"))
            row.append(explain)
            box.append(row)
        self.append(box)


class AssistantWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=_("AIOS Assistant"), default_width=560, default_height=720)
        self.ai = Assistant()
        self.history = load_history()
        self.current = None
        self.current_msg = None
        self.toasts = Adw.ToastOverlay()

        header = Adw.HeaderBar()
        menu = Gio.Menu()
        menu.append(_("Summarize this file"), "win.summarize")
        menu.append(_("Clear the conversation"), "win.clear")
        menu.append(_("Voice Assistant"), "win.voice")
        menu.append(_("Assistant settings"), "win.prefs")
        header.pack_end(Gtk.MenuButton(icon_name="open-menu-symbolic", menu_model=menu))
        self.status_label = Gtk.Label()
        self.status_label.add_css_class("dim-label")
        header.pack_start(self.status_label)
        for name, cb in (("summarize", self.on_summarize), ("clear", self.on_clear),
                         ("voice", lambda *_a: VoiceDialog(self).present(self)),
                         ("prefs", lambda *_a: PrefsDialog(self).present(self))):
            act = Gio.SimpleAction.new(name, None)
            act.connect("activate", cb)
            self.add_action(act)

        self.list = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10,
                            margin_top=12, margin_bottom=12, margin_start=12, margin_end=12)
        self.scroller = Gtk.ScrolledWindow(vexpand=True, child=self.list)
        self.empty = Adw.StatusPage(icon_name="org.aios.Assistant", title=_("AIOS Assistant"),
                                    description=_("Ask anything. Everything stays on this computer."))
        self.stack = Gtk.Stack()
        self.stack.add_named(self.empty, "empty")
        self.stack.add_named(self.scroller, "chat")

        self.entry = Gtk.Entry(hexpand=True, placeholder_text=_("Type or say a command"))
        self.entry.connect("activate", lambda e: self.send(e.get_text()))
        self.send_btn = Gtk.Button(icon_name="go-up-symbolic", tooltip_text=_("Send"))
        self.send_btn.add_css_class("suggested-action")
        self.send_btn.add_css_class("circular")
        self.send_btn.connect("clicked", lambda *_a: self.on_send_clicked())
        mode = Gtk.DropDown.new_from_strings([_("Ask"), _("Explain this command"), _("Explain this error"), _("Suggest a command")])
        self.modes = ["chat", "explain-command", "explain-error", "suggest-command"]
        self.mode_dd = mode
        bar = Gtk.Box(spacing=6, margin_top=6, margin_bottom=10, margin_start=10, margin_end=10)
        bar.append(mode); bar.append(self.entry); bar.append(self.send_btn)
        hint = Gtk.Label(label=_("No data is sent to the internet"), margin_bottom=6)
        hint.add_css_class("caption"); hint.add_css_class("aios-hint")

        body = Gtk.Box(orientation=Gtk.Orientation.VERTICAL)
        body.append(self.stack); body.append(bar); body.append(hint)
        tv = Adw.ToolbarView(content=body)
        tv.add_top_bar(header)
        self.toasts.set_child(tv)
        self.set_content(self.toasts)

        for m in self.history:
            self.list.append(Message(self, m["role"], m["content"]))
        self.stack.set_visible_child_name("chat" if self.history else "empty")
        self.refresh_status()
        GLib.timeout_add_seconds(10, lambda: (self.refresh_status(), True)[1])

    def refresh_status(self):
        st = self.ai.status()
        if st is None:
            self.status_label.set_text(_("AI service is off"))
        else:
            self.status_label.set_text(st.get("model", "") + (" · " + _("ready") if st.get("loaded") else ""))

    def scroll_end(self):
        adj = self.scroller.get_vadjustment()
        GLib.idle_add(lambda: (adj.set_value(adj.get_upper()), False)[1])

    def on_send_clicked(self):
        if self.current:
            self.ai.cancel(self.current)
        else:
            self.send(self.entry.get_text())

    def send(self, text, mode=None):
        text = text.strip()
        if not text or self.current:
            return
        mode = mode or self.modes[self.mode_dd.get_selected()]
        self.entry.set_text("")
        self.stack.set_visible_child_name("chat")
        self.list.append(Message(self, "user", text))
        self.history.append({"role": "user", "content": text})
        self.current_msg = Message(self, "assistant", _("Thinking…"))
        self.list.append(self.current_msg)
        self.scroll_end()
        self.send_btn.set_icon_name("media-playback-stop-symbolic")
        msgs = self.history[-12:] if mode == "chat" else [{"role": "user", "content": text}]
        self._buf = ""
        self.current = self.ai.ask(msgs, answer_language(), mode, self.on_chunk, self.on_done, self.on_error)

    def on_chunk(self, t):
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
        self.refresh_status()
        self.scroll_end()

    def confirm_run(self, command):
        d = Adw.AlertDialog(heading=_("Run in Terminal"), body=_("The assistant wants to run: %s") % command)
        d.add_response("deny", _("Deny"))
        d.add_response("allow", _("Allow once"))
        d.set_response_appearance("allow", Adw.ResponseAppearance.SUGGESTED)
        d.set_default_response("deny"); d.set_close_response("deny")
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
            nxt = child.get_next_sibling(); self.list.remove(child); child = nxt
        self.stack.set_visible_child_name("empty")


class PrefsDialog(Adw.PreferencesDialog):
    def __init__(self, win):
        super().__init__(title=_("Assistant settings"))
        self.win = win
        s = user_settings()
        page = Adw.PreferencesPage(title=_("AIOS Assistant"), icon_name="org.aios.Assistant")
        g = Adw.PreferencesGroup(title=_("Language of answers"))
        langs = ["system", "uz@xorazm", "uz", "tk"]
        row = Adw.ComboRow(title=_("Language of answers"),
                           model=Gtk.StringList.new([_("Same as the system"), _("Khorezmian"), _("Uzbek"), _("Turkmen")]))
        row.set_selected(langs.index(s.get("answer_language", "system")) if s.get("answer_language") in langs else 0)
        row.connect("notify::selected", lambda r, *_a: self._set("answer_language", langs[r.get_selected()]))
        g.add(row); page.add(g)

        g2 = Adw.PreferencesGroup(title=_("Privacy"), description=_("No data is sent to the internet"))
        mem = Adw.SwitchRow(title=_("Assistant memory"), subtitle=_("Keep the conversation on this computer between sessions"),
                            active=s.get("remember", True))
        mem.connect("notify::active", lambda r, *_a: self._set("remember", r.get_active()))
        g2.add(mem)
        unload = Adw.ActionRow(title=_("Unload the model now"), subtitle=_("Frees memory; the model loads again on the next question"))
        b = Gtk.Button(label=_("Unload"), valign=Gtk.Align.CENTER)
        b.connect("clicked", lambda *_a: (win.ai.unload(), win.refresh_status()))
        unload.add_suffix(b); g2.add(unload)
        st = win.ai.status() or {}
        lim = st.get("memory_limit", 0)
        g2.add(Adw.ActionRow(title=_("Memory limit for AI"), subtitle=(f"{lim/1073741824:.1f} GB" if lim else "-")))
        g2.add(Adw.ActionRow(title=_("Unload the model when idle"),
                             subtitle=_("After %d minutes") % (int(st.get("idle_unload_seconds", 300)) // 60)))
        page.add(g2)
        self.add(page)

    def _set(self, k, v):
        s = user_settings(); s[k] = v; save_user_settings(s)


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
        g = Adw.PreferencesGroup(description=_("Only the owner's voice is obeyed"))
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
        counter = Gtk.Label(); counter.add_css_class("dim-label")
        say = Gtk.Label(wrap=True, justify=Gtk.Justification.CENTER); say.add_css_class("title-2")
        info = Gtk.Label(label=_("Read the sentence on the screen aloud"), wrap=True)
        rec = Gtk.Button(label=_("Record"), halign=Gtk.Align.CENTER)
        rec.add_css_class("pill"); rec.add_css_class("suggested-action")
        for w in (counter, say, info, rec):
            box.append(w)
        state = {"i": 0}

        def show():
            i = state["i"]
            counter.set_text(_("Sentence %d of %d") % (i + 1, len(sentences)))
            say.set_text(sentences[i])

        def record(*_a):
            rec.set_sensitive(False)
            info.set_text(_("Listening…"))
            def work():
                res = self._call("EnrollRecord", GLib.Variant("(u)", (state["i"],)), "(bs)", 30000)
                GLib.idle_add(after, res)
            import threading
            threading.Thread(target=work, daemon=True).start()

        def after(res):
            rec.set_sensitive(True)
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
        p = Gtk.CssProvider(); p.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def do_command_line(self, cl):
        args = cl.get_arguments()[1:]
        if not self.win:
            self.win = AssistantWindow(self)
        self.win.present()
        if len(args) >= 2 and args[0] == "--ask":
            self.win.send(" ".join(args[1:]))
        elif len(args) >= 2 and args[0] == "--explain":
            self.win.send(" ".join(args[1:]), "explain-command")
        return 0


def main():
    return App().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
