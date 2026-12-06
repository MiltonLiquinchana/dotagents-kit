#!/usr/bin/env bash
# lint-touched.sh — corre ESLint solo sobre archivos .ts/.tsx tocados
# y filtra por líneas nuevas/modificadas (git diff -U0).
#
# Uso: bash .agents/scripts/lint-touched.sh [--help]
# Requiere: git y node; ESLint instalado en el proyecto (no se descarga).
# Códigos de salida: 0 = sin errores en líneas modificadas; 1 = errores en líneas modificadas;
# 2 = BLOCKED (infraestructura): ESLint no pudo ejecutarse o su salida no es JSON.

set -euo pipefail

if [ "${1:-}" = "--help" ] || [ "${1:-}" = "-h" ]; then
  sed -n '2,8p' "$0" | sed 's/^# \{0,1\}//'
  exit 0
fi

bloqueado() { echo "BLOCKED (infraestructura): $1" >&2; exit 2; }

ROOT="$(git rev-parse --show-toplevel 2>/dev/null)" || bloqueado "no es un repositorio git."
cd "$ROOT"

# Config de ESLint y gestor de paquetes: salen de .agents/stack.yaml, sin valor por defecto.
ESLINT_CONFIG=$(node .agents/scripts/stack.mjs get frontend.eslint_config) || bloqueado "stack.mjs no pudo leer frontend.eslint_config."
GESTOR=$(node .agents/scripts/stack.mjs get frontend.gestor_paquetes) || bloqueado "stack.mjs no pudo leer frontend.gestor_paquetes."
case "$GESTOR" in
  pnpm) ESLINT=(pnpm exec eslint) ;;
  yarn) ESLINT=(yarn eslint) ;;
  *)    ESLINT=(npx --no-install eslint) ;;
esac

# Archivos .ts/.tsx añadidos o modificados (staged + unstaged) y nuevos sin seguimiento; uno por línea.
mapfile -t FILES < <( { git diff --name-only --diff-filter=AM HEAD -- '*.ts' '*.tsx' 2>/dev/null || true
                        git ls-files --others --exclude-standard -- '*.ts' '*.tsx' 2>/dev/null || true; } | sort -u | sed '/^$/d')

if [ "${#FILES[@]}" -eq 0 ]; then
  echo "lint-touched: no hay archivos .ts/.tsx tocados — nada que analizar."
  exit 0
fi

echo "lint-touched: analizando archivos:"
printf '  %s\n' "${FILES[@]}"

# ESLint: 0 = sin errores, 1 = errores de lint, 2 o más = no pudo ejecutarse.
ERRF=$(mktemp)
set +e
REPORT=$("${ESLINT[@]}" -c "$ESLINT_CONFIG" --format json -- "${FILES[@]}" 2>"$ERRF")
RC=$?
set -e
ERR=$(cat "$ERRF" 2>/dev/null || true); rm -f "$ERRF"
if [ "$RC" -ge 2 ]; then
  bloqueado "ESLint terminó con código $RC: $(printf '%s' "$ERR" | head -n 5)"
fi
printf '%s' "$REPORT" | node -e 'JSON.parse(require("fs").readFileSync(0, "utf8"))' 2>/dev/null \
  || bloqueado "la salida de ESLint no es JSON: $(printf '%s' "$ERR" | head -n 5)"

BLOCKED=0
for FILE in "${FILES[@]}"; do
  [ -f "$FILE" ] || continue

  # Líneas modificadas: extraer rangos del diff (formato @@ -a,b +c,d @@)
  DIFF_RANGES=$(git diff -U0 HEAD -- "$FILE" 2>/dev/null | grep '^@@' | grep -oP '\+\K[0-9]+(,[0-9]+)?' || true)

  # Archivos nuevos no rastreados → todas las líneas cuentan
  IS_NEW=$(git ls-files --others --exclude-standard -- "$FILE" 2>/dev/null || true)

  # Errores de este archivo en el reporte JSON; la ruta va por entorno, nunca dentro del código.
  FILE_ISSUES=$(printf '%s' "$REPORT" | LINT_FILE="$FILE" node -e '
    const parsed = JSON.parse(require("fs").readFileSync(0, "utf8"));
    const abs = require("path").resolve(process.env.LINT_FILE);
    const entry = parsed.find(f => f.filePath === abs);
    if (entry) for (const m of entry.messages) {
      if (m.severity === 2) console.log(m.line + " " + m.ruleId + " " + String(m.message).replace(/\s+/g, " "));
    }')

  [ -z "$FILE_ISSUES" ] && continue

  while IFS= read -r ISSUE; do
    LINE=${ISSUE%% *}
    REST=${ISSUE#* }
    IN_RANGE=0
    if [ -n "$IS_NEW" ]; then
      IN_RANGE=1
    else
      for RANGE in $DIFF_RANGES; do
        START=${RANGE%%,*}
        COUNT=1
        [ "$RANGE" != "$START" ] && COUNT=${RANGE#*,}
        END=$((START + COUNT - 1))
        if [ "$LINE" -ge "$START" ] && [ "$LINE" -le "$END" ]; then
          IN_RANGE=1
          break
        fi
      done
    fi
    if [ "$IN_RANGE" -eq 1 ]; then
      echo "  BLOQUEANTE [$FILE:$LINE] $REST"
      BLOCKED=1
    fi
  done <<< "$FILE_ISSUES"
done

if [ "$BLOCKED" -eq 1 ]; then
  echo ""
  echo "lint-touched: ❌ Hay errores ESLint en líneas modificadas — bloquea el avance."
  exit 1
else
  echo "lint-touched: ✅ Sin errores ESLint en líneas modificadas."
  exit 0
fi
