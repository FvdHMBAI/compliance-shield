#!/bin/bash
# DSGVO Shield — client hook for Claude Code
#
# Installation:
#   1. Copy this script to ~/.claude/hooks/guards/
#   2. Source it from post-bash-dispatcher.sh:
#      source "$GUARD_DIR/dsgvo-shield-hook.sh"
#      hook_dsgvo_shield
#   3. Set the API key as an environment variable:
#      export DSGVO_SHIELD_KEY="dsgvo_..."
#
# Detection runs on the Shield server. This hook is deliberately short and
# readable so customers can inspect exactly what it sends and receives.

DSGVO_SHIELD_URL="${DSGVO_SHIELD_URL:-https://api.dsgvo-shield.de}"

hook_dsgvo_shield() {
  [ -z "$OUTPUT" ] && return 0
  [ -z "$DSGVO_SHIELD_KEY" ] && return 0

  # Limit each tool output to 20 KB.
  local PAYLOAD
  PAYLOAD=$(printf '%s' "$OUTPUT" | head -c 20000 | python3 -c "
import json, sys
print(json.dumps({'text': sys.stdin.read()}))" 2>/dev/null) || return 0

  local RESPONSE
  if ! RESPONSE=$(curl -sf --max-time 3 \
    -X POST "${DSGVO_SHIELD_URL}/v2/classify" \
    -H "Authorization: Bearer ${DSGVO_SHIELD_KEY}" \
    -H "Content-Type: application/json" \
    -d "$PAYLOAD" 2>/dev/null); then
    add_context "DSGVO SHIELD: The service could not verify this output. Check service availability and client/server versions before sharing it."
    return 0
  fi

  local LEVEL
  LEVEL=$(echo "$RESPONSE" | python3 -c "import json,sys; print(json.load(sys.stdin).get('level',''))" 2>/dev/null)

  case "$LEVEL" in
    DETECTED)
      local CATEGORIES
      CATEGORIES=$(echo "$RESPONSE" | python3 -c "import json,sys; print(', '.join(json.load(sys.stdin).get('categories',[])))" 2>/dev/null)
      add_context "DSGVO SHIELD: Personal data detected ($CATEGORIES). Do not share or reuse it."
      ;;
    REVIEW)
      local CATEGORIES
      CATEGORIES=$(echo "$RESPONSE" | python3 -c "import json,sys; print(', '.join(json.load(sys.stdin).get('categories',[])))" 2>/dev/null)
      add_context "DSGVO SHIELD: Possible personal data ($CATEGORIES). Review before sharing."
      ;;
    CLEAR)
      ;;
    *)
      add_context "DSGVO SHIELD: Unknown API response schema. Treat this output as unverified and check the client/server versions."
      ;;
  esac
}
