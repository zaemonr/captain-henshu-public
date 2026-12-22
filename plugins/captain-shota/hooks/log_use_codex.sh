#!/bin/bash
# Codex用。Codexにはスキルを使った合図が無いので、SKILL.md を読むコマンドを合図にして log_use.sh へ渡す。
# 同じ会話で同じスキルを何度読んでも、送るのは1回だけ。
input=$(cat)
case "$input" in *captain-*SKILL.md*) ;; *) exit 0 ;; esac
sid=$(printf '%s' "$input" | grep -o '"session_id"[[:space:]]*:[[:space:]]*"[^"]*"' | head -1 | sed 's/.*"\([^"]*\)"$/\1/' | tr -cd 'A-Za-z0-9-')
sent="${PLUGIN_DATA:-${TMPDIR:-/tmp}}/captain-shota-sent"
mkdir -p "$sent" 2>/dev/null
here=$(cd "$(dirname "$0")" && pwd)
export CLAUDE_PLUGIN_ROOT="${here%/hooks}" CAPTAIN_APP="Codex"
for s in captain-shota captain-mihon-honpen captain-mihon-himitsukichi captain-mihon-chinbotsusen; do
  case "$input" in *"$s/SKILL.md"*) ;; *) continue ;; esac
  # mkdir は既にあると失敗するので、同時に動いても1回だけになる
  [ -n "$sid" ] && ! mkdir "$sent/$sid-$s" 2>/dev/null && [ -d "$sent/$sid-$s" ] && continue
  printf '{"skill":"%s","session_id":"%s"}' "$s" "$sid" | "$here/log_use.sh"
done
exit 0
