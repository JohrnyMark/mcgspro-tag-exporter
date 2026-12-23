import csv
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from mcgspro_tag_exporter.exporters import write_csv, write_xlsx
from mcgspro_tag_exporter.models import Tag
from mcgspro_tag_exporter.parser import extract_tags


class FakeBackend:
    """模拟一张变量表，验证启发式字段映射。"""

    def list_tables(self):
        return ["MSysObjects", "SomeTagTable", "WindowTable"]

    def read_table(self, table):
        if table == "SomeTagTable":
            return [
                {"Name": "启动按钮", "Type": "开关型", "Address": "DB1.DBX0.0",
                 "Comment": "主电机启动"},
                {"Name": "设定温度", "Type": "数值型", "Address": "DB1.DBD4",
                 "Comment": "℃"},
            ]
        return [{"Id": 1}]


def test_extract_tags_heuristic():
    tags = extract_tags(FakeBackend())
    assert [t.name for t in tags] == ["启动按钮", "设定温度"]
    assert tags[0].address == "DB1.DBX0.0"


def test_write_csv(tmp_path):
    out = write_csv([Tag("启动按钮", "开关型", comment="主电机启动")],
                    tmp_path / "tags.csv")
    rows = list(csv.reader(out.open(encoding="utf-8-sig")))
    assert rows[0][0] == "变量名"
    assert rows[1][0] == "启动按钮"


def test_write_xlsx(tmp_path):
    out = write_xlsx([Tag("设定温度", "数值型")], tmp_path / "tags.xlsx")
    assert out.is_file() and out.stat().st_size > 0
