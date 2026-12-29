"""Spoken commands: a fast local matcher for common requests in Khorezmian, Uzbek and Turkmen,
the safety level of each action, and the code that carries out the everyday ones."""
import re, shutil, subprocess
import gi
gi.require_version("Gio", "2.0")
from gi.repository import Gio, GLib
from .common import _

# everyday: voice match is enough. personal: also an unlocked screen and a click on the screen.
# protected: never by voice.
LEVEL = {"open_app": "everyday", "volume": "everyday", "media": "everyday", "open_settings": "everyday",
         "ask": "everyday", "search": "everyday", "none": "everyday",
         "run_command": "personal", "protected": "protected"}

PROTECTED_STEMS = ["sudo", "root", "parol", "password", "açar söz", "açar so['‘ʻ]?z", "öçir", "o['‘ʻ]?chir", "poz", "pozmak",
                   "firewall", "brandmauer", "xavfsizlik devor", "howpsuzlyk diwar", "şifr", "voiceprint", "ses iz", "ovoz iz",
                   "rm -rf", "format", "hujum", "hüjüm", "buz", "parçala"]
PROTECTED_WORDS = re.compile(r"\b(" + "|".join(PROTECTED_STEMS) + r")\w*", re.I)

NUM = r"(\d{1,3})"
RULES = [
    # volume
    (r"\b(ovoz|ses|sesi|ovozni|sesni|sesini)\b.*\b(kötär|köpäyt|baland|oşir|ko['‘ʻ]?tar|ýokary|artdyr|güýçlendir)", "volume", {"level": "up"}),
    (r"\b(ovoz|ses|sesi|ovozni|sesni|sesini)\b.*\b(päsäyt|kamaýt|kamay|pasaýt|pasay|azalt|azald|peselt)", "volume", {"level": "down"}),
    (r"\b(ovoz|ses|sesi|ovozni|sesni|sesini)\b.*\b(öçir|o['‘ʻ]?chir|ýap|kes|söndür)", "volume", {"level": "mute"}),
    (r"\b(ovoz|ses|sesi|ovozni|sesni|sesini)\b.*?" + NUM, "volume", None),
    # media
    (r"\b(davom|qoy|qo['‘ʻ]?y|oýnat|oyna|ijro)\b", "media", {"command": "play"}),
    (r"\b(pauza|toxtat|to['‘ʻ]?xtat|duruz|sakla|säkla)\b", "media", {"command": "pause"}),
    (r"\b(keyingi|kiyingi|indiki|soňky)\b", "media", {"command": "next"}),
    (r"\b(oldingi|aldıñqı|öňki)\b", "media", {"command": "previous"}),
    # settings panels
    (r"\b(wi-?fi|vayfay|simsiz tarmoq)\b", "open_settings", {"panel": "wifi"}),
    (r"\bbluetooth|blutuz\b", "open_settings", {"panel": "bluetooth"}),
    (r"\b(ekran|displey|monitor)\b.*\b(sazla|sozla|ayar|sazlama|sozlama)", "open_settings", {"panel": "display"}),
    (r"\b(quvvat|batareya|batareýa|zaryad|energiýa)\b", "open_settings", {"panel": "power"}),
    (r"\b(klaviatura|klawiatura)\b", "open_settings", {"panel": "keyboard"}),
    (r"\b(maxfiylik|maxfiyliq|gizlinlik|şahsy)\b", "open_settings", {"panel": "privacy"}),
]
OPEN_WORDS = re.compile(r"^(?:(?:iltimos|lütfen|haýyş)\s+)?(?P<app>.+?)\s*(?:ni|nı|ny|ni|i|y)?\s+(?:aç|açiñ|açgin|och|oching|ochgin|ochib ber|aç?)\b", re.I)
OPEN_WORDS2 = re.compile(r"\b(?:aç|och|aç?)\s+(?P<app>.+)$", re.I)

APP_ALIASES = {
    "terminal": "org.gnome.Console", "konsol": "org.gnome.Console",
    "brauzer": "firefox-esr", "firefox": "firefox-esr", "internet": "firefox-esr",
    "fayllar": "org.gnome.Nautilus", "faýllar": "org.gnome.Nautilus", "papka": "org.gnome.Nautilus",
    "sazlamalar": "org.gnome.Settings", "sozlamalar": "org.gnome.Settings", "sazlamaları": "org.gnome.Settings",
    "kalkulyator": "org.gnome.Calculator", "kalkulýator": "org.gnome.Calculator", "hisoblagich": "org.gnome.Calculator",
    "taqvim": "org.gnome.Calendar", "kalendar": "org.gnome.Calendar", "senenama": "org.gnome.Calendar",
    "wireshark": "org.wireshark.Wireshark", "burp": "burpsuite", "metasploit": "kali-msfconsole",
    "matn muharriri": "org.gnome.TextEditor", "bloknot": "org.gnome.TextEditor", "redaktor": "org.gnome.TextEditor",
    "yordamçi": "org.aios.Assistant", "yordamçı": "org.aios.Assistant", "kömekçi": "org.aios.Assistant",
}


