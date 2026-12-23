"""命令行入口：mcgspro-tags export / inspect。"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from . import __version__
from .backends import BackendError, open_backend
from .exporters import write_tags
from .parser import extract_tags, inspect_summary


def _add_backend_arg(p: argparse.ArgumentParser) -> None:
    p.add_argument("--backend", choices=("pure", "ace"), default="pure",
                   help="解析后端：pure=纯Python免驱动（默认）；ace=Windows ACE OLEDB")


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="mcgspro-tags",
        description="把 McgsPro 工程 (.MCP) 的实时数据库变量导出为 Excel/CSV 点表（只读）")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    p_export = sub.add_parser("export", help="导出变量点表")
    p_export.add_argument("project", help=".MCP 工程文件路径")
    p_export.add_argument("-o", "--output", required=True,
                          help="输出路径，.xlsx 或 .csv")
    p_export.add_argument("--table", default=None,
                          help="手动指定变量所在表名（默认自动发现）")
    _add_backend_arg(p_export)

    p_inspect = sub.add_parser("inspect", help="列出工程内所有表与字段（适配新版本用）")
    p_inspect.add_argument("project", help=".MCP 工程文件路径")
    _add_backend_arg(p_inspect)

    args = parser.parse_args(argv)
    project = Path(args.project)
    if not project.is_file():
        print(f"文件不存在: {project}", file=sys.stderr)
        return 2

    try:
        backend = open_backend(project, args.backend)
        if args.command == "inspect":
            for line in inspect_summary(backend):
                print(line)
            return 0

        tags = extract_tags(backend, table=args.table)
        out = write_tags(tags, args.output)
        print(f"已导出 {len(tags)} 个变量 -> {out}")
        return 0
    except (BackendError, ValueError, RuntimeError) as e:
        print(f"错误: {e}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
