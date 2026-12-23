"""PyInstaller 打包入口（Windows exe）。

直接运行也可以：python run_gui.py（需先 pip install -e . 或把 src 加入 PYTHONPATH）。
"""

import sys
from pathlib import Path

# 未安装包时也能从源码目录直接跑
_src = Path(__file__).resolve().parent / "src"
if _src.is_dir() and str(_src) not in sys.path:
    sys.path.insert(0, str(_src))

from mcgspro_tag_exporter.gui import main

if __name__ == "__main__":
    raise SystemExit(main())
