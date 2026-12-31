"""AIOS Tools: see every security tool, pick the ones you want (or all), and watch them download and install."""
import csv, json, os, subprocess, sys, threading
import gi
gi.require_version("Gtk", "4.0")
gi.require_version("Adw", "1")
from gi.repository import Adw, Gdk, Gio, GLib, GObject, Gtk, Pango
from .common import _

APP_ID = "org.aios.Tools"
CATALOG = "/usr/share/aios/tools/catalog.tsv"
STATE = "/var/lib/aios/tools"
HELPER = "/usr/libexec/aios/tools-helper"

CSS = """
window.aios-tools { background: linear-gradient(180deg, #0d1838 0%, #08112a 100%); color: #f0f4fa; }
window.aios-tools headerbar { background: transparent; box-shadow: none; }
.t-card { background: alpha(#ffffff, 0.06); border-radius: 16px; padding: 12px 16px; }
.t-row { padding: 8px 10px; border-radius: 12px; }
.t-name { font-weight: 700; }
.t-sub { opacity: 0.65; font-size: 12px; }
.t-chip { background: alpha(#19b3c2, 0.22); border-radius: 9px; padding: 1px 8px; font-size: 11px; }
.t-ver { font-family: "IBM Plex Mono", monospace; font-size: 12px; }
.t-ok { color: #6fe3a0; }
.t-bad { color: #ff8a80; }
.t-big { font-size: 26px; font-weight: 800; }
.t-log { font-family: "IBM Plex Mono", monospace; font-size: 11px; background: alpha(#000000, 0.35); border-radius: 12px; padding: 8px; }
progressbar.t-bar trough { min-height: 10px; border-radius: 6px; }
progressbar.t-bar progress { min-height: 10px; border-radius: 6px; background: linear-gradient(90deg, #19b3c2, #e3b04b); }
"""


class Tool(GObject.Object):
    name = GObject.Property(type=str)
    category = GObject.Property(type=str)
    desc = GObject.Property(type=str)
    tier = GObject.Property(type=str)
    installed = GObject.Property(type=str, default="")
    candidate = GObject.Property(type=str, default="")
    selected = GObject.Property(type=bool, default=False)
    state = GObject.Property(type=str, default="")      # queued downloading installing done failed skipped unavailable

    def __init__(self, name, category, desc, tier):
        super().__init__()
        self.name, self.category, self.desc, self.tier = name, category, desc, tier


def load_catalog():
    out = []
    with open(CATALOG, encoding="utf-8") as f:
        r = csv.reader(f, delimiter="\t")
        next(r, None)
        for row in r:
            if len(row) < 14 or not row[0] or row[12] in ("", "no"):
                continue
            out.append(Tool(row[0], row[1], row[13], row[12]))
    return out


def installed_versions():
    r = subprocess.run(["dpkg-query", "-W", "-f", "${Package}\t${Version}\t${db:Status-Abbrev}\n"], capture_output=True, text=True)
    out = {}
    for l in r.stdout.splitlines():
        p = l.split("\t")
        if len(p) == 3 and p[2].startswith("ii"):
            out[p[0]] = p[1]
    return out


def candidate_versions(names):
    out, cur = {}, None
    r = subprocess.run(["apt-cache", "policy"] + names, capture_output=True, text=True, env=dict(os.environ, LC_ALL="C"))
    for l in r.stdout.splitlines():
        if l and not l.startswith(" "):
            cur = l.split(":")[0].strip()
        elif l.strip().startswith("Candidate:"):
            v = l.split(":", 1)[1].strip()
            if v != "(none)":
                out[cur] = v
    return out


