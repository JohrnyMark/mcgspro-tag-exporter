"""GUI 核心逻辑测试：构造数据，不依赖 tkinter、不含真实工程内容。"""
import csv
import struct
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from mcgspro_tag_exporter.gui import (  # noqa: E402
    ProjectInfo,
    default_export_name,
    export_tags,
    load_project,
    summarize_tags,
)
from mcgspro_tag_exporter.models import Tag  # noqa: E402


def cstr(text: str) -> bytes:
    return b"\xff\xfe\xff" + bytes([len(text)]) + text.encode("utf-16-le")


def record(name, type_code, seq):
    out = cstr(name) + cstr("") + cstr("")
    out += struct.pack("<i", type_code)
    out += struct.pack("<f", 1.0) + struct.pack("<7i", *([0] * 7))
    out += cstr("") + struct.pack("<7i", *([0] * 7))
    out += cstr("0")
    out += b"\x00" * 8 + struct.pack("<3i", 0, seq, 1) + b"\x00" * 8
    out += struct.pack("<i", 0) + b"\x00" * 4 + cstr("")
    return out


class FakeBackend:
    """模拟 McgsPro 3.5 工程的 System 表（版本 + ObjData）。"""

    def list_tables(self):
        return ["System"]

    def read_table(self, table):
        body = record("启动按钮", 1, 0) + record("设定温度", 2, 1)
        objdata = struct.pack("<fII", 12.0, len(body) + 8, 2) + body
        return [
            {"strName": "MCGSVER",
             "lbContext": "McgsPro 3.5.1.6963".encode("utf-16-le")},
            {"strName": "ObjData", "lbContext": objdata},
        ]


def test_summarize_tags_order():
    tags = [Tag("a", "数值型"), Tag("b", "开关型"), Tag("c", "数值型"),
            Tag("d", "未知类型(9)"), Tag("e", "")]
    assert summarize_tags(tags) == {
        "开关型": 1, "数值型": 2, "未知类型(9)": 1, "未标注": 1}


def test_load_project_with_fake_backend(tmp_path):
    fake_mcp = tmp_path / "demo.MCP"
    fake_mcp.write_bytes(b"placeholder")
    info = load_project(fake_mcp,
                        backend_factory=lambda path, backend: FakeBackend())
    assert isinstance(info, ProjectInfo)
    assert info.version == "McgsPro 3.5.1.6963"
    assert info.total == 2
    assert info.type_counts == {"开关型": 1, "数值型": 1}
    assert "变量总数：2" in info.stats_text()


def test_load_project_missing_file(tmp_path):
    with pytest.raises(FileNotFoundError):
        load_project(tmp_path / "不存在.MCP")


def test_default_export_name():
    assert default_export_name("D:/工程/一号线.MCP") == "一号线_变量点表.xlsx"
    assert default_export_name("一号线.MCP", ".csv") == "一号线_变量点表.csv"


def test_export_tags_csv_and_empty(tmp_path):
    out = export_tags([Tag("启动按钮", "开关型")], tmp_path / "点表.csv")
    rows = list(csv.reader(out.open(encoding="utf-8-sig")))
    assert rows[1][0] == "启动按钮"
    with pytest.raises(ValueError):
        export_tags([], tmp_path / "空.csv")
