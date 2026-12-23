"""变量定位与字段映射。

已用 McgsPro 3.5.1.6963 样本工程验证（2026-12-23，见
docs/format-research.md）：

- .MCP 是 Access/Jet4 数据库，共 12 张用户表；
- 实时数据库变量不在 ``Data`` 表里（该表只有表结构、0 行），而是
  MFC 序列化后存在 ``System`` 表 ``strName='ObjData'`` 行的
  ``lbContext`` BLOB 中；
- ObjData 头：float32 格式版本(12.0) + uint32 载荷长度 + uint32 变量数；
- 每条变量记录：CString 变量名 / CString 注释 / CString 单位 /
  int32 类型编码 / 定长字段块（内含一个 CString）/ CString 初始值 /
  尾部字段块（序号、来源标志、报警块、报警注释 CString 等）；
- 类型编码：1=开关型、2=数值型、3=字符型（样本中系统内建字符对象
  为 3、设备开关通道为 1、数值通道为 2，置信度高）；组对象编码
  样本中未出现，未确认，不猜测。
- 设备/通道绑定不在 ObjData 记录内（应在 WndDevice 的 lbObjects
  序列化块中，未解析）；变量名形如「设备N_只读/读写<通道>」时，
  按命名约定拆出连接设备与地址（启发式，extra 中标注来源）。

``Data`` 表结构（iDataID/strName/strNote/strUnit/iDataType/.../
strInitValue/...）与 ObjData 记录字段一一对应，疑似旧版本或编译
中间表；若某版本 Data 表有行，extract_tags 也能直接读它。
"""

from __future__ import annotations

import re
import struct

from .backends import BackendError
from .models import Tag

# 已用真实样本验证过的映射（验证版本：McgsPro 3.5.1.6963）
KNOWN_MAPPINGS: dict = {
    "mcgspro-3.5": {
        "source_table": "System",
        "source_key": "ObjData",          # System.strName
        "source_column": "lbContext",     # BLOB
        "version_key": "MCGSVER",         # System.strName，值为版本字符串
        "record_fields": ["strName", "strNote", "strUnit", "iDataType",
                          "strInitValue", "alarmNote"],
        "type_codes": {1: "开关型", 2: "数值型", 3: "字符型"},
        # Data 表（结构对应、样本中 0 行）字段映射
        "data_table": "Data",
        "data_fields": {
            "name": "strName", "comment": "strNote", "unit": "strUnit",
            "tag_type": "iDataType", "initial_value": "strInitValue",
        },
    },
}

TYPE_CODES: dict[int, str] = KNOWN_MAPPINGS["mcgspro-3.5"]["type_codes"]

# 启发式字段别名（中英文常见命名，仅用于候选发现，不作为最终映射依据）
_FIELD_HINTS = {
    "name": ("name", "tagname", "varname", "objectname", "名称", "变量名", "对象名"),
    "tag_type": ("type", "tagtype", "datatype", "类型", "变量类型"),
    "device": ("device", "devicename", "设备", "连接设备"),
    "address": ("address", "addr", "channel", "地址", "通道地址"),
    "initial_value": ("initial", "initvalue", "defaultvalue", "初始值"),
    "comment": ("comment", "remark", "description", "注释", "说明"),
}

# 设备通道变量命名约定：设备0_只读M0000 / 设备0_读写DDF0060
_DEVICE_NAME_RE = re.compile(r"^(设备\d+)_(只读|读写)(.+)$")


def type_name(code) -> str:
    try:
        code = int(code)
    except (TypeError, ValueError):
        return "" if code is None else str(code)
    return TYPE_CODES.get(code, f"未知类型({code})")


