# Cine y TV: Letterboxd circle packing

Visualiza los registros del Diary de Letterboxd agrupados por tag.

## Actualizar

Doble clic en `publicar.command`. El script:

- si no hay un zip de Letterboxd (`letterboxd-<usuario>-<fecha>-utc.zip`) en la raíz del
  repositorio, lo descarga con `descargar_export.py` (si la descarga falla, corta sin publicar),
- toma el `diary.csv` principal del zip (si hay varios zips, usa el más nuevo),
- regenera `docs/data.js` con `build.py`,
- borra todos los zips de Letterboxd y `diary.csv`,
- commitea solo `docs/data.js` y `docs/index.html`, y hace push.

Desde la terminal acepta un mensaje de commit opcional: `./publicar.command "Corrijo tags de 2019"`.

También se puede dejar un zip a mano (Settings → Import & Export → Export your data): si hay
uno en la carpeta, no se descarga nada.

### Descarga automática del zip

`descargar_export.py` abre Google Chrome (tiene que estar instalado) con un perfil propio del
proyecto, entra a https://letterboxd.com/user/exportdata/ y aprieta «Export Data».

- Con sesión iniciada lo hace sin mostrar ventana.
- La primera vez, o si la sesión venció, abre una ventana de Chrome normal (no automatizada,
  para que la verificación de Cloudflare funcione). Ahí se inicia sesión a mano y después se
  cierra esa ventana con Cmd+Q (no cierra el Chrome de siempre). La descarga sigue sola.
- La contraseña no se guarda. La sesión queda en `.perfil-letterboxd/`, que no se sube a GitHub.

Preparación, una sola vez (crea `.venv/`, que tampoco se sube):

```sh
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
```

Para cerrar la sesión guardada, borrar la carpeta `.perfil-letterboxd/`.

Ni el zip ni `diary.csv` se suben a GitHub (`.gitignore`): solo `docs/data.js`, que tiene totales por año y tag.

## Reglas

- Tags en minúscula y comparación exacta (`cinear` ≠ `cine`).
- Con tag `cine` → círculo **Cine**, subcírculo = el otro tag. Solo `cine` → se ignora.
- Sin `cine` → círculo **TV**, subcírculo = su tag.
- Sin tags → se ignora.
- Año = `Watched Date`. Cada registro cuenta 1.

## GitHub Pages

Settings → Pages → Deploy from a branch → `main` / `/docs`.
