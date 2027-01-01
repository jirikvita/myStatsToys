#!/usr/bin/env python3
"""Button-based launcher for PMT analysis GUIs/scripts."""

from __future__ import annotations

import os
import queue
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter.scrolledtext import ScrolledText

from runTTs import (
    BUTTON_IDLE_BG,
    BUTTON_RUNNING_BG,
    EXIT_BUTTON_BG,
    add_bottom_image,
    drain_output,
    launch_with_output,
    load_logo,
)

LAUNCH_TARGETS: list[tuple[str, str]] = [
    ("Run TTs", "runTTs.py"),
    ("Run Corrs", "runCorrs.py"),
    ("Run Corrs noLED", "runCorrs_noLEDdata.py"),
    ("Run Corrs noLED (later peaks)", "runCorrs_noLEDdata_laterPeaksOnly.py"),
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
    pairwise_correlations: bool = False,
) -> None:
    if not os.path.isfile(script_path):
        messagebox.showerror("Missing script", f"Cannot find {script_path}")
        return

    existing = running_processes.get(script_name)
    if existing is not None and existing.poll() is None:
        status_var.set(f"Already running: {script_name}")
        return

    command = [sys.executable, script_path]
    if script_name == "darkRatesAnalyze.py":
        input_file = filedialog.askopenfilename(
            parent=button.winfo_toplevel(),
            title="Select dark rates JSON file",
            initialdir=base_dir,
            filetypes=[("JSON files", "*.json"), ("All files", "*")],
        )
        if not input_file:
            return
        command.append(input_file)
        command.append(
            "--pairwise-correlations" if pairwise_correlations else "--no-pairwise-correlations"
        )

    try:
        process = launch_with_output(
            command, base_dir, output_queue, script_name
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

    title_frame = tk.Frame(root)
    title_frame.pack(fill="x", padx=12, pady=(12, 8))
    tk.Button(title_frame, text="Exit", bg=EXIT_BUTTON_BG, command=root.destroy).pack(side="right")
    tk.Label(
        title_frame,
        text="PMT analysis launcher",
        font=("TkDefaultFont", 14, "bold"),
    ).pack(side="left")

    top_frame = tk.Frame(root)
    top_frame.pack(fill="x", padx=10, pady=(0, 8))
    left_logo = load_logo(root, os.path.join(base_dir, "share", "logo_combined_small_new_0.png"))
    right_logo = load_logo(root, os.path.join(base_dir, "share", "hk_logo.jpg"))
    tk.Label(top_frame, image=left_logo).pack(side="left", anchor="n")
    tk.Label(top_frame, image=right_logo).pack(side="right", anchor="n")
    center_frame = tk.Frame(top_frame)
    center_frame.pack(side="left", fill="both", expand=True)
    tk.Label(center_frame, text="Joint Laboratory of Optics, Palacký University, Olomouc").pack(expand=True)

    status_var = tk.StringVar(value="Ready.")
    tk.Label(root, textvariable=status_var, anchor="w", fg="navy").pack(
        fill="x", padx=12, pady=(0, 8)
    )

    buttons_frame = tk.Frame(root)
    buttons_frame.pack(fill="x", padx=12, pady=(0, 8))

    output_queue: queue.Queue[str] = queue.Queue()
    running_processes: dict[str, subprocess.Popen] = {}
    buttons_by_script: dict[str, tk.Button] = {}
    pairwise_correlations_var = tk.BooleanVar(value=False)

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
                pairwise_correlations_var.get(),
            ),
        )
        button.pack(fill="x", padx=4, pady=4)
        buttons_by_script[script_name] = button
        if script_name == "darkRatesAnalyze.py":
            tk.Checkbutton(
                buttons_frame,
                text="Dark rates: plot 2D pairwise correlations",
                variable=pairwise_correlations_var,
            ).pack(anchor="w", padx=4)

    tk.Label(root, text="2025--2027 (c) Jiří Kvita, Adam Jüttner, Vladimír Urbášek").pack(
        side="bottom", fill="x", padx=10, pady=(0, 5)
    )
    bottom_frame = tk.Frame(root)
    bottom_frame.pack(side="bottom", padx=10, pady=5)
    add_bottom_image(
        root,
        bottom_frame,
        os.path.join(base_dir, "share", "Screenshot_from_2026-11-15_18-20-35.png"),
        centered=True,
    )

    output_text = ScrolledText(root, height=12, wrap=tk.WORD, state=tk.DISABLED)
    output_text.pack(fill="both", expand=True, padx=12, pady=(0, 8))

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