class _Reader:
    """ObjData BLOB 的顺序读取器（MFC CArchive 风格）。"""

    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0

    def read(self, n: int) -> bytes:
        chunk = self.data[self.pos:self.pos + n]
        if len(chunk) != n:
            raise BackendError("ObjData 数据截断，格式可能与已验证版本不同")
        self.pos += n
        return chunk

    def i32(self) -> int:
        return struct.unpack("<i", self.read(4))[0]

    def u32(self) -> int:
        return struct.unpack("<I", self.read(4))[0]

    def f32(self) -> float:
        return struct.unpack("<f", self.read(4))[0]

    def cstring(self) -> str:
        """MFC Unicode CString：FF FE FF + 长度字节 + UTF-16LE 文本。

        长度 0xFF 时后跟 uint16 长度，0xFFFF 时后跟 uint32 长度。
        """
        marker = self.read(3)
        if marker != b"\xff\xfe\xff":
            raise BackendError(
                f"ObjData 偏移 {self.pos - 3} 处期望 CString 标记，"
                f"实际 {marker.hex()}，格式可能与已验证版本不同")
        length = self.read(1)[0]
        if length == 0xFF:
            length = struct.unpack("<H", self.read(2))[0]
            if length == 0xFFFF:
                length = self.u32()
        return self.read(length * 2).decode("utf-16-le", errors="replace")


def _split_device(name: str) -> tuple[str, str, str]:
    m = _DEVICE_NAME_RE.match(name)
    if m:
        return m.group(1), m.group(3), m.group(2)
    return "", "", ""


def parse_objdata(data: bytes) -> list[Tag]:
    """解析 System.ObjData BLOB，返回变量列表。"""
    r = _Reader(data)
    fmt_version = r.f32()
    payload_len = r.u32()
    count = r.u32()
    tags: list[Tag] = []
    for _ in range(count):
        name = r.cstring()
        comment = r.cstring()
        unit = r.cstring()
        type_code = r.i32()
        # 定长字段块：float + 7 个 int32，中间夹一个 CString
        # （对应 Data 表 bAutoSave/SaveSpan/.../IDs 等，语义未逐一确认）
        block_float = r.f32()
        block_ints = [r.i32() for _ in range(7)]
        block_str = r.cstring()
        block_ints2 = [r.i32() for _ in range(7)]
        initial_value = r.cstring()
        # 尾部：8 字节时间类字段 + 未知 int + 序号 + 来源标志
        r.read(8)
        tail_unknown = r.i32()
        seq = r.i32()
        source_flag = r.i32()
        r.read(8)  # 两个保留 int32
        alarm_flag = r.i32()
        alarm_note = ""
        alarm_ints: list[int] = []
        if alarm_flag:
            alarm_ints = [r.i32() for _ in range(11)]
            alarm_note = r.cstring()
            r.read(4)
        else:
            r.read(4)
        tail_str = r.cstring()
        device, address, rw = _split_device(name)
        tags.append(Tag(
            name=name,
            tag_type=type_name(type_code),
            device=device,
            address=address,
            initial_value=initial_value,
            comment=comment,
            unit=unit,
            alarm_note=alarm_note,
            extra={
                "type_code": type_code,
                "seq": seq,
                "source_flag": source_flag,
                "rw": rw,
                "device_source": "name-convention" if device else "",
                "block_float": block_float,
                "block_ints": block_ints + block_ints2,
                "block_str": block_str,
                "tail_unknown": tail_unknown,
                "alarm_ints": alarm_ints,
                "tail_str": tail_str,
                "objdata_format_version": fmt_version,
                "objdata_payload_len": payload_len,
            },
        ))
    return tags


def _system_rows(backend) -> dict[str, object]:
    if "System" not in backend.list_tables():
        return {}
    return {row.get("strName"): row.get("lbContext")
            for row in backend.read_table("System")}


def project_version(backend) -> str:
    raw = _system_rows(backend).get("MCGSVER")
    if isinstance(raw, (bytes, bytearray)):
        return raw.decode("utf-16-le", errors="replace").strip("\x00").strip()
    return ""


def inspect_project(backend) -> dict[str, list[str]]:
    """返回 {表名: [字段名...]}，用于适配新版本时收集结构。"""
    result = {}
    for table in backend.list_tables():
        if table.startswith("MSys"):  # Access 系统表
            continue
        try:
            rows = backend.read_table(table)
        except Exception as e:
            result[table] = [f"<读取失败: {e}>"]
            continue
        result[table] = list(rows[0].keys()) if rows else []
    return result


