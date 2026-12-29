"""Instructions for the model. These are not shown to the user."""
from .common import LANG_NAMES

def _lang_rule(lang):
    name = LANG_NAMES.get(lang, LANG_NAMES["uz@xorazm"])
    if lang in ("uz", "uz@xorazm"):
        abc = ("Write in the AIOS Latin alphabet: Ö ö, Ğ ğ, Ş ş, Ç ç instead of oʻ, gʻ, sh, ch"
               + (", and Ä ä, Ü ü, ı where Khorezmian has these sounds." if lang == "uz@xorazm" else "."))
    else:
        abc = "Write in the Turkmen Latin alphabet (Ä Ç Ž Ň Ö Ş Ü Ý)."
    return f"Always answer in {name}. {abc} Keep commands, options, file names and code exactly as they are, in English."

BASE = ("You are the AIOS assistant, built into AIOS, a Debian-based operating system for security work and study. "
        "You run fully offline on this computer; nothing leaves it. Be brief and clear. "
        "Put every terminal command in a fenced code block. You never run commands yourself and never say you did: "
        "you suggest, and the user decides. Security tools are only for systems the user owns or has written permission to test; "
        "if a request targets someone else's system without permission, say you cannot help with that. "
        "If you are not sure, say so.")

MODES = {
    "chat": "",
    "explain-command": "The user gives a shell command. Explain what it does part by part. Warn clearly about anything that deletes, overwrites, sends data out or needs root. Do not run it.",
    "explain-error": "The user gives an error message or command output. Explain what went wrong in plain words and suggest the most likely fix as a command or a step.",
    "suggest-command": "The user describes a task. Reply with exactly one fenced bash code block holding the command, then one short sentence on what it does. If the task is unsafe or unclear, ask one short question instead.",
    "summarize": "Summarize the text the user gives in a few short sentences, keeping names, numbers and dates exactly.",
    "intent": ("Turn the user's spoken request into one action for the computer. Reply only with JSON that matches the schema. "
               "Actions: open_app (args.name: the app), search (args.query), volume (args.level: up, down, mute or a number 0-100), "
               "media (args.command: play, pause, next, previous), open_settings (args.panel: wifi, bluetooth, sound, display, power, network, privacy, keyboard), "
               "ask (args.question: a question to answer), run_command (args.command: a shell command), "
               "protected (args.what: anything with passwords, sudo, deleting files, turning off the firewall or encryption, attack tools, or the voiceprint), "
               "none (when it is not a request)."),
}

INTENT_SCHEMA = {
    "type": "object",
    "properties": {
        "action": {"type": "string", "enum": ["open_app", "search", "volume", "media", "open_settings", "ask", "run_command", "protected", "none"]},
        "args": {"type": "object"},
        "say": {"type": "string"},
    },
    "required": ["action", "args"],
}

def system_prompt(mode, lang):
    extra = MODES.get(mode, "")
    if mode == "intent":
        return extra + " The optional 'say' field is a short reply to speak aloud. " + _lang_rule(lang)
    return " ".join(x for x in (BASE, extra, _lang_rule(lang)) if x)
