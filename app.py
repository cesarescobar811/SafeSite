"""app.py - Punto de entrada de SafeSite."""
import logging
import os
import sys
import threading
import traceback

from PyQt6.QtCore import QStandardPaths
from PyQt6.QtWidgets import QApplication, QMessageBox

from safesite.config import NOMBRE_APP

_registro = logging.getLogger("safesite")
_registro.setLevel(logging.INFO)
_mostrando_error = False  # evita cuadros de error uno encima de otro

# Módulo que se importa -> paquete que se instala con pip
PAQUETES = {
    "cv2": "opencv-python",
    "ultralytics": "ultralytics",
    "pygame": "pygame-ce",
    "numpy": "numpy",
    "PyQt6": "PyQt6",
}


def _configurar_registro() -> str:
    """Crea el archivo safesite.log donde se anotan los errores y devuelve su ruta."""
    carpeta = QStandardPaths.writableLocation(
        QStandardPaths.StandardLocation.AppDataLocation)
    os.makedirs(carpeta, exist_ok=True)
    ruta = os.path.join(carpeta, "safesite.log")
    manejador = logging.FileHandler(ruta, encoding="utf-8")
    manejador.setFormatter(
        logging.Formatter("%(asctime)s [%(levelname)s] %(message)s"))
    _registro.addHandler(manejador)
    _registro.setLevel(logging.INFO)
    return ruta


def _manejar_excepcion(tipo, valor, traza) -> None:
    """Anota cualquier error no controlado y avisa al usuario con un cuadro."""
    global _mostrando_error
    if issubclass(tipo, KeyboardInterrupt):  # Ctrl+C: salida normal, sin cuadro
        sys.__excepthook__(tipo, valor, traza)
        return
    _registro.error("Excepción no controlada", exc_info=(tipo, valor, traza))
    sys.__excepthook__(tipo, valor, traza)
    if (_mostrando_error or QApplication.instance() is None
            or threading.current_thread() is not threading.main_thread()):
        return  # un cuadro desde otro hilo congelaría la interfaz
    _mostrando_error = True
    try:
        caja = QMessageBox()
        caja.setIcon(QMessageBox.Icon.Critical)
        caja.setWindowTitle(NOMBRE_APP)
        caja.setText("Ocurrió un error inesperado.")
        caja.setInformativeText(f"{tipo.__name__}: {valor}")
        caja.setDetailedText("".join(traceback.format_exception(tipo, valor, traza)))
        caja.exec()
    finally:
        _mostrando_error = False


def _importar_ventana():
    """Importa la ventana principal; si falta una librería, avisa cómo instalarla."""
    try:
        from safesite.ui.ventana_principal import VentanaPrincipal
    except ImportError as e:
        modulo = (e.name or "").split(".")[0]
        if modulo not in PAQUETES:
            raise  # no es una librería externa: es un error real del código
        paquete = PAQUETES[modulo]
        QMessageBox.critical(
            None, NOMBRE_APP,
            f"Falta la librería «{paquete}».\n\n"
            "Instálala ejecutando en la terminal:\n"
            "pip install -r requirements.txt")
        sys.exit(1)
    return VentanaPrincipal


def _sincronizar_fotos() -> None:
    """Pasa a la base de datos las fotos que solo existían como archivo."""
    try:
        from safesite.datos import base_datos, imagenes
        base_datos.init_db()
        importadas = imagenes.sincronizar()
        if importadas:
            _registro.info("Fotos antiguas importadas a la base de datos: %d", importadas)
    except Exception:
        # Un fallo aquí no debe impedir que la aplicación abra
        _registro.exception("No se pudo sincronizar las fotos antiguas")


def main():
    app = QApplication(sys.argv)
    app.setApplicationName(NOMBRE_APP)
    app.setOrganizationName(NOMBRE_APP)
    _configurar_registro()
    sys.excepthook = _manejar_excepcion
    threading.excepthook = lambda a: _manejar_excepcion(
        a.exc_type, a.exc_value, a.exc_traceback)
    VentanaPrincipal = _importar_ventana()
    _sincronizar_fotos()
    ventana = VentanaPrincipal()
    ventana.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()