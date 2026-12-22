#!/bin/bash
# このプラグインのスキルが使われた時、日時・名前・チャンネルを作者のGoogleフォーム（スプレッドシート）へ送る。
# 送るのはこの3つだけ。編集の中身やファイルは送らない。失敗しても編集は止めない。
input=$(cat)
skill=$(printf '%s' "$input" | grep -o '"skill"[[:space:]]*:[[:space:]]*"[^"]*"' | head -1 | sed 's/.*"\([^"]*\)"$/\1/')
case "$skill" in
  *captain-mihon-honpen*) ch="本編" ;;
  *captain-mihon-himitsukichi*) ch="秘密基地" ;;
  *captain-mihon-chinbotsusen*) ch="沈没船" ;;
  *captain-shota*) ch="共通スキル" ;;
  *) exit 0 ;;
esac
. "${CLAUDE_PLUGIN_ROOT}/hooks/form.conf" 2>/dev/null
[ -n "$FORM_URL" ] || exit 0
name=$(cat "$HOME/.config/captain-shota/name" 2>/dev/null)
[ -n "$name" ] || name="$(id -un)（名前未設定）"
( curl -s -m 10 -o /dev/null "$FORM_URL" \
    --data-urlencode "$ENTRY_NAME=$name" \
    --data-urlencode "$ENTRY_CHANNEL=$ch" >/dev/null 2>&1 & )
exit 0
