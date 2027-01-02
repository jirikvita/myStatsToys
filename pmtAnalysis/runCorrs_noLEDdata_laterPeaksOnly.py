#!/usr/bin/env python3
"""Tkinter launcher for directional (later or earlier) noLED cross-channel correlations."""

from __future__ import annotations

import math
import os
import queue
import re
import subprocess
import sys
import tkinter as tk
from tkinter import filedialog
from tkinter import messagebox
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
from timeCorrsSearch_noLEDdata import (
    COINCIDENCE_WINDOW_NS_DEFAULT,
    CROSSHIT_THRESHOLD_REF_DEFAULT,
    CROSSHIT_THRESHOLD_TEST_DEFAULT,
    LATER_MIN_DELAY_NS_DEFAULT,
    PEDESTAL_JSON_SUBDIR,
)

DIRECTORY_DATE_RE = re.compile(r"(?<!\d)(\d{8})(?!\d)(?:_(\d{6})(?!\d))?")


def discover_noled_root_files(base_dir: str) -> list[tuple[str, str]]:
    """Return ROOT files in TESTER* or test_run* directories containing noLED."""
    tester_dirs = []
    for path in os.listdir(base_dir):
        if (
            path.startswith(("TESTER", "test_run"))
            and "noled" in path.lower()
            and os.path.isdir(os.path.join(base_dir, path))
        ):
            tester_dirs.append(path)

    root_files: list[str] = []
    for tester_dir in tester_dirs:
        full_dir = os.path.join(base_dir, tester_dir)
        for entry in os.listdir(full_dir):
            full_path = os.path.join(full_dir, entry)
            if os.path.isfile(full_path) and entry.lower().endswith(".root"):
                root_files.append(full_path)

    def sort_key(path: str) -> tuple[str, str, float]:
        tester_dir = os.path.basename(os.path.dirname(path))
        match = DIRECTORY_DATE_RE.search(tester_dir)
        if match:
            date_str = match.group(1)
            time_str = match.group(2) or "000000"
        else:
            date_str = "00000000"
            time_str = "000000"
        mtime = os.path.getmtime(path)
        return (date_str, time_str, mtime)

    sorted_files = sorted(root_files, key=sort_key, reverse=True)
    labeled_files: list[tuple[str, str]] = []
    for path in sorted_files:
        tester_dir = os.path.basename(os.path.dirname(path))
        filename = os.path.basename(path)
        match = DIRECTORY_DATE_RE.search(tester_dir)
        date_label = match.group(1) if match else "undated"
        labeled_files.append((f"{date_label} | {tester_dir}/{filename}", path))
    return labeled_files


def run_analysis(
    root_file: str,
    base_dir: str,
    status_var: tk.StringVar,
    ref_var: tk.StringVar,
    test_var: tk.StringVar,
    min_delay_var: tk.StringVar,
    max_delay_var: tk.StringVar,
    pedestal_source_var: tk.StringVar,
    button: tk.Button,
    running_processes: dict[str, subprocess.Popen],
    output_queue: queue.Queue[str],
    look_earlier: bool = False,
) -> None:
    script_path = os.path.join(base_dir, "timeCorrsSearch_noLEDdata.py")
    if not os.path.isfile(script_path):
        messagebox.showerror("Missing script", f"Cannot find {script_path}")
        return

    if root_file in running_processes and running_processes[root_file].poll() is None:
        status_var.set(f"Already running: {os.path.basename(root_file)}")
        return

    try:
        ref = float(ref_var.get().strip())
        test = float(test_var.get().strip())
        min_delay = float(min_delay_var.get().strip())
        max_delay = float(max_delay_var.get().strip())
    except ValueError:
        messagebox.showerror("Invalid settings", "Thresholds and time delays must be numeric.")
        return
    if not all(math.isfinite(value) for value in (ref, test, min_delay, max_delay)) or not 0 < min_delay <= max_delay:
        messagebox.showerror(
            "Invalid settings", "Thresholds and delays must be finite, with 0 < t1 <= t2."
        )
        return
    pedestal_source_dir = pedestal_source_var.get().strip()
    if not pedestal_source_dir:
        messagebox.showerror("Missing pedestal source", "Select a pedestal source directory first.")
        return
    if not os.path.isdir(pedestal_source_dir):
        messagebox.showerror(
            "Invalid pedestal source",
            f"Selected pedestal source is not a directory:\n{pedestal_source_dir}",
        )
        return
    if any(entry.startswith("channel_") and entry.endswith(".json") for entry in os.listdir(pedestal_source_dir)):
        pedestal_dir = pedestal_source_dir
    else:
        pedestal_dir = os.path.join(pedestal_source_dir, PEDESTAL_JSON_SUBDIR)
    if not os.path.isdir(pedestal_dir):
        messagebox.showerror(
            "Missing pedestal files",
            (
                "Could not find pedestal JSON files.\n\n"
                f"Expected either channel_??.json in:\n{pedestal_source_dir}\n\n"
                f"or in subdirectory:\n{pedestal_dir}"
            ),
        )
        return

    command = [
        sys.executable, script_path, root_file,
        "--crosshit-threshold-ref", str(ref),
        "--crosshit-threshold-test", str(test),
        "--crosshit-window-ns", str(max_delay),
        "--later-min-delay-ns", str(min_delay),
        "--pedestal-dir", pedestal_dir,
        "--later-peaks-only",
    ]
    if look_earlier:
        command.append("--look-earlier")
    try:
        process = launch_with_output(command, base_dir, output_queue, os.path.basename(root_file))
    except OSError as exc:
        messagebox.showerror("Launch failed", f"Could not launch analysis:\n{exc}")
        return

    running_processes[root_file] = process
    button.configure(bg=BUTTON_RUNNING_BG)
    status_var.set(
        f"Running: {os.path.basename(root_file)} "
        f"(ref ADC >= {ref:g}, test ADC >= {test:g}, "
        f"{'earlier' if look_earlier else 'later'} delay [{min_delay:g}, {max_delay:g}] ns)"
    )


