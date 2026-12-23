"""图形界面入口：python -m mcgspro_tag_exporter.gui

用 Python 标准库 tkinter，零额外依赖，方便在工控 Windows 机器上
直接运行或用 PyInstaller 打成单文件 exe（见 docs/build.md）。

逻辑与界面分离：load_project / summarize_tags / default_export_name /
export_tags 不依赖 tkinter，可在无显示环境下被测试导入；
tkinter 只在 main() 里延迟导入。
"""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass, field
from pathlib import Path

from . import __version__
from .backends import open_backend
from .exporters import write_tags
from .models import COLUMNS, Tag
from .parser import extract_tags, project_version

# Treeview 各列宽度（与 COLUMNS 一一对应）
COLUMN_WIDTHS = [220, 90, 140, 140, 90, 260, 70, 260]


@dataclass
class ProjectInfo:
    """打开一个 .MCP 工程后，界面需要展示的全部信息。"""

    path: Path
    version: str = ""                       # 工程版本，如 McgsPro 3.5.1.6963
    tags: list[Tag] = field(default_factory=list)

    @property
    def total(self) -> int:
        return len(self.tags)

    @property
    def type_counts(self) -> dict[str, int]:
        return summarize_tags(self.tags)

    def stats_text(self) -> str:
        parts = [f"工程版本：{self.version or '未知'}",
                 f"变量总数：{self.total}"]
        counts = self.type_counts
        if counts:
            parts.append("类型分布：" + "，".join(
                f"{name} {n}" for name, n in counts.items()))
        return "　|　".join(parts)


def summarize_tags(tags: list[Tag]) -> dict[str, int]:
    """按类型统计变量数，顺序：开关/数值/字符优先，其余按数量降序。"""
    counts = Counter(t.tag_type or "未标注" for t in tags)
    order = ["开关型", "数值型", "字符型"]
    result = {name: counts.pop(name) for name in order if name in counts}
    result.update(sorted(counts.items(), key=lambda kv: -kv[1]))
    return result


def load_project(path: str | Path, backend: str = "pure",
                 backend_factory=None) -> ProjectInfo:
    """只读打开 .MCP 工程，返回版本与变量列表。

    backend_factory 可注入（测试用），签名同 backends.open_backend。
    文件不存在抛 FileNotFoundError；解析失败抛 BackendError/ValueError。
    """
    path = Path(path)
    if not path.is_file():
        raise FileNotFoundError(f"文件不存在：{path}")
    factory = backend_factory or open_backend
    be = factory(path, backend)
    return ProjectInfo(path=path,
                       version=project_version(be),
                       tags=extract_tags(be))


def default_export_name(project_path: str | Path, suffix: str = ".xlsx") -> str:
    """默认导出文件名：<工程名>_变量点表.xlsx"""
    stem = Path(project_path).stem or "mcgspro"
    return f"{stem}_变量点表{suffix}"


def export_tags(tags: list[Tag], output: str | Path) -> Path:
    """把变量写到 xlsx/csv（按后缀判断），返回输出路径。"""
    if not tags:
        raise ValueError("没有可导出的变量，请先打开工程文件")
    return write_tags(tags, output)


# ---------------------------------------------------------------- 界面层

