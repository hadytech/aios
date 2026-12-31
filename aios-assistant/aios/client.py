"""Talk to aiosd over D-Bus. Used by the aios command, the assistant window and the voice assistant."""
import json, os
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib
from .common import BUS_NAME, OBJ_PATH, IFACE, bus_type, _, N_

ERRORS = {
    "no-model": N_("The AI model is not installed."),
    "no-memory": N_("Not enough memory to start the AI model. Close some apps and try again."),
    "model-check-failed": N_("The AI model file is damaged. Reinstall it."),
    "no-runtime": N_("The AI engine is not installed."),
    "model-load-failed": N_("The AI model could not be started."),
    "model-error": N_("The AI model stopped with an error."),
    "bad-request": N_("The request could not be read."),
    "cancelled": N_("Stopped."),
    "no-service": N_("The AI is starting. Please try again in a few seconds."),
}


def error_text(code):
    return _(ERRORS.get(code, ERRORS["model-error"]))


class Assistant:
    """Asynchronous client. Callbacks run on the GLib main loop."""

    def __init__(self):
        self.bus = Gio.bus_get_sync(bus_type(), None)
        self.handlers = {}
        self.bus.signal_subscribe(BUS_NAME, IFACE, None, OBJ_PATH, None, Gio.DBusSignalFlags.NONE, self._on_signal)

    def _on_signal(self, conn, sender, path, iface, name, params):
        rid = params.unpack()[0]
        h = self.handlers.get(rid)
        if not h:
            return
        on_chunk, on_done, on_error = h
        if name == "Chunk":
            on_chunk and on_chunk(params.unpack()[1])
        elif name == "Finished":
            self.handlers.pop(rid, None)
            on_done and on_done(params.unpack()[1])
        elif name == "Failed":
            self.handlers.pop(rid, None)
            on_error and on_error(params.unpack()[1])

    def warm_up(self):
        """Wake the AI service now (D-Bus activation) so the first question does not wait for it."""
        try:
            self.bus.call(BUS_NAME, OBJ_PATH, IFACE, "Status", None, GLib.VariantType("(a{sv})"),
                          Gio.DBusCallFlags.NONE, 20000, None, lambda *a: None)
        except GLib.Error:
            pass

    def _call(self, method, args, sig_out):
        return self.bus.call_sync(BUS_NAME, OBJ_PATH, IFACE, method, args,
                                  GLib.VariantType(sig_out) if sig_out else None,
                                  Gio.DBusCallFlags.NONE, 10000, None)

    def ask(self, messages, language, mode="chat", on_chunk=None, on_done=None, on_error=None):
        try:
            rid = self._call("Ask", GLib.Variant("(sss)", (json.dumps(messages, ensure_ascii=False), language, mode)), "(s)").unpack()[0]
        except GLib.Error:
            on_error and GLib.idle_add(lambda: (on_error("no-service"), False)[1])
            return None
        self.handlers[rid] = (on_chunk, on_done, on_error)
        return rid

    def cancel(self, rid):
        try:
            self._call("Cancel", GLib.Variant("(s)", (rid,)), None)
        except GLib.Error:
            pass

    def status(self):
        try:
            return self._call("Status", None, "(a{sv})").unpack()[0]
        except GLib.Error:
            return None

    def unload(self):
        try:
            self._call("Unload", None, None)
        except GLib.Error:
            pass

    def ask_sync(self, messages, language, mode="chat", on_chunk=None, timeout=600):
        """Blocking helper for command-line use. Returns (text, error_code)."""
        loop = GLib.MainLoop()
        out = {"text": "", "err": None}
        def done(t): out.update(text=t); loop.quit()
        def err(c): out.update(err=c); loop.quit()
        if self.ask(messages, language, mode, on_chunk, done, err) is None and out["err"] is None:
            out["err"] = "no-service"
        GLib.timeout_add_seconds(timeout, lambda: (out.update(err=out["err"] or "model-error"), loop.quit(), False)[-1])
        if out["err"] is None:
            loop.run()
        return out["text"], out["err"]
