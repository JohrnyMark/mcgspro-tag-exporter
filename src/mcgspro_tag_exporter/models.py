"""点表数据模型。"""

from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Tag:
    """实时数据库中的一个变量（数据对象）。"""

    name: str                       # 变量名
    tag_type: str = ""              # 类型：数值型/开关型/字符型/组对象等
    device: str = ""                # 连接设备（通道所属设备名）
    address: str = ""               # 通道地址，如 DB1.DBD0 / 40001
    initial_value: str = ""         # 初始值
    comment: str = ""               # 注释
    unit: str = ""                  # 工程单位
    alarm_note: str = ""            # 报警注释
    extra: dict = field(default_factory=dict)  # 未映射的原始字段，保留备查

    def as_row(self) -> list[str]:
        return [self.name, self.tag_type, self.device, self.address,
                self.initial_value, self.comment, self.unit, self.alarm_note]


COLUMNS = ["变量名", "类型", "连接设备", "地址", "初始值", "注释", "单位", "报警注释"]