VOLUME_MUTE = re.compile(r"\b(ovoz|ses|sesi|ovozni|sesni|sesini)\b.*\b(öçir|o['‘ʻ]?chir)", re.I)


def is_safe(text, allow_mute=False):
    """False when the words touch passwords, sudo, deleting, the firewall, encryption or the voiceprint.
    Muting the sound ("ovozni öçir") is the one 'öçir' that is harmless."""
    t = text.lower()
    if allow_mute and VOLUME_MUTE.search(t):
        t = VOLUME_MUTE.sub(" ", t)
    return not PROTECTED_WORDS.search(t)


def match(text):
    t = " ".join(text.lower().strip(" .!?").split())
    if re.search(r"\b(izi|izini|izim|izimi)\b", t) or not is_safe(t, allow_mute=True):
        return {"action": "protected", "args": {"what": text}}
    for pat, action, args in RULES:
        m = re.search(pat, t)
        if m:
            if args is None:
                args = {"level": m.group(m.lastindex)}
            return {"action": action, "args": args}
    m = OPEN_WORDS.search(t) or OPEN_WORDS2.search(t)
    if m:
        app = re.sub(r"(ni|nı|ny)$", "", m.group("app").strip())
        return {"action": "open_app", "args": {"name": app}}
    if t.endswith("?") or re.search(r"\b(nima|nimä|näme|qanday|qandaý|nädip|neçä|necha|qaçan|haçan|kim|nirä|qayer|nire)\b", t):
        return {"action": "ask", "args": {"question": text}}
    return None


def _find_app(name):
    name = name.strip().lower()
    want = APP_ALIASES.get(name)
    apps = Gio.AppInfo.get_all()
    if want:
        for a in apps:
            if a.get_id() and a.get_id().removesuffix(".desktop").lower() == want.lower():
                return a
    best = None
    for a in apps:
        if not a.should_show():
            continue
        names = [a.get_name() or "", a.get_display_name() or ""]
        kw = a.get_keywords() if hasattr(a, "get_keywords") else []
        hay = " ".join(names + list(kw or [])).lower()
        if name == (a.get_name() or "").lower():
            return a
        if name in hay and best is None:
            best = a
    return best


def _mpris(command):
    bus = Gio.bus_get_sync(Gio.BusType.SESSION, None)
    names = bus.call_sync("org.freedesktop.DBus", "/org/freedesktop/DBus", "org.freedesktop.DBus", "ListNames",
                          None, GLib.VariantType("(as)"), Gio.DBusCallFlags.NONE, 2000, None).unpack()[0]
    players = [n for n in names if n.startswith("org.mpris.MediaPlayer2.")]
    method = {"play": "Play", "pause": "Pause", "next": "Next", "previous": "Previous"}[command]
    for p in players:
        try:
            bus.call_sync(p, "/org/mpris/MediaPlayer2", "org.mpris.MediaPlayer2.Player", method, None, None, Gio.DBusCallFlags.NONE, 2000, None)
            return True
        except GLib.Error:
            continue
    return False


PANELS = {"wifi": "wifi", "bluetooth": "bluetooth", "sound": "sound", "display": "display", "power": "power",
          "network": "network", "privacy": "privacy", "keyboard": "keyboard"}


def perform(action, args, lang):
    """Carries out an everyday action. Returns (ok, reply or None)."""
    try:
        if action == "open_app":
            a = _find_app(str(args.get("name", "")))
            if not a:
                return False, _("I could not find an app called %s.") % args.get("name", "")
            a.launch([], None)
            return True, _("Opening %s") % a.get_display_name()
        if action == "volume":
            lv = str(args.get("level", "up"))
            arg = {"up": "5%+", "down": "5%-"}.get(lv)
            if lv == "mute":
                subprocess.run(["wpctl", "set-mute", "@DEFAULT_AUDIO_SINK@", "toggle"], check=True, timeout=5)
            else:
                if arg is None:
                    arg = f"{max(0, min(100, int(re.sub(r'[^0-9]', '', lv) or 50)))}%"
                subprocess.run(["wpctl", "set-volume", "-l", "1.0", "@DEFAULT_AUDIO_SINK@", arg], check=True, timeout=5)
            return True, None
        if action == "media":
            return _mpris(str(args.get("command", "pause"))), None
        if action == "open_settings":
            panel = PANELS.get(str(args.get("panel", "")), "")
            subprocess.Popen(["gnome-control-center"] + ([panel] if panel else []), start_new_session=True)
            return True, None
        if action in ("ask", "search", "run_command", "none"):
            return True, None
    except (OSError, subprocess.SubprocessError, GLib.Error, ValueError):
        return False, None
    return False, None