def main() -> int:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    root = tk.Tk()
    root.title(f"McgsPro 变量导出工具 v{__version__}")
    root.geometry("1080x640")
    root.minsize(860, 480)

    state: dict = {"project": None}  # ProjectInfo | None

    # 顶部：文件选择
    top = ttk.Frame(root, padding=(10, 10, 10, 4))
    top.pack(fill="x")
    ttk.Label(top, text="工程文件：").pack(side="left")
    path_var = tk.StringVar()
    ttk.Entry(top, textvariable=path_var).pack(
        side="left", fill="x", expand=True, padx=(0, 6))

    stats_var = tk.StringVar(value="请选择 McgsPro 工程文件（.MCP），只读解析，不会修改原工程。")
    status_var = tk.StringVar(value="就绪")

    # 中部：变量表格预览
    table_frame = ttk.Frame(root, padding=(10, 4))
    table_frame.pack(fill="both", expand=True)
    tree = ttk.Treeview(table_frame, columns=COLUMNS, show="headings")
    for col, width in zip(COLUMNS, COLUMN_WIDTHS):
        tree.heading(col, text=col)
        tree.column(col, width=width, anchor="w")
    yscroll = ttk.Scrollbar(table_frame, orient="vertical", command=tree.yview)
    xscroll = ttk.Scrollbar(table_frame, orient="horizontal", command=tree.xview)
    tree.configure(yscrollcommand=yscroll.set, xscrollcommand=xscroll.set)
    tree.grid(row=0, column=0, sticky="nsew")
    yscroll.grid(row=0, column=1, sticky="ns")
    xscroll.grid(row=1, column=0, sticky="ew")
    table_frame.rowconfigure(0, weight=1)
    table_frame.columnconfigure(0, weight=1)

    ttk.Label(root, textvariable=stats_var, padding=(10, 2)).pack(
        fill="x", anchor="w")

    # 底部：导出按钮 + 状态栏
    bottom = ttk.Frame(root, padding=(10, 4, 10, 10))
    bottom.pack(fill="x")
    export_xlsx_btn = ttk.Button(bottom, text="导出 Excel (.xlsx)", state="disabled")
    export_csv_btn = ttk.Button(bottom, text="导出 CSV (.csv)", state="disabled")
    export_xlsx_btn.pack(side="left", padx=(0, 6))
    export_csv_btn.pack(side="left")
    ttk.Label(bottom, textvariable=status_var).pack(side="right")

    def refresh(project: ProjectInfo) -> None:
        tree.delete(*tree.get_children())
        for tag in project.tags:
            tree.insert("", "end", values=tag.as_row())
        stats_var.set(project.stats_text())
        enabled = "normal" if project.tags else "disabled"
        export_xlsx_btn.configure(state=enabled)
        export_csv_btn.configure(state=enabled)
        status_var.set(f"已打开 {project.path.name}，共 {project.total} 个变量")

    def open_file(path: str) -> None:
        if not path:
            return
        status_var.set("正在解析工程…")
        root.update_idletasks()
        try:
            project = load_project(path)
        except Exception as e:  # 界面层统一提示，细节进弹窗
            state["project"] = None
            export_xlsx_btn.configure(state="disabled")
            export_csv_btn.configure(state="disabled")
            status_var.set("打开失败")
            messagebox.showerror(
                "打开工程失败",
                f"{e}\n\n可先用命令行 inspect 查看工程表结构，"
                "并注明 McgsPro 版本提 Issue 反馈。")
            return
        state["project"] = project
        path_var.set(str(project.path))
        refresh(project)

    def choose_file() -> None:
        path = filedialog.askopenfilename(
            title="选择 McgsPro 工程文件",
            filetypes=[("McgsPro 工程", "*.MCP *.mcp"), ("所有文件", "*.*")])
        open_file(path)

    def do_export(suffix: str) -> None:
        project = state["project"]
        if project is None or not project.tags:
            messagebox.showwarning("尚未打开工程", "请先选择并打开 .MCP 工程文件。")
            return
        output = filedialog.asksaveasfilename(
            title="导出变量点表",
            defaultextension=suffix,
            initialfile=default_export_name(project.path, suffix),
            filetypes=[("Excel 工作簿", "*.xlsx"), ("CSV 文件", "*.csv")]
            if suffix == ".xlsx" else
            [("CSV 文件", "*.csv"), ("Excel 工作簿", "*.xlsx")])
        if not output:
            return
        try:
            out = export_tags(project.tags, output)
        except Exception as e:
            status_var.set("导出失败")
            messagebox.showerror("导出失败", str(e))
            return
        status_var.set(f"已导出 {project.total} 个变量 → {out}")
        messagebox.showinfo("导出完成", f"已导出 {project.total} 个变量到：\n{out}")

    ttk.Button(top, text="选择工程…", command=choose_file).pack(side="left")
    ttk.Button(top, text="打开", command=lambda: open_file(path_var.get().strip())
               ).pack(side="left", padx=(6, 0))
    export_xlsx_btn.configure(command=lambda: do_export(".xlsx"))
    export_csv_btn.configure(command=lambda: do_export(".csv"))
    root.bind("<Return>", lambda _e: open_file(path_var.get().strip()))

    root.mainloop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
