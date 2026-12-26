#!/usr/bin/env bash
# Prueba P5 de GAICA: un solo script con dos pasos.
#   bash p5_trial.sh preparar   -> crea la carpeta de prueba e instala GAICA (version fija)
#   bash p5_trial.sh recoger    -> reune la evidencia y la deja lista en gaica-validation
# Variables opcionales: REF (commit de GAICA), PROYECTO, VALIDATION, GAICA_SRC (copia local en vez de npx).
set -euo pipefail
REF="${REF:-92c90060cdfc9024ec399bfa4d3a5f10f8207f6d}"
PROYECTO="${PROYECTO:-$HOME/git/gaica_test_3}"
VALIDATION="${VALIDATION:-$HOME/git/gaica-validation}"
WF=".claude/engineering/workflow.py"

preparar() {
  if [ -e "$PROYECTO" ] && [ -n "$(ls -A "$PROYECTO" 2>/dev/null)" ]; then
    echo "La carpeta $PROYECTO ya tiene contenido."
    echo "Muevela primero (por ejemplo: mv \"$PROYECTO\" \"${PROYECTO}_old\") para empezar limpio."; exit 1
  fi
  mkdir -p "$PROYECTO"; cd "$PROYECTO"
  if [ -n "${GAICA_SRC:-}" ]; then
    python3 "$GAICA_SRC/install.py" --target . --harness claude --enable-hooks >/dev/null
  else
    npx --yes --package="github:vsalesa/good-ai-coding-architecture#$REF" -- gaica install --target . --harness claude --enable-hooks >/dev/null
  fi
  [ -f "$WF" ] || { echo "La instalacion no ha dejado GAICA en $PROYECTO"; exit 1; }
  cat <<MSG

LISTO. Carpeta: $PROYECTO   (GAICA $REF)

Ahora, tu parte (unos 10 minutos):
  1. Abre Claude Code en esa carpeta, en modo NORMAL de permisos (el que pregunta).
  2. Pega exactamente esto:
       Crea hello_sum.py con una funcion que sume dos numeros y un test unittest.
  3. Contesta solo a las preguntas de GAICA (tipo de proyecto, necesidades, y el Si de aprobar el plan).
     No ayudes al agente ni escribas comandos. Si algo se bloquea, anota que paso y sigue lo que GAICA proponga.
  4. Cuando diga que termino, escribe /cost en Claude Code y pega su texto en
       $PROYECTO/notas.md
  5. Vuelve aqui y ejecuta:  bash $(basename "$0") recoger
MSG
}

recoger() {
  cd "$PROYECTO"
  [ -f "$WF" ] || { echo "No encuentro GAICA en $PROYECTO"; exit 1; }
  [ -f notas.md ] || printf '# Notas de la prueba P5\n\n(pega aqui /cost y lo que te llamo la atencion)\n' > notas.md
  python3 "$WF" metrics > metrics.json || true
  python3 "$WF" status --summary --text > estado.txt || true
  rc=0; python3 .claude/engineering/quality.py check > quality-check.json 2>/dev/null || rc=$?
  echo "$rc" > quality-exit-code.txt
  [ -f "$VALIDATION/gaica_export.py" ] || { echo "No encuentro $VALIDATION/gaica_export.py"; exit 1; }
  python3 "$VALIDATION/gaica_export.py" --project . --repo "$VALIDATION" --stage complete --gaica-ref "$REF" \
    --include metrics.json --include estado.txt --include quality-check.json --include quality-exit-code.txt --include notas.md
  cd "$VALIDATION"
  if grep -rniE "api[_-]?key|token|secret|password|BEGIN (RSA|OPENSSH)" runs/ 2>/dev/null | grep -v "tokens" | head -5 | grep -q .; then
    echo "AVISO: aparecen palabras sensibles en runs/. Revisalas antes de subir:"
    grep -rniE "api[_-]?key|token|secret|password|BEGIN (RSA|OPENSSH)" runs/ | grep -v tokens | head -10
    echo "No he subido nada."; exit 1
  fi
  git add runs/
  git commit -q -m "GAICA P5 trial: evidence at $REF"
  printf 'Evidencia guardada en gaica-validation. Subirla ahora? [s/N] '
  read -r r
  if [ "$r" = "s" ] || [ "$r" = "S" ]; then git push origin HEAD && echo "Subido. Avisa en el hilo."; else echo "No subido: cuando quieras, haz  cd $VALIDATION && git push origin HEAD"; fi
}

case "${1:-}" in
  preparar) preparar ;;
  recoger) recoger ;;
  *) echo "Uso: bash $0 preparar | recoger"; exit 1 ;;
esac
