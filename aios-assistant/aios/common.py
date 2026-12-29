"""Settings, translations, language and D-Bus names shared by all AIOS assistant parts."""
import configparser, gettext, json, locale, os, re

BUS_NAME = "org.aios.Assistant"
OBJ_PATH = "/org/aios/Assistant"
IFACE = "org.aios.Assistant1"

SYSTEM_CONF = os.environ.get("AIOS_CONF", "/etc/aios/assistant.conf")
MODELS_DIR = os.environ.get("AIOS_MODELS_DIR", "/usr/share/aios/models")

def bus_type():
    """The system bus; AIOS_BUS=session is only for testing."""
    from gi.repository import Gio
    return Gio.BusType.SESSION if os.environ.get("AIOS_BUS") == "session" else Gio.BusType.SYSTEM

gettext.bindtextdomain("aios", "/usr/share/locale")
gettext.textdomain("aios")
_ = gettext.gettext
N_ = lambda s: s


def system_config():
    c = configparser.ConfigParser()
    c.read_dict({"model": {"name": "auto", "context": "4096", "threads": "0", "gpu_layers": "auto"},
                 "service": {"idle_unload_seconds": "300", "port": "8077"}})
    c.read(SYSTEM_CONF)
    return c


def user_dir(kind):
    """kind: config, data or state (XDG). Created with private permissions."""
    base = {"config": os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config")),
            "data": os.environ.get("XDG_DATA_HOME", os.path.expanduser("~/.local/share")),
            "state": os.environ.get("XDG_STATE_HOME", os.path.expanduser("~/.local/state"))}[kind]
    d = os.path.join(base, "aios")
    os.makedirs(d, mode=0o700, exist_ok=True)
    return d


def user_settings():
    p = os.path.join(user_dir("config"), "assistant.json")
    d = {"answer_language": "system", "remember": True, "spoken_replies": True,
         "speaking_speed": 1.0, "voice_threshold": 0.35}
    try:
        with open(p, encoding="utf-8") as f:
            d.update(json.load(f))
    except (OSError, ValueError):
        pass
    return d


def save_user_settings(d):
    p = os.path.join(user_dir("config"), "assistant.json")
    tmp = p + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(d, f, ensure_ascii=False, indent=1)
    os.replace(tmp, p)


def system_language():
    """uz@xorazm, uz or tk, from the user's locale; Khorezmian is the AIOS default."""
    lang = os.environ.get("LANGUAGE", "").split(":")[0] or os.environ.get("LC_MESSAGES") or os.environ.get("LANG", "")
    if "xorazm" in lang:
        return "uz@xorazm"
    if lang.startswith("tk"):
        return "tk"
    if lang.startswith("uz"):
        return "uz"
    return "uz@xorazm"


def answer_language():
    s = user_settings().get("answer_language", "system")
    return system_language() if s == "system" else s


LANG_NAMES = {"uz@xorazm": "Khorezmian (the Oghuz Turkic dialect of Khorezm, Uzbekistan)",
              "uz": "Uzbek", "tk": "Turkmen"}

_CODE = re.compile(r"(```.*?(?:```|\Z)|`[^`\n]*(?:`|\Z))", re.S)


def fix_alphabet(text, lang):
    """Model output in Uzbek or Khorezmian goes to the AIOS alphabet (Ö Ğ Ş Ç); code stays as it is."""
    if lang not in ("uz", "uz@xorazm"):
        return text
    from . import alphabet
    parts = _CODE.split(text)
    return "".join(p if _CODE.fullmatch(p or "") else alphabet.convert(p) for p in parts)
