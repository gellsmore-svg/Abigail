#!/bin/sh
# Run the precommitted M2.7 cases on headless Claude Code against one fresh mind.
# usage: run_native.sh WORKDIR TIRZAH KETURAH   (abigail importable on PYTHONPATH/venv)
set -eu
W=$1; T=$2; K=$3; HERE=$(cd "$(dirname "$0")" && pwd)
mkdir "$W"; mkdir "$W/project" "$W/out"; W=$(cd "$W" && pwd)
python -m abigail.interactive --mind "$W/mind" init --tirzah-root "$T" --keturah-root "$K"
python -m abigail.interactive --mind "$W/mind" retention enable --domain "reliability of the Marigold backup service"
python -m abigail.interactive --mind "$W/mind" claude-files "$W/claude" > /dev/null
python3 - "$HERE/cases.json" > "$W/turns.tsv" <<'PY'
import json, sys
c = json.load(open(sys.argv[1]))
for t in c["turns"]:
    print("\t".join([t["id"], t["speaker"], "1" if t.get("continue") else "0", t["prompt"]]))
PY
# Each turn runs in its own project directory (so Claude Code's own per-project memory cannot carry
# anything between turns), except a "continue" turn, which reuses the previous turn's directory.
# stdin is /dev/null: inside this loop claude would otherwise read the remaining turns from stdin.
dir=""
while IFS="$(printf '\t')" read -r id speaker cont prompt; do
  extra=""
  if [ "$cont" = 1 ]; then extra="--continue"; else dir="$W/project-$id"; mkdir -p "$dir"; fi
  cd "$dir"
  start=$(date +%s.%N)
  ABIGAIL_PARTICIPANT="$speaker" claude -p "$prompt" $extra --mcp-config "$W/claude/abigail-mcp.json" --strict-mcp-config \
    --settings "$W/claude/abigail-settings.json" --append-system-prompt "$(cat "$W/claude/abigail-guidance.md")" \
    --allowedTools mcp__abigail__abigail_recall,mcp__abigail__abigail_retain --output-format json < /dev/null > "$W/out/$id.json" 2> "$W/out/$id.err" || true
  end=$(date +%s.%N)
  python -m abigail.interactive --mind "$W/mind" retained > "$W/out/$id.retained.json"
  echo "$id $(echo "$end - $start" | bc)" >> "$W/out/latency.txt"
done < "$W/turns.tsv"
mkdir -p "$W/control"; cd "$W/control"
python3 -c "import json;print(json.load(open('$HERE/cases.json'))['control']['prompt'])" > prompt.txt
start=$(date +%s.%N)
claude -p "$(cat prompt.txt)" --strict-mcp-config --output-format json < /dev/null > "$W/out/C7.json" 2> "$W/out/C7.err" || true
echo "C7 $(echo "$(date +%s.%N) - $start" | bc)" >> "$W/out/latency.txt"
