#!/usr/bin/env python3
"""Drive Test AI window. Select the DriveTestReport folder and generate the report."""
from __future__ import annotations

import json
import os
import queue
import sys
import threading
import traceback
import webbrowser
from pathlib import Path

# So the window finds the analysis modules when it is not frozen.
if getattr(sys, "frozen", False):
    ROOT = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
else:
    ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from DriveTestAI.engine import TASKS, create_folders, discover, run_campaign  # noqa: E402

APP_VERSION = "2.54"
NAVY = "#1b4f72"
PALE = "#f4f7f8"


def _load_config(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return {}


def _save_config(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, indent=2), encoding="utf-8")


def main_cli(root: str) -> None:
    run_campaign(Path(root))


def _prepare_windows() -> None:
    """Point Windows at the Tcl/Tk files shipped with the installer."""
    if sys.platform != "win32":
        return
    inst = Path(__file__).resolve().parents[2]
    pkgs = inst / "pkgs"
    for folder in (pkgs, inst, inst / "Python"):
        if not folder.is_dir():
            continue
        if hasattr(os, "add_dll_directory"):
            try:
                os.add_dll_directory(str(folder))
            except OSError:
                pass
        os.environ["PATH"] = str(folder) + os.pathsep + os.environ.get("PATH", "")
    tcl = inst / "lib" / "tcl8.6"
    tk = inst / "lib" / "tk8.6"
    if tcl.is_dir():
        os.environ["TCL_LIBRARY"] = str(tcl)
    if tk.is_dir():
        os.environ["TK_LIBRARY"] = str(tk)


def _write_crash(exc: BaseException) -> None:
    text = "".join(traceback.format_exception(exc))
    targets = [Path.home() / "DriveTestAI-error.log"]
    try:
        targets.append(Path(__file__).resolve().parents[2] / "DriveTestAI-error.log")
    except IndexError:
        pass
    for path in targets:
        try:
            path.write_text(text, encoding="utf-8")
        except OSError:
            continue


def main_window() -> None:
    try:
        _prepare_windows()
        _open_window()
    except Exception as exc:
        _write_crash(exc)
        raise


