#!/bin/sh
# Doble clic en Finder: toma el export de Letterboxd (zip) de esta carpeta, regenera
# docs/data.js, borra el zip y diary.csv, commitea la web y la sube a GitHub.
# También se puede correr desde la terminal: ./publicar.command ["mensaje opcional"]
#
# - Si no hay zip, lo descarga de Letterboxd con descargar_export.py. Si la descarga
#   falla, corta sin publicar nada.
# - Si hay varios zips de Letterboxd, usa el de fecha más reciente y borra todos.
# - Solo commitea docs/data.js y docs/index.html.
cd "$(dirname "$0")" || exit 1

WEB_FILES="docs/data.js docs/index.html"

# Zips de export: letterboxd-<usuario>-AAAA-MM-DD-HH-MM-utc.zip, ordenados por esa fecha.
list_zips() {
  ls letterboxd-*-utc.zip 2>/dev/null \
    | sed -E 's/^(.*-([0-9]{4}-[0-9]{2}-[0-9]{2}-[0-9]{2}-[0-9]{2})-utc\.zip)$/\2 \1/' \
    | sort | cut -d' ' -f2-
}
ZIPS=$(list_zips)

if [ -z "$ZIPS" ]; then
  echo "== Descargando el export de Letterboxd"
  [ -x .venv/bin/python ] || {
    echo "ERROR: falta el entorno de Python del proyecto. Crearlo una vez con:"
    echo "  cd \"$(pwd)\" && python3 -m venv .venv && .venv/bin/pip install -r requirements.txt"
    exit 1
  }
  .venv/bin/python descargar_export.py || { echo "ERROR: falló la descarga. No se publicó nada."; exit 1; }
  ZIPS=$(list_zips)
  [ -n "$ZIPS" ] || { echo "ERROR: no apareció el zip después de la descarga."; exit 1; }
  echo
fi

echo "== Generando datos"
ZIP=$(echo "$ZIPS" | tail -n 1)
echo "Usando $ZIP"
# Solo el diary.csv de la raíz del zip (no los de deleted/ ni orphaned/).
unzip -p "$ZIP" diary.csv > diary.csv 2>/dev/null && [ -s diary.csv ] \
  || { rm -f diary.csv; echo "ERROR: $ZIP no tiene diary.csv. No se borró nada."; exit 1; }
python3 build.py || { echo "ERROR: falló build.py. No se borró nada."; exit 1; }

echo "$ZIPS" | while IFS= read -r z; do rm -f "$z"; echo "Borrado: $z"; done
rm -f diary.csv
echo "Borrado: diary.csv"

echo
echo "== Commit"
# shellcheck disable=SC2086
if git diff --quiet HEAD -- $WEB_FILES; then
  echo "Nada nuevo para commitear."
else
  if git diff --quiet HEAD -- docs/data.js; then
    DEFAULT_MSG="Actualizar página ($(date +%Y-%m-%d))"
  else
    DEFAULT_MSG="Actualizar datos ($(date +%Y-%m-%d))"
  fi
  # shellcheck disable=SC2086
  git commit -q -m "${1:-$DEFAULT_MSG}" -- $WEB_FILES || { echo "ERROR: falló el commit"; exit 1; }
  git log -1 --format='%h %s'
fi

echo
echo "== Subiendo a GitHub"
git push -q || { echo "ERROR: falló el push"; exit 1; }
echo "Listo. GitHub Pages tarda ~1 minuto en actualizarse."
