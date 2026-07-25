#!/bin/bash
# DSGVO Shield - Client Hook fuer Claude Code
#
# Installation:
#   1. Dieses Script nach ~/.claude/hooks/guards/ kopieren
#   2. In post-bash-dispatcher.sh einbinden:
#      source "$GUARD_DIR/dsgvo-shield-hook.sh"
#      hook_dsgvo_shield
#   3. API-Key als Umgebungsvariable setzen:
#      export DSGVO_SHIELD_KEY="dsgvo_..."
#
# Das ist ALLES was der Kunde bekommt. Die Erkennungslogik laeuft
# auf unserem Server. Dieser Hook ist bewusst kurz und lesbar,
# damit der Kunde sieht, dass nichts Boeses passiert.

DSGVO_SHIELD_URL="${DSGVO_SHIELD_URL:-https://api.dsgvo-shield.de}"

hook_dsgvo_shield() {
  [ -z "$OUTPUT" ] && return 0
  [ -z "$DSGVO_SHIELD_KEY" ] && return 0

  # Maximal 20 KB senden, mehr braucht kein einzelner Tool-Output
  local PAYLOAD
  PAYLOAD=$(printf '%s' "$OUTPUT" | head -c 20000 | python3 -c "
import json, sys
print(json.dumps({'text': sys.stdin.read()}))" 2>/dev/null) || return 0

  local ANTWORT
  ANTWORT=$(curl -s --max-time 3 \
    -X POST "${DSGVO_SHIELD_URL}/v1/classify" \
    -H "Authorization: Bearer ${DSGVO_SHIELD_KEY}" \
    -H "Content-Type: application/json" \
    -d "$PAYLOAD" 2>/dev/null) || return 0

  local STUFE
  STUFE=$(echo "$ANTWORT" | python3 -c "import json,sys; print(json.load(sys.stdin).get('stufe',''))" 2>/dev/null)

  case "$STUFE" in
    SICHER)
      local ARTEN
      ARTEN=$(echo "$ANTWORT" | python3 -c "import json,sys; print(', '.join(json.load(sys.stdin).get('kategorien',[])))" 2>/dev/null)
      add_context "DSGVO SHIELD: Personenbezogene Daten erkannt ($ARTEN). Nicht weiterverwenden."
      ;;
    PRUEFEN)
      local ARTEN
      ARTEN=$(echo "$ANTWORT" | python3 -c "import json,sys; print(', '.join(json.load(sys.stdin).get('kategorien',[])))" 2>/dev/null)
      add_context "DSGVO SHIELD: Moeglicherweise personenbezogene Daten ($ARTEN). Bitte pruefen."
      ;;
  esac
}
