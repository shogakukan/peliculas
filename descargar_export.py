#!/usr/bin/env python3
"""Descarga el export de Letterboxd (zip) en la raíz del proyecto.

Uso:  .venv/bin/python descargar_export.py

Abre Google Chrome con un perfil propio del proyecto (.perfil-letterboxd/, fuera de git),
entra a https://letterboxd.com/user/exportdata/ y aprieta "Export Data" sin mostrar ventana.

Si no hay sesión (primera vez o sesión vencida), abre una ventana de Chrome normal (no
automatizada) con ese mismo perfil para iniciar sesión a mano. Al cerrarla con Cmd+Q,
vuelve a intentar la descarga sin ventana.
La contraseña no se guarda: solo queda la sesión en .perfil-letterboxd/.

Las dos formas de abrir Chrome usan --use-mock-keychain (Playwright lo pone por defecto):
así las cookies se cifran con la misma clave y la sesión de la ventana normal sirve para la
descarga, sin pedir acceso al Llavero de macOS.
"""
import re
import subprocess
import sys
import time
import zipfile
from pathlib import Path

from playwright.sync_api import Error as PlaywrightError
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent
PROFILE = ROOT / ".perfil-letterboxd"
EXPORT_PAGE = "https://letterboxd.com/user/exportdata/"
SIGN_IN_PAGE = "https://letterboxd.com/sign-in/"
EXPORT_BUTTON = "a.export-data-button"
PASSWORD_FIELD = "input[type=password]"
ZIP_NAME = re.compile(r"^letterboxd-.+-\d{4}-\d{2}-\d{2}-\d{2}-\d{2}-utc\.zip$")

DOWNLOAD_TIMEOUT_S = 180  # Letterboxd arma el zip en el momento.


class NotSignedIn(Exception):
    pass


class Failed(Exception):
    pass


def open_chrome(p):
    try:
        return p.chromium.launch_persistent_context(
            str(PROFILE), channel="chrome", headless=True, accept_downloads=True
        )
    except PlaywrightError as e:
        raise Failed(
            "No se pudo abrir Google Chrome. Tiene que estar instalado en /Applications.\n"
            f"Detalle: {e}"
        )


def export(page):
    """Aprieta "Export Data" y guarda el zip. NotSignedIn si Letterboxd pide iniciar sesión."""
    page.goto(EXPORT_PAGE)
    if page.locator(EXPORT_BUTTON).count() == 0:
        raise Failed(f"No se encontró el botón 'Export Data' en {EXPORT_PAGE}.")

    downloads = []
    page.on("download", lambda d: downloads.append(d))
    page.click(EXPORT_BUTTON)

    deadline = time.monotonic() + DOWNLOAD_TIMEOUT_S
    while not downloads:
        if page.locator(PASSWORD_FIELD).count() > 0:
            raise NotSignedIn()
        if time.monotonic() > deadline:
            raise Failed(f"Letterboxd no entregó el zip en {DOWNLOAD_TIMEOUT_S} segundos.")
        page.wait_for_timeout(500)

    download = downloads[0]
    name = download.suggested_filename
    if not ZIP_NAME.match(name):
        download.cancel()
        raise Failed(f"El archivo descargado tiene un nombre inesperado: {name}")
    target = ROOT / name
    download.save_as(target)
    if not zipfile.is_zipfile(target):
        target.unlink()
        raise Failed(f"El archivo descargado no es un zip válido: {name}")
    return target


def sign_in_manually():
    """Abre una ventana de Chrome normal con el perfil del proyecto y espera a que se cierre."""
    print("No hay sesión de Letterboxd guardada (o venció).")
    print("Se abre una ventana de Chrome: iniciá sesión en Letterboxd y después cerrala con Cmd+Q")
    print("(se cierra solo esa ventana, no tu Chrome de siempre). La descarga sigue sola.")
    result = subprocess.run([
        "open", "-n", "-W", "-a", "Google Chrome", "--args",
        f"--user-data-dir={PROFILE}",
        "--use-mock-keychain",
        "--no-first-run",
        "--no-default-browser-check",
        SIGN_IN_PAGE,
    ])
    if result.returncode != 0:
        raise Failed("No se pudo abrir Google Chrome. Tiene que estar instalado en /Applications.")


def try_export(p):
    """Intenta la descarga sin ventana. Devuelve el zip, o None si falta iniciar sesión."""
    ctx = open_chrome(p)
    try:
        return export(ctx.new_page())
    except NotSignedIn:
        return None
    finally:
        ctx.close()


def main():
    with sync_playwright() as p:
        target = try_export(p)
        if target is None:
            sign_in_manually()
            target = try_export(p)
            if target is None:
                raise Failed("Letterboxd sigue pidiendo iniciar sesión: la sesión no quedó guardada.")

    print(f"Descargado: {target.name}")


if __name__ == "__main__":
    try:
        main()
    except Failed as e:
        print(f"ERROR: {e}")
        sys.exit(1)
