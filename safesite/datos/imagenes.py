"""imagenes.py - Fotos de las infracciones guardadas dentro de infracciones.db."""
import sqlite3
from contextlib import closing

from safesite import config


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