def _open_window() -> None:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk

    win = tk.Tk()
    win.title(f"Drive Test AI  v{APP_VERSION}")
    win.geometry("1000x940")
    win.minsize(900, 860)
    win.configure(bg=PALE)

    folder = tk.StringVar()
    output = tk.StringVar()
    api_key = tk.StringVar()
    base_url = tk.StringVar(value="https://api.openai.com/v1")
    model = tk.StringVar(value="gpt-4o-mini")
    status = tk.StringVar(value="Select the DriveTestReport folder.")
    messages: queue.Queue[str] = queue.Queue()
    last_report = {"path": None}
    task_vars = {task["key"]: tk.BooleanVar(value=True) for task in TASKS}

    style = ttk.Style(win)
    style.theme_use("clam")
    style.configure("TFrame", background=PALE)
    style.configure("TLabel", background=PALE, font=("Segoe UI", 10))
    style.configure("TLabelframe", background=PALE)
    style.configure("TLabelframe.Label", background=PALE, foreground=NAVY, font=("Segoe UI", 10, "bold"))
    style.configure("TCheckbutton", background=PALE, font=("Segoe UI", 10))
    style.configure("Run.TButton", font=("Segoe UI", 11, "bold"), padding=8)

    header = tk.Frame(win, bg=NAVY)
    header.pack(fill="x")
    tk.Label(
        header, text=f"Drive Test AI  v{APP_VERSION}", bg=NAVY, fg="white",
        font=("Segoe UI", 18, "bold"), anchor="w",
    ).pack(fill="x", padx=16, pady=(12, 0))
    tk.Label(
        header,
        text="Select one DriveTestReport folder. The tool reads the task folders inside it and writes the reports. Nothing is uploaded.",
        bg=NAVY, fg="#d6e4ee", font=("Segoe UI", 10), anchor="w",
    ).pack(fill="x", padx=16, pady=(2, 12))

    bar = tk.Frame(win, bg="#e7eef2")
    bar.pack(fill="x", side="bottom")

    body = ttk.Frame(win, padding=12)
    body.pack(fill="both", expand=True)

    def section(title: str) -> ttk.LabelFrame:
        box = ttk.LabelFrame(body, text=title, padding=8)
        box.pack(fill="x", pady=4)
        return box

    one = section("1. DriveTestReport folder")
    ttk.Label(one, text="Choose the folder named DriveTestReport. Task folders inside it are found automatically.").pack(anchor="w")
    row = ttk.Frame(one)
    row.pack(fill="x", pady=4)
    ttk.Entry(row, textvariable=folder).pack(side="left", fill="x", expand=True)
    ttk.Button(row, text="Browse this PC…", command=lambda: browse()).pack(side="left", padx=(8, 0))

    two = section("2. Task folders found inside DriveTestReport")
    ttk.Label(
        two,
        text="Tick the tasks to include. Layer 3 messages stay in Layer 3_Data and Layer 3_voice. A new folder you add later is listed under Later task.",
    ).pack(anchor="w")
    task_box = ttk.Frame(two)
    task_box.pack(fill="x", pady=4)
    task_labels = {}
    for index, task in enumerate(TASKS):
        line = ttk.Frame(task_box)
        line.pack(fill="x", pady=1)
        ttk.Checkbutton(line, text=task["label"], variable=task_vars[task["key"]]).pack(side="left")
        detail = ttk.Label(line, text="not found", foreground="#5d6d7e")
        detail.pack(side="left", padx=10)
        task_labels[task["key"]] = detail
    extra_label = ttk.Label(two, text="Later task: none", foreground="#5d6d7e")
    extra_label.pack(anchor="w", pady=(4, 0))

    three = section("3. Output folder")
    ttk.Label(three, text="Reports are written here. The default is the output folder inside DriveTestReport.").pack(anchor="w")
    out_row = ttk.Frame(three)
    out_row.pack(fill="x", pady=4)
    ttk.Entry(out_row, textvariable=output).pack(side="left", fill="x", expand=True)

    def browse_output() -> None:
        picked = filedialog.askdirectory()
        if picked:
            output.set(picked)

    ttk.Button(out_row, text="Browse this PC…", command=browse_output).pack(side="left", padx=(8, 0))

    four = section("4. Cloud model (optional)")
    ttk.Label(four, text="Leave the key empty to write the root cause from the Layer 3 evidence on this PC.").pack(anchor="w")
    ai = ttk.Frame(four)
    ai.pack(fill="x", pady=4)
    ttk.Label(ai, text="API key").grid(row=0, column=0, sticky="w")
    ttk.Entry(ai, textvariable=api_key, show="*").grid(row=0, column=1, sticky="ew", padx=6)
    ttk.Label(ai, text="Model").grid(row=0, column=2, sticky="w")
    ttk.Entry(ai, textvariable=model, width=18).grid(row=0, column=3, sticky="w")
    ai.columnconfigure(1, weight=1)

    ttk.Label(body, text="Run log").pack(anchor="w", pady=(8, 2))
    log = tk.Text(body, height=7, wrap="word", font=("Consolas", 9), bg="white", relief="solid", borderwidth=1)
    log.pack(fill="both", expand=True)

    def write(line: str) -> None:
        messages.put(line)

    def pump() -> None:
        while not messages.empty():
            log.insert("end", messages.get() + "\n")
            log.see("end")
        win.after(200, pump)

    def refresh() -> None:
        root = folder.get().strip()
        if not root:
            status.set("Select the DriveTestReport folder.")
            return
        path = Path(root)
        if not path.exists():
            status.set("That folder is not on this PC yet.")
            return
        create_folders(path)
        if not output.get().strip():
            output.set(str(path / "output"))
        found = discover(path)
        ready = 0
        for task in TASKS:
            item = found[task["key"]]
            count = len(item["files"])
            if item["folder"] is None:
                text = "folder missing"
            elif count == 0:
                text = f"{item['folder'].relative_to(path)}  ·  empty"
            else:
                text = f"{item['folder'].relative_to(path)}  ·  {count} file" + ("s" if count != 1 else "")
                ready += 1
            task_labels[task["key"]].configure(text=text)
        extras = found.get("extra") or []
        if extras:
            extra_label.configure(
                text="Later task: " + ", ".join(f"{item['folder'].name} ({len(item['files'])} files)" for item in extras)
            )
        else:
            extra_label.configure(text="Later task: none")
        status.set(f"DriveTestReport ready. {ready} task folder" + ("s" if ready != 1 else "") + " with files.")

    def browse() -> None:
        picked = filedialog.askdirectory()
        if not picked:
            return
        folder.set(picked)
        output.set(str(Path(picked) / "output"))
        cfg = _load_config(Path(picked) / "ai_config.json")
        api_key.set(cfg.get("api_key", ""))
        base_url.set(cfg.get("base_url", base_url.get()))
        model.set(cfg.get("model", model.get()))
        refresh()

    def open_path(path: Path) -> None:
        if not path.exists():
            messagebox.showinfo("Drive Test AI", "That file is not there yet. Generate the report first.")
            return
        if sys.platform == "win32":
            os.startfile(path)  # type: ignore[attr-defined]
        else:
            webbrowser.open(path.as_uri())

    def generate() -> None:
        root = folder.get().strip()
        if not root:
            messagebox.showerror("Drive Test AI", "Select the DriveTestReport folder.")
            return
        path = Path(root)
        create_folders(path)
        refresh()
        cfg = {"api_key": api_key.get().strip(), "base_url": base_url.get().strip(), "model": model.get().strip()}
        _save_config(path / "ai_config.json", cfg)
        status.set("Generating the report…")

        def work() -> None:
            try:
                chosen = {key for key, var in task_vars.items() if var.get()}
                dest = Path(output.get().strip() or (path / "output"))
                result = run_campaign(
                    path,
                    log=write,
                    api_key=cfg["api_key"],
                    base_url=cfg["base_url"],
                    model=cfg["model"],
                    include=chosen,
                    out_dir=dest,
                )
                last_report["path"] = result["excel"]
                status.set("Report written. Open the last report or the output folder.")
            except Exception as exc:
                write(str(exc))
                status.set("The report stopped. The log shows the reason.")

        threading.Thread(target=work, daemon=True).start()

    def open_last() -> None:
        path = last_report["path"]
        if path is None:
            guess = Path(output.get().strip() or ".") / "DriveTest_Report.xlsx"
            path = guess if guess.exists() else None
        if path is None:
            messagebox.showinfo("Drive Test AI", "No report has been written yet.")
            return
        open_path(Path(path))

    def open_output() -> None:
        target = Path(output.get().strip() or "")
        if not target:
            messagebox.showinfo("Drive Test AI", "Select the DriveTestReport folder first.")
            return
        target.mkdir(parents=True, exist_ok=True)
        open_path(target)

    ttk.Button(bar, text="Generate Report", style="Run.TButton", command=generate).pack(side="left", padx=10, pady=8)
    ttk.Button(bar, text="Open last report", command=open_last).pack(side="left", padx=4)
    ttk.Button(bar, text="Open output folder", command=open_output).pack(side="left", padx=4)
    ttk.Button(bar, text="Refresh file lists", command=refresh).pack(side="left", padx=4)
    tk.Label(bar, textvariable=status, bg="#e7eef2", fg=NAVY, font=("Segoe UI", 9), anchor="e").pack(
        side="right", padx=12
    )

    pump()
    win.mainloop()


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--cli":
        main_cli(sys.argv[2])
    else:
        main_window()
