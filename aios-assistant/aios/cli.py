"""The aios command: ask the built-in AI from the terminal. It never runs anything by itself.

  aios ask "question"            ask anything
  aios explain 'tar -xzvf a.tgz'  explain a command
  aios why                        explain the last error (pipe it in: make 2>&1 | aios why)
  aios suggest "find big files"   suggest one command; you decide whether to run it
  aios summarize FILE             summarize a text file
  aios status                     is the model loaded, which one, memory limit
"""
import os, re, sys
from .common import _, answer_language
from .client import Assistant, error_text

MAX_IN = 12000


def _stdin():
    """Text piped in (cmd | aios why). Only a pipe or a file is read, so the command never waits on a terminal."""
    import stat
    try:
        mode = os.fstat(sys.stdin.fileno()).st_mode
    except (OSError, ValueError):
        return ""
    if not (stat.S_ISFIFO(mode) or stat.S_ISREG(mode)):
        return ""
    return sys.stdin.read()[-MAX_IN:]


def _print_stream(chunk):
    sys.stdout.write(chunk)
    sys.stdout.flush()


def run(mode, text):
    a = Assistant()
    if sys.stdout.isatty():
        sys.stderr.write(_("Thinking…") + "\r")
    out, err = a.ask_sync([{"role": "user", "content": text}], answer_language(), mode, _print_stream)
    if err:
        sys.stderr.write("\n" + error_text(err) + "\n")
        return 1
    sys.stdout.write("\n")
    if mode == "suggest-command":
        m = re.search(r"```(?:bash|sh)?\n(.*?)```", out, re.S)
        if m:
            sys.stderr.write(_("Check the command before you run it. The assistant never runs it for you.") + "\n")
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if not argv or argv[0] in ("-h", "--help", "help"):
        print(_("Usage: aios ask|explain|why|suggest|summarize|status [text]"))
        return 0
    cmd, rest = argv[0], " ".join(argv[1:]).strip()
    piped = "" if cmd in ("status", "summarize") else _stdin()
    if cmd == "status":
        st = Assistant().status()
        if st is None:
            print(error_text("no-service")); return 1
        print(_("Model: %s") % (st.get("model") or "-"))
        print(_("Loaded: %s") % (_("yes") if st.get("loaded") else _("no")))
        lim = st.get("memory_limit") or 0
        print(_("Memory limit for AI: %s") % (f"{lim/1073741824:.1f} GB" if lim else "-"))
        print(_("No data is sent to the internet"))
        return 0
    if cmd == "ask":
        text = "\n\n".join(x for x in (rest, piped) if x)
        mode = "chat"
    elif cmd == "explain":
        text, mode = rest or piped, "explain-command"
    elif cmd == "why":
        text, mode = piped or rest, "explain-error"
    elif cmd == "suggest":
        text, mode = rest or piped, "suggest-command"
    elif cmd == "summarize":
        if not rest or not os.path.isfile(rest):
            print(_("Give a text file to summarize.")); return 2
        with open(rest, encoding="utf-8", errors="replace") as f:
            text, mode = f.read(MAX_IN), "summarize"
    else:
        print(_("Unknown command: %s") % cmd); return 2
    if not text:
        print(_("Nothing to send.")); return 2
    return run(mode, text)


if __name__ == "__main__":
    sys.exit(main())
