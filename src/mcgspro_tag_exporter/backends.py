"""数据库读取后端。

.MCP 本质是 Microsoft Access (Jet/ACE) 数据库（见 docs/format-research.md）。
两个后端，统一接口：list_tables() / read_table(name) -> list[dict]。

- PurePythonBackend：access-parser 纯 Python 解析，免驱动，默认推荐。
- AceBackend：pyodbc + Microsoft ACE OLEDB（Windows，需装与 Python 位数匹配的驱动），兜底。
"""

from __future__ import annotations

from pathlib import Path


class BackendError(RuntimeError):
    pass


class PurePythonBackend:
    name = "pure"

    def __init__(self, path: str | Path):
        try:
            from access_parser import AccessParser
        except ImportError as e:
            raise BackendError(
                "未安装 access-parser，请先 pip install access-parser，"
                "或改用 --backend ace（Windows + ACE 驱动）"
            ) from e
        self._db = AccessParser(str(path))

    def list_tables(self) -> list[str]:
        # catalog 是 {表名: ...} 或表名集合，不同版本结构略有差异，做兼容处理
        catalog = self._db.catalog
        if isinstance(catalog, dict):
            return sorted(str(k) for k in catalog.keys())
        return sorted(str(t) for t in catalog)

    def table_columns(self, table: str) -> list[str]:
        return list(self._db.parse_table(table).keys())

    def read_table(self, table: str) -> list[dict]:
        # access-parser 返回 {列名: [各行值]} 的列式结构，转成行式 dict 列表
        parsed = self._db.parse_table(table)
        if not parsed:
            return []
        columns = list(parsed.keys())
        row_count = max(len(parsed[c]) for c in columns)
        rows = []
        for i in range(row_count):
            rows.append({c: (parsed[c][i] if i < len(parsed[c]) else None)
                         for c in columns})
        return rows


class AceBackend:
    name = "ace"

    def __init__(self, path: str | Path):
        try:
            import pyodbc
        except ImportError as e:
            raise BackendError(
                "未安装 pyodbc，请先 pip install pyodbc，并安装与 Python 位数匹配的 "
                "Microsoft ACE OLEDB 16.0/12.0 驱动"
            ) from e
        self._pyodbc = pyodbc
        errors = []
        for driver in ("Microsoft Access Driver (*.mdb, *.accdb)",
                       "Microsoft Access Driver (*.mdb)"):
            try:
                self._conn = pyodbc.connect(
                    f"DRIVER={{{driver}}};DBQ={path};READONLY=1;")
                break
            except Exception as e:  # 驱动不存在或位数不匹配
                errors.append(f"{driver}: {e}")
        else:
            raise BackendError("ACE 驱动连接失败（检查驱动是否安装、位数是否与 Python 匹配）：\n"
                               + "\n".join(errors))

    def list_tables(self) -> list[str]:
        cur = self._conn.cursor()
        return sorted(row.table_name for row in cur.tables(tableType="TABLE"))

    def table_columns(self, table: str) -> list[str]:
        cur = self._conn.cursor()
        cur.execute(f"SELECT * FROM [{table}] WHERE 1=0")
        return [d[0] for d in cur.description]

    def read_table(self, table: str) -> list[dict]:
        cur = self._conn.cursor()
        cur.execute(f"SELECT * FROM [{table}]")
        columns = [d[0] for d in cur.description]
        return [dict(zip(columns, row)) for row in cur.fetchall()]


def open_backend(path: str | Path, backend: str = "pure"):
    if backend == "pure":
        return PurePythonBackend(path)
    if backend == "ace":
        return AceBackend(path)
    raise BackendError(f"未知后端: {backend}（可选 pure / ace）")
