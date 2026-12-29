#!/usr/bin/python3

import subprocess
import sys
import tkinter as tk
from pathlib import Path
from tkinter import messagebox


BASE_DIR = Path(__file__).resolve().parent
BTN_BG = "#c8f7c5"
EXIT_BG = "#ffb3b3"


def _make_logo():
    logo_path = BASE_DIR / "LOGO.PNG"
    if not logo_path.exists():
        return None

    image = tk.PhotoImage(file=str(logo_path))
    max_width = 320
    if image.width() > max_width:
        scale = max(1, image.width() // max_width)
        image = image.subsample(scale, scale)
    return image


def _selected_loge(spinbox):
    return spinbox.get().strip()


def _run_test_shower(spinbox, elog_var, status_var):
    elog = _selected_loge(spinbox)
    if not elog:
        messagebox.showwarning("Missing logE", "Please select logE first.")
        return

    elog_var.set(f"Selected logE: {elog}")
    cmd = [sys.executable, "run_airsim.py", elog, "0", "0", "1"]
    try:
        subprocess.Popen(cmd, cwd=BASE_DIR)
        status_var.set(f"Started test shower for logE={elog}")
    except Exception as exc:
        status_var.set("Failed to start test shower")
        messagebox.showerror("Run failed", f"Could not start test shower.\n\n{exc}")


def main(argv):
    root = tk.Tk()
    root.title("AirShowers Test GUI")
    root.geometry("640x580")
    root.minsize(620, 540)

    status_var = tk.StringVar(value="Ready")
    elog_var = tk.StringVar(value="Selected logE: 13.5")

    top_frame = tk.Frame(root, padx=14, pady=10)
    top_frame.pack(fill="x")

    tk.Label(top_frame, text="AirShowers - Test Shower", font=("Arial", 16, "bold")).pack(anchor="w")
    tk.Label(top_frame, textvariable=status_var, fg="navy").pack(anchor="w", pady=(6, 0))

    controls = tk.Frame(root, padx=14, pady=12)
    controls.pack(fill="both", expand=True)

    tk.Label(controls, text="Select logE:").pack(anchor="w")
    spinbox = tk.Spinbox(controls, from_=11, to=15.5, increment=0.1, width=8, font=("Arial", 12))
    spinbox.delete(0, "end")
    spinbox.insert(0, "13.5")
    spinbox.pack(anchor="w", pady=(4, 8))

    tk.Label(controls, textvariable=elog_var).pack(anchor="w", pady=(0, 10))

    tk.Button(
        controls,
        text="Show selected logE",
        command=lambda: elog_var.set(f"Selected logE: {_selected_loge(spinbox)}"),
        width=32,
        pady=5,
        bg=BTN_BG,
    ).pack(anchor="w", pady=4)

    tk.Button(
        controls,
        text="Run test shower",
        command=lambda: _run_test_shower(spinbox, elog_var, status_var),
        width=32,
        pady=5,
        bg=BTN_BG,
    ).pack(anchor="w", pady=4)

    tk.Button(controls, text="Exit", command=root.destroy, width=32, pady=5, bg=EXIT_BG).pack(anchor="w", pady=(12, 0))

    footer = tk.Frame(root, padx=14, pady=10)
    footer.pack(side="bottom", fill="x")

    logo_image = _make_logo()
    if logo_image is not None:
        logo_label = tk.Label(footer, image=logo_image)
        logo_label.image = logo_image
        logo_label.pack()

    tk.Label(footer, text="(c) Jiri Kvita 2025--2026").pack(pady=(6, 0))

    root.mainloop()


if __name__ == "__main__":
    main(sys.argv)
