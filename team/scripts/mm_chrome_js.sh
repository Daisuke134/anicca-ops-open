#!/bin/bash
# Run JavaScript inside the Mac mini Chrome LINE extension tab (chrome-extension://ophjlpahpchlmihnnnihgmmeilfjmjjc).
# Usage: mm_chrome_js.sh file.js   |   echo 'JS' | mm_chrome_js.sh
# Route: box tailscaled socks5 :1055 -> ssh anicca@100.99.82.95 (macmini-ssh.sh) -> osascript "execute javascript".
SRC="${1:-/dev/stdin}"
cat "$SRC" | bash "$(dirname "$0")/macmini-ssh.sh" 'F=$(mktemp /tmp/mmjs.XXXXXX); cat > "$F"; osascript -e "on run argv" -e "set js to read POSIX file (item 1 of argv) as «class utf8»" -e "tell application \"Google Chrome\"" -e "repeat with w in windows" -e "repeat with t in tabs of w" -e "if URL of t starts with \"chrome-extension://ophjlpahpchlmihnnnihgmmeilfjmjjc\" then return (execute t javascript js)" -e "end repeat" -e "end repeat" -e "end tell" -e "return \"NO_LINE_TAB\"" -e "end run" "$F"; rm -f "$F"' 2>/dev/null