class ToolsWindow(Adw.ApplicationWindow):
    def __init__(self, app):
        super().__init__(application=app, title=_("Security tools"), default_width=880, default_height=760)
        self.add_css_class("aios-tools")
        self.toasts = Adw.ToastOverlay()
        self.tools = load_catalog()
        self.store = Gio.ListStore.new(Tool)
        for t in self.tools:
            self.store.append(t)
            t.connect("notify::selected", lambda *_a: self.update_buttons())
        self.by_name = {t.name: t for t in self.tools}
        self.proc = None

        # ---- header
        header = Adw.HeaderBar()
        self.search = Gtk.SearchEntry(placeholder_text=_("Search tools"), hexpand=True, max_width_chars=40)
        self.search.connect("search-changed", lambda *_a: self.refilter())
        header.set_title_widget(self.search)
        refresh = Gtk.Button(icon_name="view-refresh-symbolic", tooltip_text=_("Refresh versions"))
        refresh.connect("clicked", lambda *_a: self.load_versions())
        header.pack_end(refresh)

        # ---- summary card
        self.summary = Gtk.Label(xalign=0)
        self.summary.add_css_class("t-big")
        self.summary_sub = Gtk.Label(xalign=0, wrap=True)
        self.summary_sub.add_css_class("t-sub")
        self.summary_bar = Gtk.ProgressBar()
        self.summary_bar.add_css_class("t-bar")
        card = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=4)
        card.add_css_class("t-card")
        card.append(self.summary)
        card.append(self.summary_bar)
        card.append(self.summary_sub)

        # ---- filters
        cats = sorted({t.category for t in self.tools if t.category})
        self.cat = Gtk.DropDown.new_from_strings([_("All categories")] + cats)
        self.cats = cats
        self.state_dd = Gtk.DropDown.new_from_strings([_("All"), _("Not installed"), _("Installed"), _("Selected"), _("Recommended set")])
        for dd in (self.cat, self.state_dd):
            dd.connect("notify::selected", lambda *_a: self.refilter())
        filters = Gtk.Box(spacing=8)
        filters.append(self.cat)
        filters.append(self.state_dd)
        self.count_label = Gtk.Label(hexpand=True, xalign=1)
        self.count_label.add_css_class("t-sub")
        filters.append(self.count_label)

        # ---- the list
        self.filter = Gtk.CustomFilter.new(self.match)
        self.filtered = Gtk.FilterListModel(model=self.store, filter=self.filter)
        factory = Gtk.SignalListItemFactory()
        factory.connect("setup", self.on_setup)
        factory.connect("bind", self.on_bind)
        self.view = Gtk.ListView(model=Gtk.NoSelection(model=self.filtered), factory=factory)
        self.view.add_css_class("navigation-sidebar")
        scroller = Gtk.ScrolledWindow(vexpand=True, child=self.view)

        # ---- action bar
        self.btn_sel = Gtk.Button(label=_("Install selected"))
        self.btn_sel.add_css_class("suggested-action")
        self.btn_sel.add_css_class("pill")
        self.btn_sel.connect("clicked", lambda *_a: self.start([t for t in self.tools if t.selected]))
        self.btn_all = Gtk.Button(label=_("Install all"))
        self.btn_all.add_css_class("pill")
        self.btn_all.connect("clicked", lambda *_a: self.confirm_all())
        self.btn_rec = Gtk.Button(label=_("Install recommended set"))
        self.btn_rec.add_css_class("pill")
        self.btn_rec.connect("clicked", lambda *_a: self.start([t for t in self.tools if t.tier == "default" and not t.installed]))
        sel_all = Gtk.Button(label=_("Select shown"))
        sel_all.add_css_class("flat")
        sel_all.connect("clicked", lambda *_a: self.select_shown(True))
        sel_none = Gtk.Button(label=_("Clear"))
        sel_none.add_css_class("flat")
        sel_none.connect("clicked", lambda *_a: self.select_shown(False, everything=True))
        bar = Gtk.Box(spacing=8, margin_top=8, margin_bottom=10)
        bar.append(sel_all)
        bar.append(sel_none)
        spacer = Gtk.Box(hexpand=True)
        bar.append(spacer)
        bar.append(self.btn_rec)
        bar.append(self.btn_all)
        bar.append(self.btn_sel)

        browse = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=8, margin_start=14, margin_end=14, margin_top=4)
        browse.append(card)
        browse.append(filters)
        browse.append(scroller)
        browse.append(bar)

        # ---- progress page
        self.pg_title = Gtk.Label(xalign=0)
        self.pg_title.add_css_class("t-big")
        self.pg_stage = Gtk.Label(xalign=0, wrap=True)
        self.pg_stage.add_css_class("t-sub")
        self.pg_bar = Gtk.ProgressBar(show_text=True)
        self.pg_bar.add_css_class("t-bar")
        self.pg_list_store = Gio.ListStore.new(Tool)
        f2 = Gtk.SignalListItemFactory()
        f2.connect("setup", self.on_setup_p)
        f2.connect("bind", self.on_bind_p)
        plist = Gtk.ListView(model=Gtk.NoSelection(model=self.pg_list_store), factory=f2)
        self.plist = plist
        self.pg_log = Gtk.TextView(editable=False, monospace=True, wrap_mode=Gtk.WrapMode.CHAR, cursor_visible=False)
        self.pg_log.add_css_class("t-log")
        log_sc = Gtk.ScrolledWindow(min_content_height=130, child=self.pg_log)
        self.log_sc = log_sc
        expander = Gtk.Expander(label=_("Details"), child=log_sc)
        self.pg_cancel = Gtk.Button(label=_("Stop"), halign=Gtk.Align.END)
        self.pg_cancel.add_css_class("destructive-action")
        self.pg_cancel.add_css_class("pill")
        self.pg_cancel.connect("clicked", lambda *_a: self.stop())
        self.pg_back = Gtk.Button(label=_("Back to the list"), halign=Gtk.Align.END, visible=False)
        self.pg_back.add_css_class("suggested-action")
        self.pg_back.add_css_class("pill")
        self.pg_back.connect("clicked", lambda *_a: self.back())
        pg = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=10, margin_start=18, margin_end=18, margin_top=8, margin_bottom=14)
        card2 = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=6)
        card2.add_css_class("t-card")
        card2.append(self.pg_title)
        card2.append(self.pg_bar)
        card2.append(self.pg_stage)
        pg.append(card2)
        pg.append(Gtk.ScrolledWindow(vexpand=True, child=plist))
        pg.append(expander)
        row = Gtk.Box(spacing=8, halign=Gtk.Align.END)
        row.append(self.pg_cancel)
        row.append(self.pg_back)
        pg.append(row)

        self.stack = Gtk.Stack(transition_type=Gtk.StackTransitionType.SLIDE_LEFT_RIGHT, transition_duration=260)
        self.stack.add_named(browse, "browse")
        self.stack.add_named(pg, "progress")
        tv = Adw.ToolbarView(content=self.stack)
        tv.set_top_bar_style(Adw.ToolbarStyle.FLAT)
        tv.add_top_bar(header)
        self.toasts.set_child(tv)
        self.set_content(self.toasts)
        self.refilter()
        self.load_versions()
        GLib.timeout_add_seconds(5, self.poll_background)

    # ---- list rows
    def on_setup(self, f, item):
        row = Gtk.Box(spacing=10)
        row.add_css_class("t-row")
        chk = Gtk.CheckButton(valign=Gtk.Align.CENTER)
        col = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=1, hexpand=True)
        top = Gtk.Box(spacing=8)
        name = Gtk.Label(xalign=0)
        name.add_css_class("t-name")
        chip = Gtk.Label()
        chip.add_css_class("t-chip")
        top.append(name)
        top.append(chip)
        desc = Gtk.Label(xalign=0, ellipsize=Pango.EllipsizeMode.END)
        desc.add_css_class("t-sub")
        col.append(top)
        col.append(desc)
        ver = Gtk.Label(xalign=1, width_chars=22)
        ver.add_css_class("t-ver")
        icon = Gtk.Image(pixel_size=18)
        for w in (chk, col, ver, icon):
            row.append(w)
        item.set_child(row)
        item._w = (chk, name, chip, desc, ver, icon)

    def on_bind(self, f, item):
        t = item.get_item()
        chk, name, chip, desc, ver, icon = item._w
        for h in getattr(item, "_h", []):
            h[0].disconnect(h[1])
        name.set_text(t.name)
        chip.set_text(t.category or "")
        desc.set_text(t.desc or "")
        chk.set_active(t.selected)
        h1 = chk.connect("toggled", lambda c: t.set_property("selected", c.get_active()))

        def refresh(*_a):
            if t.installed:
                ver.set_text(t.installed + (f"  → {t.candidate}" if t.candidate and t.candidate != t.installed else ""))
                icon.set_from_icon_name("emblem-ok-symbolic")
                icon.remove_css_class("t-bad")
                icon.add_css_class("t-ok")
                chk.set_sensitive(not (t.candidate == t.installed or not t.candidate))
            elif t.candidate:
                ver.set_text(t.candidate)
                icon.set_from_icon_name("folder-download-symbolic")
                icon.remove_css_class("t-ok")
                chk.set_sensitive(True)
            else:
                ver.set_text("–")
                icon.set_from_icon_name("dialog-question-symbolic")
                chk.set_sensitive(True)
        refresh()
        hs = [(chk, h1)]
        for p in ("installed", "candidate"):
            hs.append((t, t.connect(f"notify::{p}", refresh)))
        hs.append((t, t.connect("notify::selected", lambda *_a: chk.set_active(t.selected))))
        item._h = hs

    def on_setup_p(self, f, item):
        row = Gtk.Box(spacing=10)
        row.add_css_class("t-row")
        icon = Gtk.Image(pixel_size=18)
        name = Gtk.Label(xalign=0, hexpand=True)
        name.add_css_class("t-name")
        sp = Gtk.Spinner()
        st = Gtk.Label(xalign=1, width_chars=16)
        st.add_css_class("t-sub")
        ver = Gtk.Label(xalign=1, width_chars=20)
        ver.add_css_class("t-ver")
        for w in (icon, name, sp, st, ver):
            row.append(w)
        item.set_child(row)
        item._w = (icon, name, sp, st, ver)

    def on_bind_p(self, f, item):
        t = item.get_item()
        icon, name, sp, st, ver = item._w
        for h in getattr(item, "_h", []):
            h[0].disconnect(h[1])
        name.set_text(t.name)

        def refresh(*_a):
            s = t.state or "queued"
            labels = {"queued": _("waiting"), "downloading": _("downloading"), "installing": _("installing"),
                      "done": _("installed"), "failed": _("failed"), "skipped": _("skipped (safety)"), "unavailable": _("not available")}
            st.set_text(labels.get(s, s))
            sp.set_spinning(s in ("downloading", "installing"))
            sp.set_visible(s in ("downloading", "installing"))
            icon.set_visible(s not in ("downloading", "installing"))
            icon.set_from_icon_name({"done": "emblem-ok-symbolic", "failed": "dialog-error-symbolic"}.get(s, "content-loading-symbolic"))
            for c in ("t-ok", "t-bad"):
                icon.remove_css_class(c)
            icon.add_css_class("t-ok" if s == "done" else "t-bad" if s == "failed" else "t-sub")
            ver.set_text(t.installed or t.candidate or "")
        refresh()
        item._h = [(t, t.connect("notify::state", refresh)), (t, t.connect("notify::installed", refresh))]

    # ---- filter
    def match(self, t):
        q = self.search.get_text().strip().lower()
        if q and q not in t.name.lower() and q not in (t.desc or "").lower() and q not in (t.category or "").lower():
            return False
        ci = self.cat.get_selected()
        if ci > 0 and t.category != self.cats[ci - 1]:
            return False
        s = self.state_dd.get_selected()
        if s == 1 and t.installed:
            return False
        if s == 2 and not t.installed:
            return False
        if s == 3 and not t.selected:
            return False
        if s == 4 and t.tier != "default":
            return False
        return True

    def refilter(self):
        self.filter.changed(Gtk.FilterChange.DIFFERENT)
        self.update_buttons()

    def select_shown(self, value, everything=False):
        src = self.tools if everything else [self.filtered.get_item(i) for i in range(self.filtered.get_n_items())]
        for t in src:
            if value and t.installed and (not t.candidate or t.candidate == t.installed):
                continue
            t.selected = value

    def update_buttons(self):
        n = sum(1 for t in self.tools if t.selected)
        self.btn_sel.set_label(_("Install selected (%d)") % n if n else _("Install selected"))
        self.btn_sel.set_sensitive(n > 0 and not self.proc)
        todo = [t for t in self.tools if not t.installed]
        self.btn_all.set_label(_("Install all (%d)") % len(todo))
        self.btn_all.set_sensitive(bool(todo) and not self.proc)
        rec = [t for t in self.tools if t.tier == "default" and not t.installed]
        self.btn_rec.set_sensitive(bool(rec) and not self.proc)
        self.count_label.set_text(_("%d shown") % self.filtered.get_n_items())

    # ---- versions
    def load_versions(self):
        self.summary.set_text(_("Reading versions…"))

        def work():
            inst = installed_versions()
            cand = candidate_versions([t.name for t in self.tools])
            GLib.idle_add(self.apply_versions, inst, cand)
        threading.Thread(target=work, daemon=True).start()

    def apply_versions(self, inst, cand):
        for t in self.tools:
            t.installed = inst.get(t.name, "")
            t.candidate = cand.get(t.name, "")
        self.update_summary()
        self.refilter()
        return False

    def update_summary(self):
        have = sum(1 for t in self.tools if t.installed)
        total = len(self.tools)
        self.summary.set_text(_("%d of %d tools installed") % (have, total))
        self.summary_bar.set_fraction(have / total if total else 0)
        self.poll_background()

    def poll_background(self):
        try:
            s = open(os.path.join(STATE, "status"), encoding="utf-8").read().strip()
        except OSError:
            s = ""
        done = os.path.exists(os.path.join(STATE, "done"))
        extra = _("Automatic download in the background:") + " " + s if s and not done else ""
        self.summary_sub.set_text(extra or _("Pick tools and press Install, or install everything at once. Needs internet."))
        return not self.proc and True

    # ---- installing
    def confirm_all(self):
        todo = [t for t in self.tools if not t.installed]
        d = Adw.AlertDialog(heading=_("Install all tools?"),
                            body=_("%d tools will be downloaded and installed. This can take a long time and needs several gigabytes of space.") % len(todo))
        d.add_response("no", _("Cancel"))
        d.add_response("yes", _("Install all"))
        d.set_response_appearance("yes", Adw.ResponseAppearance.SUGGESTED)
        d.set_default_response("no")
        d.choose(self, None, lambda dlg, res: dlg.choose_finish(res) == "yes" and self.start(todo))

    def start(self, tools):
        tools = [t for t in tools if not (t.installed and (not t.candidate or t.candidate == t.installed))]
        if not tools or self.proc:
            return
        self.run_tools = tools
        self.pg_list_store.remove_all()
        for t in tools:
            t.state = "queued"
            self.pg_list_store.append(t)
        self.pg_title.set_text(_("Installing %d tools") % len(tools))
        self.pg_stage.set_text(_("Waiting for permission…"))
        self.pg_bar.set_fraction(0)
        self.pg_bar.set_text("0%")
        self.pg_log.get_buffer().set_text("")
        self.pg_cancel.set_visible(True)
        self.pg_back.set_visible(False)
        self.stack.set_visible_child_name("progress")
        try:
            self.proc = Gio.Subprocess.new(["pkexec", HELPER, "install"] + [t.name for t in tools],
                                           Gio.SubprocessFlags.STDOUT_PIPE | Gio.SubprocessFlags.STDERR_MERGE)
        except GLib.Error as e:
            self.toasts.add_toast(Adw.Toast(title=str(e)))
            self.proc = None
            self.stack.set_visible_child_name("browse")
            return
        self.stream = Gio.DataInputStream.new(self.proc.get_stdout_pipe())
        self.stream.read_line_async(GLib.PRIORITY_DEFAULT, None, self.on_line)
        self.proc.wait_async(None, self.on_exit)
        self.update_buttons()
        self.summary_sub.set_text("")

    def on_line(self, stream, res):
        try:
            data, _n = stream.read_line_finish_utf8(res)
        except GLib.Error:
            data = None
        if data is None:
            return
        try:
            e = json.loads(data)
        except ValueError:
            self.log(data)
            e = {}
        ev = e.get("ev")
        if ev == "stage":
            self.pg_stage.set_text({"prepare": _("Preparing the package system…"), "update": _("Updating the package lists…"),
                                    "kali-key": _("Adding the Kali repository…"), "install": _("Downloading and installing…")}.get(e.get("text"), e.get("text", "")))
        elif ev == "progress":
            p = float(e.get("pct", 0))
            self.pg_bar.set_fraction(p / 100.0)
            self.pg_bar.set_text(f"{p:.0f}%")
            self.pg_stage.set_text(_("Downloading…") if e.get("phase") == "download" else _("Installing…"))
        elif ev == "pkg":
            t = self.by_name.get(e.get("name"))
            if t:
                t.state = e.get("state", "")
                if e.get("version") and e.get("state") == "done":
                    t.installed = e["version"]
        elif ev == "log":
            self.log(e.get("line", ""))
        elif ev == "done":
            self.pg_title.set_text(_("%d installed, %d failed") % (e.get("ok", 0), e.get("failed", 0)))
        stream.read_line_async(GLib.PRIORITY_DEFAULT, None, self.on_line)

    def log(self, line):
        b = self.pg_log.get_buffer()
        b.insert(b.get_end_iter(), line + "\n")
        adj = self.log_sc.get_vadjustment()
        GLib.idle_add(lambda: (adj.set_value(adj.get_upper()), False)[1])

    def on_exit(self, proc, res):
        try:
            proc.wait_finish(res)
        except GLib.Error:
            pass
        ok = proc.get_if_exited() and proc.get_exit_status() == 0
        self.proc = None
        self.pg_cancel.set_visible(False)
        self.pg_back.set_visible(True)
        if ok:
            self.pg_bar.set_fraction(1.0)
            self.pg_bar.set_text("100%")
            self.pg_stage.set_text(_("Finished"))
        else:
            self.pg_stage.set_text(_("Stopped. Nothing is lost: you can start again and it continues."))
        for t in self.tools:
            t.selected = False
        self.load_versions()
        self.update_buttons()

    def stop(self):
        if self.proc:
            self.proc.send_signal(15)

    def back(self):
        self.stack.set_visible_child_name("browse")


class App(Adw.Application):
    def __init__(self):
        super().__init__(application_id=APP_ID)

    def do_startup(self):
        Adw.Application.do_startup(self)
        Adw.StyleManager.get_default().set_color_scheme(Adw.ColorScheme.FORCE_DARK)
        p = Gtk.CssProvider()
        p.load_from_string(CSS)
        Gtk.StyleContext.add_provider_for_display(Gdk.Display.get_default(), p, Gtk.STYLE_PROVIDER_PRIORITY_APPLICATION)

    def do_activate(self):
        (self.props.active_window or ToolsWindow(self)).present()


def main():
    return App().run(sys.argv)


if __name__ == "__main__":
    sys.exit(main())
