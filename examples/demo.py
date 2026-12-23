"""模拟数据演示：不用真实工程，生成示例点表 Excel/CSV。

运行：python examples/demo.py
输出：examples/demo_tags.xlsx / examples/demo_tags.csv
"""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from mcgspro_tag_exporter.exporters import write_tags
from mcgspro_tag_exporter.models import Tag

# 模拟一个 S7-1200 + McgsPro 的典型工程变量（数据为虚构示例）
DEMO_TAGS = [
    Tag("启动按钮", "开关型", "S7-1200以太网", "DB1.DBX0.0", "0", "主电机启动"),
    Tag("停止按钮", "开关型", "S7-1200以太网", "DB1.DBX0.1", "0", "主电机停止"),
    Tag("电机运行", "开关型", "S7-1200以太网", "DB1.DBX0.2", "0", "运行反馈"),
    Tag("设定温度", "数值型", "S7-1200以太网", "DB1.DBD4", "180", "加热区1设定值 ℃"),
    Tag("实际温度", "数值型", "S7-1200以太网", "DB1.DBD8", "0", "加热区1实际值 ℃"),
    Tag("设定压力", "数值型", "S7-1200以太网", "DB1.DBD12", "0.6", "MPa"),
    Tag("实际压力", "数值型", "S7-1200以太网", "DB1.DBD16", "0", "MPa"),
    Tag("产量计数", "数值型", "S7-1200以太网", "DB1.DBD20", "0", "当日产量"),
    Tag("报警代码", "数值型", "S7-1200以太网", "DB1.DBW24", "0", "0=无报警"),
    Tag("产品型号", "字符型", "S7-1200以太网", "DB1.DBB26", "", "当前配方型号"),
    Tag("急停状态", "开关型", "ModbusRTU_串口", "10001", "0", "安全回路"),
    Tag("环境温度", "数值型", "", "", "0", "内部变量，画面显示用"),
]


def main() -> None:
    here = Path(__file__).resolve().parent
    for name in ("demo_tags.xlsx", "demo_tags.csv"):
        out = write_tags(DEMO_TAGS, here / name)
        print(f"已生成 {out}（{len(DEMO_TAGS)} 个模拟变量）")


if __name__ == "__main__":
    main()