def inspect_summary(backend) -> list[str]:
    """表结构摘要行：表名、行数、字段；附版本与 ObjData 变量数。"""
    lines = []
    version = project_version(backend)
    if version:
        lines.append(f"工程版本: {version}")
    for table in backend.list_tables():
        if table.startswith("MSys"):
            continue
        try:
            rows = backend.read_table(table)
        except Exception as e:
            lines.append(f"[{table}] <读取失败: {e}>")
            continue
        columns = list(rows[0].keys()) if rows else []
        if not columns and hasattr(backend, "table_columns"):
            try:
                columns = backend.table_columns(table)
            except Exception:
                columns = []
        lines.append(f"[{table}] {len(rows)} 行: {', '.join(columns)}")
    obj = _system_rows(backend).get("ObjData")
    if isinstance(obj, (bytes, bytearray)) and len(obj) >= 12:
        count = struct.unpack_from("<I", obj, 8)[0]
        lines.append(f"System.ObjData: {len(obj)} 字节，变量 {count} 个")
    return lines


def _match_field(columns: list[str], hints: tuple[str, ...]) -> str | None:
    lowered = {c.lower(): c for c in columns}
    for hint in hints:
        if hint in lowered:
            return lowered[hint]
    for col in columns:
        if any(hint in col.lower() for hint in hints):
            return col
    return None


def find_tag_candidates(backend) -> list[dict]:
    """启发式找变量表候选，返回 [{table, rows, fields:{逻辑字段:实际列名}}]。"""
    candidates = []
    for table, columns in inspect_project(backend).items():
        if not columns or columns[0].startswith("<"):
            continue
        fields = {logical: _match_field(columns, hints)
                  for logical, hints in _FIELD_HINTS.items()}
        if fields["name"]:  # 至少要有名称类字段
            score = sum(1 for v in fields.values() if v)
            candidates.append({"table": table, "columns": columns,
                               "fields": fields, "score": score})
    return sorted(candidates, key=lambda c: -c["score"])


def _tags_from_data_table(rows: list[dict]) -> list[Tag]:
    fields = KNOWN_MAPPINGS["mcgspro-3.5"]["data_fields"]
    tags = []
    for row in rows:
        name = str(row.get(fields["name"]) or "").strip()
        if not name:
            continue
        device, address, rw = _split_device(name)
        tags.append(Tag(
            name=name,
            tag_type=type_name(row.get(fields["tag_type"])),
            device=device,
            address=address,
            initial_value=str(row.get(fields["initial_value"]) or ""),
            comment=str(row.get(fields["comment"]) or ""),
            unit=str(row.get(fields["unit"]) or ""),
            extra={"rw": rw},
        ))
    return tags


def extract_tags(backend, table: str | None = None) -> list[Tag]:
    """提取变量列表。

    优先顺序（已验证路径在前）：
    1. System.ObjData BLOB（McgsPro 3.5.1.6963 样本验证）；
    2. Data 表有行时按已知字段映射读；
    3. 启发式候选表（未知版本兜底）。
    指定 table 时只读该表（启发式字段匹配）。
    """
    if table is None:
        obj = _system_rows(backend).get("ObjData")
        if isinstance(obj, (bytes, bytearray)) and len(obj) >= 12:
            return parse_objdata(bytes(obj))
        if "Data" in backend.list_tables():
            rows = backend.read_table("Data")
            if rows:
                return _tags_from_data_table(rows)
        candidates = find_tag_candidates(backend)
        if not candidates:
            raise BackendError(
                "没找到变量数据（无 System.ObjData、Data 表为空）。"
                "先跑 `mcgspro-tags inspect 工程.MCP` 看表结构，"
                "并把输出（注明 McgsPro 版本）提 Issue 帮我们固化映射。")
        chosen = candidates[0]
        table, fields = chosen["table"], chosen["fields"]
    else:
        rows = backend.read_table(table)
        columns = list(rows[0].keys()) if rows else []
        fields = {logical: _match_field(columns, hints)
                  for logical, hints in _FIELD_HINTS.items()}

    tags = []
    for row in backend.read_table(table):
        def val(logical: str) -> str:
            col = fields.get(logical)
            v = row.get(col) if col else None
            return "" if v is None else str(v)

        name = val("name").strip()
        if not name:
            continue
        mapped = {c for c in fields.values() if c}
        tags.append(Tag(
            name=name,
            tag_type=val("tag_type"),
            device=val("device"),
            address=val("address"),
            initial_value=val("initial_value"),
            comment=val("comment"),
            extra={k: v for k, v in row.items() if k not in mapped},
        ))
    return tags
