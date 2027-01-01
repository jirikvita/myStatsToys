#!/usr/bin/python3

import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import messagebox
from tkinter import scrolledtext


BASE_DIR = Path(__file__).resolve().parent
PYTHON_DIR = BASE_DIR / "python"
BTN_BG = "#c8f7c5"
EXIT_BG = "#ffb3b3"


def _make_logo():
    logo_path = BASE_DIR / "pngs" / "LOGO.PNG"
    if not logo_path.exists():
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


def _append_log(log_box, message):
    log_box.configure(state="normal")
    log_box.insert("end", message)
    log_box.see("end")
    log_box.configure(state="disabled")


def _run_test_shower(spinbox, primary_var, batch_no_plot_var, elog_var, status_var, log_box):
    elog = _selected_loge(spinbox)
    if not elog:
        messagebox.showwarning("Missing logE", "Please select logE first.")
        return

    primary = primary_var.get()
    batch_no_plot = bool(batch_no_plot_var.get())
    batch = "1" if batch_no_plot else "0"
    draw = "0" if batch_no_plot else "1"
    elog_var.set(f"Selected logE: {elog}, primary: {primary}, batch-no-plot: {batch_no_plot}")
    cmd = [
        sys.executable,
        str(PYTHON_DIR / "run_airsim.py"),
        elog,
        "0",
        batch,
        draw,
        f"--primary={primary}",
    ]
    _append_log(log_box, f"\n$ {' '.join(cmd)}\n")
    try:
        process = subprocess.Popen(
            cmd,
            cwd=BASE_DIR,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
        )

        def _stream_output():
            assert process.stdout is not None
            for line in process.stdout:
                log_box.after(0, _append_log, log_box, line)
            code = process.wait()
            log_box.after(0, _append_log, log_box, f"[exit {code}] run_airsim.py\n")

        threading.Thread(target=_stream_output, daemon=True).start()
        status_var.set(f"Started test shower for logE={elog}, primary={primary}, batch-no-plot={batch_no_plot}")
    except Exception as exc:
        status_var.set("Failed to start test shower")
        messagebox.showerror("Run failed", f"Could not start test shower.\n\n{exc}")


def main(argv):
    root = tk.Tk()
    root.title("AirShowers Test GUI")
    root.geometry("640x580")
    root.minsize(620, 540)

    status_var = tk.StringVar(value="Ready")
    elog_var = tk.StringVar(value="Selected logE: 13.5, primary: p, batch-no-plot: False")
    primary_var = tk.StringVar(value="p")
    batch_no_plot_var = tk.BooleanVar(value=False)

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

    tk.Label(controls, text="Primary:").pack(anchor="w")
    tk.OptionMenu(controls, primary_var, "p", "Fe", "e").pack(anchor="w", pady=(2, 8))

    tk.Checkbutton(
        controls,
        text="Batch mode (no plotting)",
        variable=batch_no_plot_var,
        onvalue=True,
        offvalue=False,
    ).pack(anchor="w", pady=(0, 8))

    tk.Label(controls, textvariable=elog_var).pack(anchor="w", pady=(0, 10))

    button_grid = tk.Frame(controls)
    button_grid.pack(anchor="w", pady=(4, 0))

    tk.Button(
        button_grid,
        text="Run test shower",
        command=lambda: _run_test_shower(spinbox, primary_var, batch_no_plot_var, elog_var, status_var, log_box),
        width=26,
        pady=5,
        bg=BTN_BG,
    ).grid(row=0, column=0, padx=(0, 8), pady=4, sticky="w")

    tk.Button(button_grid, text="Exit", command=root.destroy, width=26, pady=5, bg=EXIT_BG).grid(
        row=0, column=1, padx=(0, 8), pady=(8, 0), sticky="w"
    )

    log_frame = tk.Frame(root, padx=14, pady=8)
    log_frame.pack(fill="both", expand=True)
    tk.Label(log_frame, text="Run output").pack(anchor="w")
    log_box = scrolledtext.ScrolledText(log_frame, height=10, wrap="word", state="disabled")
    log_box.pack(fill="both", expand=True)

    footer = tk.Frame(root, padx=14, pady=10)
    footer.pack(side="bottom", fill="x")

    logo_image = _make_logo()
    if logo_image is not None:
        logo_label = tk.Label(footer, image=logo_image)
        logo_label.image = logo_image
        logo_label.pack()

    tk.Label(footer, text="(c) Jiri Kvita 2025--2027").pack(pady=(6, 0))

    root.mainloop()


if __name__ == "__main__":
    main(sys.argv)
