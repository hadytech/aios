# AIOS: the built-in AI in the terminal. Nothing here runs a command for you.
#   Ctrl+Alt+E   explain the command you are typing
#   Ctrl+Alt+A   ask for a command (type what you want, press the keys)
#   aios why     explain an error:  make 2>&1 | aios why
if [ -n "$BASH_VERSION" ] && [ -n "$PS1" ] && command -v aios >/dev/null 2>&1; then
    __aios_explain() { [ -n "$READLINE_LINE" ] && { echo; aios explain "$READLINE_LINE"; }; }
    __aios_suggest() {
        [ -z "$READLINE_LINE" ] && return
        local out; echo; out=$(aios suggest "$READLINE_LINE" 2>/dev/null | sed -n '/^```/,/^```/{/^```/d;p}' | head -n 1)
        [ -n "$out" ] && READLINE_LINE="$out" && READLINE_POINT=${#out}
    }
    bind -x '"\e\C-e": __aios_explain' 2>/dev/null
    bind -x '"\e\C-a": __aios_suggest' 2>/dev/null
fi
