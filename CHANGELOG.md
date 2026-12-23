# 更新日志 / Changelog

本项目遵循 [Keep a Changelog](https://keepachangelog.com/zh-CN/1.1.0/)
与语义化版本。

## [未发布]

## [0.1.0] - 2026-12-23

首个可用版本。只读导出，绝不修改原工程。

### 新增

- 解析 McgsPro 3.5 工程（`.MCP`，Access/Jet4 数据库）：实时数据库
  变量位于 `System` 表 `ObjData` 序列化块，已用 3.5.1.6963
  真实工程验证；类型编码 1=开关型、2=数值型、3=字符型，
  未知编码如实标注不猜测。
- CLI：`mcgspro-tags export 工程.MCP -o 点表.xlsx`（或 `.csv`），
  `mcgspro-tags inspect 工程.MCP` 查看工程表结构（适配新版本用）。
- GUI（tkinter，零额外依赖）：选择工程、显示版本与变量统计、
  表格预览、一键导出 Excel/CSV。
  入口：`python -m mcgspro_tag_exporter.gui`。
- 导出列：变量名 / 类型 / 连接设备 / 地址 / 初始值 / 注释 / 单位 /
  报警注释；Excel 带筛选与冻结表头，CSV 为 UTF-8 BOM。
- 纯 Python 解析后端（access-parser，免驱动）为默认；
  Windows ACE OLEDB（pyodbc）为备选后端。
- PyInstaller 打包配置（单文件 exe、窗口模式）与
  GitHub Actions 自动测试 + Windows 打包。

### 已知限制

- 组对象类型编码与成员解析未验证（样本中未出现）；
- 连接设备/地址目前按「设备N_只读/读写<通道>」命名约定拆分，
  设备通道真实绑定（WndDevice 序列化块）尚未解析；
- 其他 McgsPro 大版本（如 3.3）格式差异未验证，欢迎提 Issue
  附 `inspect` 输出与脱敏样本。
