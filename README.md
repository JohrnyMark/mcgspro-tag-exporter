# McgsPro 变量导出工具 / McgsPro Tag Exporter

把昆仑通态 McgsPro 工程（`.MCP`）里的实时数据库变量，一键导出成 Excel / CSV 点表。
Export tags from a Kunlun Tongtai McgsPro project (`.MCP`) to Excel / CSV in one command.

**[下载 Windows 版 EXE](https://github.com/JohrnyMark/mcgspro-tag-exporter/releases/latest/download/McgsProTagExporter.exe)** · [版本说明与校验值](https://github.com/JohrnyMark/mcgspro-tag-exporter/releases/latest) · [使用方法](#使用--usage)

![McgsPro 变量导出工具，预览 17 个模拟变量及其类型、地址、单位和报警注释](docs/images/gui.jpg)

*图中为模拟数据，设备名和地址仅用于演示表格布局。*

> 状态：早期开发（v0.1）。只读导出，绝不修改原工程。已用 McgsPro 3.5.1.6963 真实工程验证解析（变量存于 System.ObjData 序列化块），欢迎提交其他版本的脱敏样本与反馈。
> Status: early development (v0.1). Read-only; never modifies your project. Parser verified against a real McgsPro 3.5.1.6963 project (tags live in the System.ObjData serialized blob) — sanitized samples from other versions welcome.

## 痛点 / Why

做昆仑通态项目的人都懂：

- 变量几十上百个，在实时数据库里一个个翻，交付时要交点表只能手动抄；
- 和 PLC（博途 DB 块等）对点时，变量名、类型、地址、注释要反复核对，抄错一个地址联调半天；
- 接手老项目没文档，先得把变量表导出来才看得懂工程。

McgsPro 自带的部分导入导出（设备信息、配方、报警、多语言）覆盖不到"实时数据库变量 → 一张完整点表"这个最常用需求。本工具补上这一块。

If you commission McgsPro HMIs, you know the pain: dozens to hundreds of tags, hand-copying tag lists for handover docs, and cross-checking names/types/addresses/comments against the PLC program. This tool dumps the realtime-database tags into one clean spreadsheet.

## 功能 / Features

一期（v0.1，只读导出）：

- [x] GUI（tkinter，零额外依赖）：选工程、看版本与变量统计、表格预览、一键导出
- [x] CLI 入口：`mcgspro-tags export 工程.MCP -o 点表.xlsx`
- [x] 导出列：变量名 / 类型（开关/数值/字符）/ 连接设备 / 地址 / 初始值 / 注释 / 单位 / 报警注释
- [x] Excel（.xlsx）与 CSV（UTF-8 BOM，Excel 直接打开不乱码）两种输出
- [x] `inspect` 模式：列出 .MCP 内所有表与字段，用于适配不同 McgsPro 版本
- [x] 真实样本工程验证与字段映射固化（McgsPro 3.5.1.6963；其他版本待验证）
- [ ] 组对象类型编码与成员解析（样本中未出现）
- [ ] 设备/通道真实绑定解析（目前地址列按「设备N_只读/读写<通道>」命名约定拆分）

路线图见 [ROADMAP.md](ROADMAP.md)。后续计划：变量使用情况统计（哪些变量没被画面引用）、与博途变量表比对。更新记录见 [CHANGELOG.md](CHANGELOG.md)。

## 安装 / Install

Windows 用户可直接使用[单文件程序](https://github.com/JohrnyMark/mcgspro-tag-exporter/releases/latest/download/McgsProTagExporter.exe)，无需安装 Python。以下源码安装方式需要 Python 3.10+。

```bash
git clone https://github.com/JohrnyMark/mcgspro-tag-exporter.git
cd mcgspro-tag-exporter
pip install -e .
```

解析后端二选一（见 [docs/format-research.md](docs/format-research.md)）：

1. **纯 Python 解析（默认，推荐）**：`pip install access-parser`，无需安装任何驱动，跨平台、免 32/64 位折腾；
2. **ACE OLEDB（Windows 备选）**：`pip install pyodbc` + 与 Python 位数匹配的 Microsoft ACE OLEDB 16.0/12.0 驱动，兼容性最接近原厂，但安装门槛高。

Excel 输出需要 `openpyxl`（已在依赖中）；只导 CSV 时不需要。

## 使用 / Usage

### 图形界面（推荐给现场工程师）

1. 从 [Releases](https://github.com/JohrnyMark/mcgspro-tag-exporter/releases/latest) 下载 `McgsProTagExporter.exe`，双击运行。
2. 点「选择工程…」打开 `.MCP`，核对工程版本、变量总数、类型分布和表格预览。
3. 点「导出 Excel (.xlsx)」或「导出 CSV (.csv)」，选择保存位置。

自己打包 exe 的方法见 [docs/build.md](docs/build.md)。

装了 Python 也可以直接跑 GUI（标准库 tkinter，零额外依赖）：

```bash
pip install -e ".[pure]"
python -m mcgspro_tag_exporter.gui   # 或 mcgspro-tags-gui
```

### 命令行

```bash
# 导出点表（Excel）
mcgspro-tags export 我的工程.MCP -o 点表.xlsx

# 导出 CSV
mcgspro-tags export 我的工程.MCP -o 点表.csv

# 先看工程里有哪些表和字段（适配新版本时用）
mcgspro-tags inspect 我的工程.MCP

# 没有工程文件？跑模拟数据演示
python examples/demo.py
```

## 原理 / How it works

`.MCP` 本质是 Microsoft Access（Jet/ACE）数据库文件。McgsPro 3.5 中实时数据库变量并不存在普通表里，而是 MFC 序列化后存放在 `System` 表的 `ObjData` BLOB 中；本工具以只读方式打开工程、解析该序列化块，映射字段后写出点表。格式细节见 [docs/format-research.md](docs/format-research.md)。全程不写回、不改动原文件，建议仍先备份工程再操作（好习惯）。

A `.MCP` file is a Microsoft Access (Jet/ACE) database. This tool opens it read-only, locates the realtime-database tag table, maps the fields, and writes a spreadsheet. Your project file is never modified.

## 参与 / Contributing

最缺的是**脱敏样本工程**：不同 McgsPro 版本各一份（删掉客户信息、只留几个变量即可），用来验证表名与字段映射。提 Issue 时请注明 McgsPro 版本号。详见 [CONTRIBUTING.md](CONTRIBUTING.md)。

## 免责声明 / Disclaimer

本项目为社区开源工具，非昆仑通态官方产品，与昆仑通态无关。只读解析工程文件，请自行备份；因使用本工具造成的任何损失作者不承担责任。

Community open-source tool, not affiliated with Kunlun Tongtai. Read-only; back up your projects.

## License

MIT © Johrny Peng
