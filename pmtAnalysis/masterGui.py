#!/usr/bin/env python3
"""Button-based launcher for PMT analysis GUIs/scripts."""

from __future__ import annotations

import os
import queue
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox
from tkinter.scrolledtext import ScrolledText

from runTTs import (
    BUTTON_IDLE_BG,
    BUTTON_RUNNING_BG,
    EXIT_BUTTON_BG,
    add_bottom_image,
    drain_output,
    launch_with_output,
)

LAUNCH_TARGETS: list[tuple[str, str]] = [
    ("Run TTs", "runTTs.py"),
    ("Run Corrs", "runCorrs.py"),
    ("Run Corrs noLED", "runCorrs_noLEDdata.py"),
    ("Dark rates analyze", "darkRatesAnalyze.py"),
]


def launch_target(
    script_name: str,
    script_path: str,
    base_dir: str,
    status_var: tk.StringVar,
    output_queue: queue.Queue[str],
    button: tk.Button,
    running_processes: dict[str, subprocess.Popen],
) -> None:
    if not os.path.isfile(script_path):
        messagebox.showerror("Missing script", f"Cannot find {script_path}")
        return

    existing = running_processes.get(script_name)
    if existing is not None and existing.poll() is None:
        status_var.set(f"Already running: {script_name}")
        return

    try:
        process = launch_with_output(
            [sys.executable, script_path], base_dir, output_queue, script_name
        )
    except OSError as exc:
        messagebox.showerror("Launch failed", f"Could not launch {script_name}:\n{exc}")
        return

    running_processes[script_name] = process
    button.configure(bg=BUTTON_RUNNING_BG)
    status_var.set(f"Running: {script_name}")


def main() -> None:
    base_dir = os.path.dirname(os.path.abspath(__file__))

    root = tk.Tk()
    root.title("masterGui")
    root.geometry("900x700")

    tk.Label(
        root,
        text="PMT analysis launcher",
        font=("TkDefaultFont", 14, "bold"),
    ).pack(fill="x", padx=12, pady=(12, 8))

    status_var = tk.StringVar(value="Ready.")
    tk.Label(root, textvariable=status_var, anchor="w", fg="navy").pack(
        fill="x", padx=12, pady=(0, 8)
    )

    buttons_frame = tk.Frame(root)
    buttons_frame.pack(fill="x", padx=12, pady=(0, 8))

    output_text = ScrolledText(root, height=12, wrap=tk.WORD, state=tk.DISABLED)
    output_text.pack(fill="both", expand=True, padx=12, pady=(0, 8))

    output_queue: queue.Queue[str] = queue.Queue()
    running_processes: dict[str, subprocess.Popen] = {}
    buttons_by_script: dict[str, tk.Button] = {}

    for label, script_name in LAUNCH_TARGETS:
        script_path = os.path.join(base_dir, script_name)
        button = tk.Button(
            buttons_frame,
            text=label,
            anchor="w",
            bg=BUTTON_IDLE_BG,
            command=lambda sn=script_name, sp=script_path: launch_target(
                sn,
                sp,
                base_dir,
                status_var,
                output_queue,
                buttons_by_script[sn],
                running_processes,
            ),
        )
        button.pack(fill="x", padx=4, pady=4)
        buttons_by_script[script_name] = button

    bottom_frame = tk.Frame(root)
    bottom_frame.pack(fill="x", padx=10, pady=5)
    add_bottom_image(
        root,
        bottom_frame,
        os.path.join(base_dir, "share", "Screenshot_from_2026-11-15_18-20-35.png"),
    )

    tk.Button(root, text="Exit", bg=EXIT_BUTTON_BG, command=root.destroy).pack(
        fill="x", padx=12, pady=(0, 12)
    )

    def refresh_output() -> None:
        drain_output(output_queue, output_text)
        root.after(100, refresh_output)

    def refresh_running_state() -> None:
        finished = [
            script_name
            for script_name, process in running_processes.items()
            if process.poll() is not None
        ]
        for script_name in finished:
            returncode = running_processes.pop(script_name).returncode
            buttons_by_script[script_name].configure(bg=BUTTON_IDLE_BG)
            if returncode == 0:
                status_var.set(f"Finished: {script_name}")
            else:
                status_var.set(f"Failed ({returncode}): {script_name}; see output")
        root.after(1000, refresh_running_state)

    root.after(100, refresh_output)
    root.after(1000, refresh_running_state)
    root.mainloop()


if __name__ == "__main__":
    main()
