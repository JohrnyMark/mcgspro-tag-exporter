# 打包 Windows exe（PyInstaller）

目标：给不会装 Python 的工程师一个双击就能用的单文件 exe。
GUI 用标准库 tkinter、解析用纯 Python 的 access-parser，
exe 内不含 ACE/pyodbc，目标机器不需要装任何驱动。

## 前提

- Windows 10/11，Python 3.10+（官网版，安装时勾选 tcl/tk 组件，默认就有）；
- 在仓库根目录执行以下命令（PowerShell 或 cmd 均可）。

## 打包步骤

```powershell
# 1. 建虚拟环境并装依赖（只需第一次）
python -m venv .venv
.venv\Scripts\activate
pip install -e ".[pure]"
pip install pyinstaller

# 2. 打包（配置在仓库根目录 mcgspro-tag-exporter.spec）
pyinstaller mcgspro-tag-exporter.spec

# 3. 产物
#    dist\McgsProTagExporter.exe   单文件、窗口模式、无控制台黑框
```

## 验证清单（打包后在 Windows 上过一遍）

- [ ] 双击 exe 能打开窗口，不弹控制台；
- [ ] 选择一个 .MCP 工程，能显示工程版本、变量总数与类型分布；
- [ ] 表格预览列完整（变量名/类型/连接设备/地址/初始值/注释/单位/报警注释）；
- [ ] 导出 xlsx 用 Excel/WPS 打开中文不乱码；导出 csv 同样；
- [ ] 选一个损坏/非 .MCP 文件，弹中文错误提示而不是闪退；
- [ ] 把 exe 拷到一台没装 Python 的机器（或虚拟机）上重复以上步骤。

## 说明

- spec 里 `console=False` 为窗口模式；调试打包问题时可临时改
  `console=True` 重新打包，看控制台报错。
- `hiddenimports` 显式声明了 `access_parser` 与 `openpyxl`
  （代码里是动态导入，防 PyInstaller 漏收集）。
- 图标：准备 `assets/icon.ico` 后，取消 spec 里 `icon=` 一行的注释。
- 杀毒软件对 PyInstaller 单文件 exe 偶有误报，发布 Release 时
  在说明里注明，并附源码与打包命令供自查。
- 也可以不本地打包：推到 GitHub 后，`.github/workflows/build.yml`
  会在 Windows runner 上跑测试并打包 exe，产物在 Actions 的
  Artifacts 里下载。
