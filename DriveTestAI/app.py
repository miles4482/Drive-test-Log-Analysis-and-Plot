#!/usr/bin/env python3
"""Drive Test AI window. Pick the folder that holds your logs and press Run."""
from __future__ import annotations

import json
import os
import queue
import sys
import threading
import traceback
from pathlib import Path

# So the window finds the analysis modules when it is not frozen.
if getattr(sys, "frozen", False):
    ROOT = Path(getattr(sys, "_MEIPASS", Path(sys.executable).resolve().parent))
else:
    ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from DriveTestAI.engine import create_folders, run_campaign  # noqa: E402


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
    win.title("Drive Test AI")
    win.geometry("760x560")

    folder = tk.StringVar()
    api_key = tk.StringVar()
    base_url = tk.StringVar(value="https://api.openai.com/v1")
    model = tk.StringVar(value="gpt-4o-mini")
    messages: queue.Queue[str] = queue.Queue()

    frm = ttk.Frame(win, padding=10)
    frm.pack(fill="both", expand=True)

    ttk.Label(
        frm,
        text=(
            "Put your logs in one folder, then run. The tool reads every file it finds "
            "and writes Excel, PowerPoint, and a web page from that evidence."
        ),
        wraplength=720,
    ).pack(anchor="w")

    row = ttk.Frame(frm)
    row.pack(fill="x", pady=8)
    ttk.Entry(row, textvariable=folder).pack(side="left", fill="x", expand=True)
    def browse():
        picked = filedialog.askdirectory()
        if picked:
            folder.set(picked)
            cfg = _load_config(Path(picked) / "ai_config.json")
            api_key.set(cfg.get("api_key", ""))
            base_url.set(cfg.get("base_url", base_url.get()))
            model.set(cfg.get("model", model.get()))
    ttk.Button(row, text="Browse", command=browse).pack(side="left", padx=6)

    ttk.Label(frm, text="Folders created if they are missing: idle, active, L3/Data L3, L3/Voice L3, Drop and failed call, output").pack(anchor="w")

    ai = ttk.LabelFrame(frm, text="Cloud model (optional)", padding=6)
    ai.pack(fill="x", pady=8)
    ttk.Label(ai, text="API key").grid(row=0, column=0, sticky="w")
    ttk.Entry(ai, textvariable=api_key, show="*", width=42).grid(row=0, column=1, sticky="ew")
    ttk.Label(ai, text="Base URL").grid(row=1, column=0, sticky="w")
    ttk.Entry(ai, textvariable=base_url, width=42).grid(row=1, column=1, sticky="ew")
    ttk.Label(ai, text="Model").grid(row=2, column=0, sticky="w")
    ttk.Entry(ai, textvariable=model, width=42).grid(row=2, column=1, sticky="ew")
    ai.columnconfigure(1, weight=1)
    ttk.Label(
        ai,
        text="Leave the key empty to write the root cause from the Layer 3 evidence on this PC.",
    ).grid(row=3, column=0, columnspan=2, sticky="w", pady=4)

    log = tk.Text(frm, height=16, wrap="word")
    log.pack(fill="both", expand=True)

    def write(line: str) -> None:
        messages.put(line)

    def pump() -> None:
        while not messages.empty():
            log.insert("end", messages.get() + "\n")
            log.see("end")
        win.after(200, pump)

    def run() -> None:
        root = folder.get().strip()
        if not root:
            messagebox.showerror("Drive Test AI", "Choose the folder that holds your logs.")
            return
        path = Path(root)
        create_folders(path)
        cfg = {"api_key": api_key.get().strip(), "base_url": base_url.get().strip(), "model": model.get().strip()}
        _save_config(path / "ai_config.json", cfg)

        def work() -> None:
            try:
                run_campaign(
                    path,
                    log=write,
                    api_key=cfg["api_key"],
                    base_url=cfg["base_url"],
                    model=cfg["model"],
                )
            except Exception as exc:
                write(str(exc))
                write(traceback.format_exc())

        threading.Thread(target=work, daemon=True).start()

    buttons = ttk.Frame(frm)
    buttons.pack(fill="x", pady=8)
    def make_folders() -> None:
        if not folder.get().strip():
            messagebox.showerror("Drive Test AI", "Choose the folder that holds your logs.")
            return
        create_folders(Path(folder.get().strip()))
        write("Folders are ready.")

    ttk.Button(buttons, text="Create folders", command=make_folders).pack(side="left")
    ttk.Button(buttons, text="Run", command=run).pack(side="left", padx=8)

    pump()
    win.mainloop()


if __name__ == "__main__":
    if len(sys.argv) >= 3 and sys.argv[1] == "--cli":
        main_cli(sys.argv[2])
    else:
        main_window()
