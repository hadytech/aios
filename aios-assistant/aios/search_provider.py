"""GNOME Shell search provider: type in the top bar search, get an "Ask the assistant" result.

The model is not called while typing (that would load it on every key press); the answer
comes when the user picks the result, in the assistant window.
"""
import subprocess, sys
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib
from .common import _

BUS = "org.aios.Assistant.SearchProvider"
PATH = "/org/aios/Assistant/SearchProvider"
XML = """<node><interface name="org.gnome.Shell.SearchProvider2">
 <method name="GetInitialResultSet"><arg type="as" direction="in"/><arg type="as" direction="out"/></method>
 <method name="GetSubsearchResultSet"><arg type="as" direction="in"/><arg type="as" direction="in"/><arg type="as" direction="out"/></method>
 <method name="GetResultMetas"><arg type="as" direction="in"/><arg type="aa{sv}" direction="out"/></method>
 <method name="ActivateResult"><arg type="s" direction="in"/><arg type="as" direction="in"/><arg type="u" direction="in"/></method>
 <method name="LaunchSearch"><arg type="as" direction="in"/><arg type="u" direction="in"/></method>
</interface></node>"""

COMMANDISH = ("sudo ", "apt ", "nmap ", "ls ", "cd ", "rm ", "chmod ", "ssh ", "git ", "tar ", "grep ", "find ", "systemctl ")


def results(terms):
    q = " ".join(terms).strip()
    if len(q) < 3:
        return []
    ids = ["ask:" + q]
    if q.startswith(COMMANDISH) or q.startswith("-") or "|" in q:
        ids.insert(0, "explain:" + q)
    return ids


def metas(ids):
    out = []
    for i in ids:
        kind, q = i.split(":", 1)
        name = _("Explain this command") if kind == "explain" else _("Ask the assistant")
        out.append({"id": GLib.Variant("s", i), "name": GLib.Variant("s", name),
                    "description": GLib.Variant("s", q), "gicon": GLib.Variant("s", "org.aios.Assistant")})
    return out


def on_call(conn, sender, path, iface, method, params, inv):
    a = params.unpack()
    if method == "GetInitialResultSet":
        inv.return_value(GLib.Variant("(as)", (results(a[0]),)))
    elif method == "GetSubsearchResultSet":
        inv.return_value(GLib.Variant("(as)", (results(a[1]),)))
    elif method == "GetResultMetas":
        inv.return_value(GLib.Variant("(aa{sv})", (metas(a[0]),)))
    elif method == "ActivateResult":
        kind, q = a[0].split(":", 1)
        subprocess.Popen(["aios-assistant", "--explain" if kind == "explain" else "--ask", q], start_new_session=True)
        inv.return_value(None)
    elif method == "LaunchSearch":
        subprocess.Popen(["aios-assistant", "--ask", " ".join(a[0])], start_new_session=True)
        inv.return_value(None)


def main():
    loop = GLib.MainLoop()
    node = Gio.DBusNodeInfo.new_for_xml(XML)
    def acquired(conn, name):
        conn.register_object(PATH, node.interfaces[0], on_call, None, None)
    Gio.bus_own_name(Gio.BusType.SESSION, BUS, Gio.BusNameOwnerFlags.NONE, acquired, None, lambda *x: loop.quit())
    GLib.timeout_add_seconds(60, lambda: (loop.quit(), False)[1])  # D-Bus activation starts it again when needed
    loop.run()


if __name__ == "__main__":
    sys.exit(main())