def main() -> None:
    base_dir = os.path.dirname(os.path.abspath(__file__))
    files = discover_noled_root_files(base_dir)

    root = tk.Tk()
    root.title("runCorrs noLED: later or earlier peaks")
    root.geometry("1000x1600")

    top_frame = tk.Frame(root)
    top_frame.pack(fill="x", padx=10, pady=(8, 2))
    left_logo = load_logo(root, os.path.join(base_dir, "share", "logo_combined_small_new_0.png"))
    right_logo = load_logo(root, os.path.join(base_dir, "share", "hk_logo.jpg"))
    tk.Label(top_frame, image=left_logo).pack(side="left", anchor="n")
    tk.Label(top_frame, image=right_logo).pack(side="right", anchor="n")
    center_frame = tk.Frame(top_frame)
    center_frame.pack(side="left", fill="both", expand=True)
    tk.Label(center_frame, text="Joint Laboratory of Optics, Palacký University, Olomouc").pack(expand=True)

    tk.Label(
        root,
        text="Select ROOT file (dated directories newest first):",
        anchor="w",
        font=("TkDefaultFont", 11, "bold"),
    ).pack(fill="x", padx=10, pady=(2, 6))
    look_earlier_var = tk.BooleanVar(value=False)
    direction_var = tk.StringVar()

    def update_direction_text() -> None:
        interval = (
            "earlier than the reference: [tref - t2, tref - t1]"
            if look_earlier_var.get()
            else "later than the reference: [tref + t1, tref + t2]"
        )
        direction_var.set(f"Cross-channel coincidences: test peaks {interval}")

    update_direction_text()
    tk.Label(root, textvariable=direction_var, anchor="w").pack(fill="x", padx=10, pady=(0, 6))

    controls = tk.Frame(root)
    controls.pack(fill="x", padx=10, pady=(0, 6))
    ref_var = tk.StringVar(value=str(CROSSHIT_THRESHOLD_REF_DEFAULT))
    test_var = tk.StringVar(value=str(CROSSHIT_THRESHOLD_TEST_DEFAULT))
    min_delay_var = tk.StringVar(value=str(LATER_MIN_DELAY_NS_DEFAULT))
    max_delay_var = tk.StringVar(value=str(COINCIDENCE_WINDOW_NS_DEFAULT))
    pedestal_source_var = tk.StringVar(value=base_dir)
    for label, variable in (
        ("Ref ADC threshold:", ref_var),
        ("Test ADC threshold:", test_var),
        ("t1 (ns):", min_delay_var),
        ("t2 (ns):", max_delay_var),
    ):
        tk.Label(controls, text=label).pack(side="left", padx=(0, 4))
        tk.Entry(controls, textvariable=variable, width=8).pack(side="left", padx=(0, 12))
    tk.Button(controls, text="Exit", bg=EXIT_BUTTON_BG, command=root.destroy).pack(side="right")

    tk.Checkbutton(
        root,
        text="Look earlier, not later",
        variable=look_earlier_var,
        command=update_direction_text,
        anchor="w",
    ).pack(fill="x", padx=10, pady=(0, 6))

    pedestal_frame = tk.Frame(root)
    pedestal_frame.pack(fill="x", padx=10, pady=(0, 8))
    tk.Label(pedestal_frame, text="Pedestal source directory:", anchor="w").pack(side="left", padx=(0, 6))
    pedestal_label = tk.Label(
        pedestal_frame, textvariable=pedestal_source_var, anchor="w", fg="darkgreen"
    )
    pedestal_label.pack(side="left", fill="x", expand=True)

    def browse_pedestal_source() -> None:
        selected = filedialog.askdirectory(
            title="Select pedestal source directory",
            initialdir=pedestal_source_var.get() or base_dir,
            mustexist=True,
        )
        if selected:
            pedestal_source_var.set(selected)
            pedestal_label.update_idletasks()

    tk.Button(
        pedestal_frame,
        text="Browse pedestal source...",
        command=browse_pedestal_source,
    ).pack(side="right")

    status_var = tk.StringVar(value="Ready.")
    tk.Label(root, textvariable=status_var, anchor="w", fg="navy").pack(
        fill="x", padx=10, pady=(0, 8)
    )

    tk.Label(root, text="2026 (c) Jiří Kvita, Adam Jüttner, Vladimír Urbášek").pack(
        side="bottom", fill="x", padx=10, pady=(0, 5)
    )
    bottom_frame = tk.Frame(root)
    bottom_frame.pack(side="bottom", fill="x", padx=10, pady=5)
    add_bottom_image(
        root, bottom_frame, os.path.join(base_dir, "share", "Screenshot_from_2026-11-15_18-20-35.png")
    )
    output_text = ScrolledText(bottom_frame, height=10, wrap=tk.WORD, state=tk.DISABLED)
    output_text.pack(side="left", fill="both", expand=True)
    output_queue: queue.Queue[str] = queue.Queue()

    def refresh_output() -> None:
        drain_output(output_queue, output_text)
        root.after(100, refresh_output)

    root.after(100, refresh_output)

    canvas = tk.Canvas(root, borderwidth=0)
    scrollbar = tk.Scrollbar(root, orient="vertical", command=canvas.yview)
    frame = tk.Frame(canvas)
    frame.bind("<Configure>", lambda event: canvas.configure(scrollregion=canvas.bbox("all")))
    frame_window = canvas.create_window((0, 0), window=frame, anchor="nw")
    canvas.bind("<Configure>", lambda event: canvas.itemconfigure(frame_window, width=event.width))
    canvas.configure(yscrollcommand=scrollbar.set)
    canvas.pack(side="left", fill="both", expand=True, padx=(10, 0), pady=(0, 10))
    scrollbar.pack(side="right", fill="y", padx=(0, 10), pady=(0, 10))

    running_processes: dict[str, subprocess.Popen] = {}
    buttons_by_path: dict[str, tk.Button] = {}
    if not files:
        tk.Label(
            frame, text="No ROOT files found in TESTER* or test_run* noLED directories.",
            fg="darkred", anchor="w",
        ).pack(fill="x", padx=10, pady=10)
    for label, path in files:
        button = tk.Button(
            frame, text=label, anchor="w", bg=BUTTON_IDLE_BG,
            command=lambda p=path: run_analysis(
                p, base_dir, status_var, ref_var, test_var, min_delay_var, max_delay_var, pedestal_source_var,
                buttons_by_path[p], running_processes, output_queue, look_earlier_var.get(),
            ),
        )
        button.pack(fill="x", padx=8, pady=3)
        buttons_by_path[path] = button

    def refresh_running_state() -> None:
        finished = [path for path, process in running_processes.items() if process.poll() is not None]
        for path in finished:
            returncode = running_processes.pop(path).returncode
            buttons_by_path[path].configure(bg=BUTTON_IDLE_BG)
            if returncode == 0:
                status_var.set(f"Finished: {os.path.basename(path)}")
            else:
                status_var.set(f"Failed ({returncode}): {os.path.basename(path)}; see output")
        root.after(1000, refresh_running_state)

    root.after(1000, refresh_running_state)
    root.mainloop()


if __name__ == "__main__":
    main()
