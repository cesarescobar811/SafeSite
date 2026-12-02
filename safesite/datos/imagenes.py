"""imagenes.py - Fotos de las infracciones guardadas dentro de infracciones.db."""
import os
import sqlite3
from contextlib import closing

from safesite import config
from safesite.datos import base_datos


def _conectar(db_path: str | None = None) -> sqlite3.Connection:
    return sqlite3.connect(db_path or config.DB_PATH)


def _crear_tabla(con: sqlite3.Connection) -> None:
    con.execute(
        """
        CREATE TABLE IF NOT EXISTS imagenes_infracciones (
            id_infraccion INTEGER PRIMARY KEY,
            foto          BLOB NOT NULL
        )
        """
    )


def guardar(id_infraccion: int, datos: bytes, db_path: str | None = None) -> None:
    """Guarda (o reemplaza) la foto de una infracción dentro de la base de datos."""
    with closing(_conectar(db_path)) as con, con:
        _crear_tabla(con)
        con.execute(
            "INSERT OR REPLACE INTO imagenes_infracciones (id_infraccion, foto) "
            "VALUES (?, ?)",
            (id_infraccion, datos),
        )


def obtener(id_infraccion: int, db_path: str | None = None) -> bytes | None:
    """Devuelve los bytes de la foto de la infracción, o None si no hay."""
    try:
        with closing(_conectar(db_path)) as con:
            fila = con.execute(
                "SELECT foto FROM imagenes_infracciones WHERE id_infraccion = ?",
                (id_infraccion,),
            ).fetchone()
    except sqlite3.Error:  # por ejemplo, la tabla todavía no existe
        return None
    return bytes(fila[0]) if fila else None


def sincronizar(db_path: str | None = None) -> int:
    """Copia a la base las fotos que solo existen como archivo JPG.

    Devuelve cuántas fotos se importaron.
    """
    importadas = 0
    with closing(_conectar(db_path)) as con, con:
        _crear_tabla(con)
        pendientes = con.execute(
            "SELECT i.id, i.ruta_captura FROM infracciones i "
            "LEFT JOIN imagenes_infracciones m ON m.id_infraccion = i.id "
            "WHERE m.id_infraccion IS NULL"
        ).fetchall()
        for id_infraccion, ruta in pendientes:
            ruta_abs = base_datos._a_absoluta(ruta)
            if not os.path.isfile(ruta_abs):
                continue
            try:
                with open(ruta_abs, "rb") as f:
                    datos = f.read()
            except OSError:
                continue
            if not datos:
                continue
            con.execute(
                "INSERT OR REPLACE INTO imagenes_infracciones (id_infraccion, foto) "
                "VALUES (?, ?)",
                (id_infraccion, datos),
            )
            importadas += 1
    return importadas