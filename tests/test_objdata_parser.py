"""ObjData BLOB 解析测试：用构造数据，不含任何真实工程内容。"""
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from mcgspro_tag_exporter.parser import parse_objdata, type_name


def cstr(text: str) -> bytes:
    raw = text.encode("utf-16-le")
    return b"\xff\xfe\xff" + bytes([len(text)]) + raw


def record(name, comment, unit, type_code, init, seq, alarm_note=""):
    out = cstr(name) + cstr(comment) + cstr(unit)
    out += struct.pack("<i", type_code)
    out += struct.pack("<f", 1.0) + struct.pack("<7i", 100, 0, 0, 0, 0, -1, 0)
    out += cstr("")
    out += struct.pack("<7i", 0, 0, 0, 10, 0, 0, 0)
    out += cstr(init)
    out += b"\x00" * 8 + struct.pack("<3i", 0, seq, 1) + b"\x00" * 8
    if alarm_note:
        out += struct.pack("<i", 1) + struct.pack("<11i", *([0] * 11))
        out += cstr(alarm_note) + b"\x00" * 4
    else:
        out += struct.pack("<i", 0) + b"\x00" * 4
    out += cstr("")
    return out


def build(records):
    body = b"".join(records)
    return struct.pack("<fII", 12.0, len(body) + 8, len(records)) + body


def test_parse_objdata_field_mapping():
    data = build([
        record("设备0_只读M0000", "", "", 1, "0", 0),
        record("设定温度", "工艺注释", "℃", 2, "25.5", 1, alarm_note="超温报警"),
        record("InputUser1", "系统内建数据对象", "", 3, "0", 2),
    ])
    tags = parse_objdata(data)
    assert [t.name for t in tags] == ["设备0_只读M0000", "设定温度", "InputUser1"]
    assert [t.tag_type for t in tags] == ["开关型", "数值型", "字符型"]
    assert tags[0].device == "设备0" and tags[0].address == "M0000"
    assert tags[0].extra["rw"] == "只读"
    assert tags[1].comment == "工艺注释" and tags[1].unit == "℃"
    assert tags[1].initial_value == "25.5" and tags[1].alarm_note == "超温报警"
    assert tags[2].device == "" and tags[2].extra["seq"] == 2


def test_type_name_unknown_code_not_guessed():
    assert type_name(1) == "开关型"
    assert type_name(99) == "未知类型(99)"
