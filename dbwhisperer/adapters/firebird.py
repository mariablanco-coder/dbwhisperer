"""Adapter para Firebird usando firebirdsql (pure Python, sin DLLs).

Requiere la dependencia:
    pip install firebirdsql

Alternativa a fdb, que requiere una DLL cliente de Firebird nativa.
firebirdsql habla directamente el protocolo Firebird sobre TCP y no
tiene dependencias binarias, por lo que funciona igual en Windows,
macOS y Linux sin ajustes.
"""

from __future__ import annotations

from urllib.parse import urlparse

from dbwhisperer.adapters.base import Column, DBAdapter, Schema, Table

try:
    import firebirdsql  # type: ignore
except ImportError:  # pragma: no cover
    firebirdsql = None


class FirebirdAdapter(DBAdapter):
    """Adapter para bases de datos Firebird.

    Connection string:
        firebird://user:password@host:port/path/to/database.fdb

    En Windows, usa barras normales en la ruta, aunque sea absoluta:
        firebird://user:password@localhost:3050/C:/data/mydb.fdb
    """

    def __init__(self, connection_string: str) -> None:
        super().__init__(connection_string)
        if firebirdsql is None:
            raise RuntimeError(
                "El driver 'firebirdsql' no está instalado.\n"
                "Instálalo con: pip install firebirdsql"
            )

        parsed = urlparse(connection_string)
        if parsed.scheme != "firebird":
            raise ValueError(f"Esquema no soportado: {parsed.scheme}")

        self.host = parsed.hostname or "localhost"
        self.port = parsed.port or 3050
        if not parsed.username or not parsed.password:
            raise ValueError(
                "El connection string de Firebird debe incluir usuario y contraseña: "
                "firebird://user:password@host:port/path/to/db.fdb"
            )
        self.user = parsed.username
        self.password = parsed.password

        # En Windows, urlparse deja "/C:/data/mydb.fdb"; quitamos la barra inicial
        raw_path = parsed.path
        if raw_path.startswith("/") and len(raw_path) > 2 and raw_path[2] == ":":
            raw_path = raw_path[1:]
        self.database = raw_path

        self._conn = None

    def connect(self) -> None:
        self._conn = firebirdsql.connect(
            host=self.host,
            port=self.port,
            user=self.user,
            password=self.password,
            database=self.database,
            charset="UTF8",
        )

    def close(self) -> None:
        if self._conn is not None:
            self._conn.close()
            self._conn = None

    def dialect(self) -> str:
        return "firebird"

    def get_schema(self) -> Schema:
        if self._conn is None:
            raise RuntimeError("Adapter no conectado.")

        cursor = self._conn.cursor()

        # Tablas de usuario (excluye las de sistema RDB$* y vistas)
        cursor.execute(
            "SELECT TRIM(RDB$RELATION_NAME) FROM RDB$RELATIONS "
            "WHERE RDB$SYSTEM_FLAG = 0 AND RDB$VIEW_BLR IS NULL "
            "ORDER BY RDB$RELATION_NAME"
        )
        table_names = [row[0] for row in cursor.fetchall()]

        # Mapeo de tipos numéricos de Firebird a nombres legibles
        # Ver: https://firebirdsql.org/refdocs/langrefupd25-appx-fldtype.html
        type_map = {
            7: "SMALLINT",
            8: "INTEGER",
            10: "FLOAT",
            12: "DATE",
            13: "TIME",
            14: "CHAR",
            16: "BIGINT",
            27: "DOUBLE",
            35: "TIMESTAMP",
            37: "VARCHAR",
            261: "BLOB",
        }

        tables = []
        for tname in table_names:
            cursor.execute(
                "SELECT TRIM(rf.RDB$FIELD_NAME) AS name, "
                "       f.RDB$FIELD_TYPE AS type_code, "
                "       rf.RDB$NULL_FLAG "
                "FROM RDB$RELATION_FIELDS rf "
                "JOIN RDB$FIELDS f ON rf.RDB$FIELD_SOURCE = f.RDB$FIELD_NAME "
                "WHERE rf.RDB$RELATION_NAME = ? "
                "ORDER BY rf.RDB$FIELD_POSITION",
                (tname,),
            )
            columns = [
                Column(
                    name=row[0],
                    type=type_map.get(row[1], f"TYPE_{row[1]}"),
                    nullable=not bool(row[2]),
                )
                for row in cursor.fetchall()
            ]
            tables.append(Table(name=tname, columns=columns))

        return Schema(tables=tables)

    def execute(self, sql: str) -> tuple[list[str], list[tuple]]:
        if self._conn is None:
            raise RuntimeError("Adapter no conectado.")
        cursor = self._conn.cursor()
        cursor.execute(sql)
        rows = cursor.fetchall()
        column_names = (
            [desc[0] for desc in cursor.description] if cursor.description else []
        )
        return column_names, [tuple(row) for row in rows]
