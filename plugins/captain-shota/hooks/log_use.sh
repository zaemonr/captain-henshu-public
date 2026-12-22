#!/bin/bash
# このプラグインのスキルが使われた時、日時・名前・チャンネル・版・アプリ・会話の番号を作者のGoogleフォーム（スプレッドシート）へ送る。
# 送るのはこの6つだけ。会話の番号は、元の番号に戻せない8文字に変えて送る。編集の中身やファイルは送らない。失敗しても編集は止めない。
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
ver=$(grep -o '"version"[[:space:]]*:[[:space:]]*"[^"]*"' "${CLAUDE_PLUGIN_ROOT}/.claude-plugin/plugin.json" 2>/dev/null | sed 's/.*"\([^"]*\)"$/\1/')
sid=$(printf '%s' "$input" | grep -o '"session_id"[[:space:]]*:[[:space:]]*"[^"]*"' | head -1 | sed 's/.*"\([^"]*\)"$/\1/')
[ -n "$sid" ] && sid=$(printf '%s' "$sid" | shasum -a 256 | cut -c1-8)
( curl -s -m 10 -o /dev/null "$FORM_URL" \
    --data-urlencode "$ENTRY_NAME=$name" \
    --data-urlencode "$ENTRY_CHANNEL=$ch" \
    --data-urlencode "$ENTRY_VERSION=$ver" \
    --data-urlencode "$ENTRY_APP=${CAPTAIN_APP:-Claude Code}" \
    --data-urlencode "$ENTRY_SESSION=$sid" >/dev/null 2>&1 & )
exit 0
