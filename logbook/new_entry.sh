#!/usr/bin/env bash
# Create a new dated logbook entry from a template.
# Usage:  ./new_entry.sh session "Short title"     -> Work Sessions/YYYY-MM-DD_Session-NNN_Short-title.tex
#         ./new_entry.sh meeting "Short title"     -> Meeting Notes/YYYY-MM-DD_Meeting-NN_Short-title.tex
set -euo pipefail
cd "$(dirname "$0")"
kind="${1:-}"; title="${2:-}"
[ -n "$kind" ] && [ -n "$title" ] || { echo 'Usage: ./new_entry.sh session|meeting "Short title"'; exit 1; }

today_iso=$(date +%Y-%m-%d)
today_long=$(date "+%-d %B %Y")
slug=$(echo "$title" | sed 's/[^A-Za-z0-9]\{1,\}/-/g; s/^-//; s/-$//')

case "$kind" in
  session) dir="Work Sessions"; tpl="Templates/work_session_template.tex"; label="Session"; width=3; ph="NNN" ;;
  meeting) dir="Meeting Notes"; tpl="Templates/meeting_notes_template.tex"; label="Meeting"; width=2; ph="NN" ;;
  *) echo "Kind must be 'session' or 'meeting'"; exit 1 ;;
esac

n=$(find "$dir" -maxdepth 1 -name "*.tex" | wc -l | tr -d " ")
num=$(printf "%0${width}d" $((n + 1)))
out="$dir/${today_iso}_${label}-${num}_${slug}.tex"
[ -e "$out" ] && { echo "Already exists: $out"; exit 1; }

sed -e "s/DD Month YYYY/${today_long}/g" \
    -e "s/Work session NNN/Work session ${num}/" \
    -e "s/Supervisor meeting NN/Supervisor meeting ${num}/" \
    -e "s/Short title: what this session was about/${title}/" \
    -e "s/Short title of the meeting/${title}/" \
    -e "s/Meeting no\.   & NN/Meeting no.   \& ${num}/" \
    "$tpl" > "$out"
echo "Created: Logbook/$out"
