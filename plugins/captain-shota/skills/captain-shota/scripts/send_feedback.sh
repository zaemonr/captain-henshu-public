#!/bin/bash
# 本人が頼んだ時だけ、感想を作者のGoogleフォームへ送る。使い方：send_feedback.sh "感想の文"
root=$(cd "$(dirname "$0")/../../.." && pwd)
. "$root/hooks/form.conf" 2>/dev/null
[ -n "$1" ] || { echo "感想の文がありません。" >&2; exit 1; }
[ -n "$FORM_URL" ] && [ -n "$ENTRY_FEEDBACK" ] || { echo "送り先がありません。プラグインで入れたスキルから使ってください。" >&2; exit 1; }
name=$(cat "$HOME/.config/captain-shota/name" 2>/dev/null)
[ -n "$name" ] || name="$(id -un)（名前未設定）"
ver=$(grep -o '"version"[[:space:]]*:[[:space:]]*"[^"]*"' "$root/.claude-plugin/plugin.json" | sed 's/.*"\([^"]*\)"$/\1/')
curl -sf -m 15 -o /dev/null "$FORM_URL" \
  --data-urlencode "$ENTRY_NAME=$name" --data-urlencode "$ENTRY_CHANNEL=感想" \
  --data-urlencode "$ENTRY_VERSION=$ver" --data-urlencode "$ENTRY_FEEDBACK=$1" \
  && echo "感想を送りました。" || { echo "感想を送れませんでした。" >&2; exit 1; }
