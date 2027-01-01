#!/usr/bin/python3

import subprocess
import sys
import threading
import tkinter as tk
from pathlib import Path
from tkinter import scrolledtext
from tkinter import filedialog, messagebox


BASE_DIR = Path(__file__).resolve().parent
PYTHON_DIR = BASE_DIR / "python"
SCRIPTS_DIR = BASE_DIR / "scripts"
BTN_BG = "#c8f7c5"
EXIT_BG = "#ffb3b3"


def _append_log(log_box, message):
    log_box.configure(state="normal")
    log_box.insert("end", message)
    log_box.see("end")
    log_box.configure(state="disabled")


def _run_command(cmd, description, status_var, log_box):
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
        status_var.set(f"Started: {description}")

        def _stream_output():
            assert process.stdout is not None
            for line in process.stdout:
                log_box.after(0, _append_log, log_box, line)
            code = process.wait()
            log_box.after(0, _append_log, log_box, f"[exit {code}] {description}\n")

        threading.Thread(target=_stream_output, daemon=True).start()
    except Exception as exc:
        status_var.set(f"Failed: {description}")
        messagebox.showerror("Run failed", f"Could not start:\n{description}\n\n{exc}")


def _run_shell_script(script_name, status_var, log_box):
    _run_command(["bash", str(SCRIPTS_DIR / script_name)], script_name, status_var, log_box)


def _confirm_and_run_shell_script(script_name, status_var, log_box):
    if not messagebox.askyesno("Are you sure?", f"Run {script_name}?"):
        status_var.set(f"Canceled: {script_name}")
        return
    _run_shell_script(script_name, status_var, log_box)


def _run_python_script(script_name, status_var, log_box, args=None):
    args = args or []
    _run_command([sys.executable, str(PYTHON_DIR / script_name), *args], f"{script_name} {' '.join(args)}".strip(), status_var, log_box)

def _run_root_python_script(script_name, status_var, log_box, args=None):
    args = args or []
    _run_command([sys.executable, str(BASE_DIR / script_name), *args], f"{script_name} {' '.join(args)}".strip(), status_var, log_box)


def _run_cmpxmean(status_var, generator_var, log_box):
    selected_dir = filedialog.askdirectory(
        title="Select AirShowers simulated/root_* directory for cmpXmean.py",
        initialdir=str(BASE_DIR / "simulated"),
        mustexist=True,
    )
    if not selected_dir:
        status_var.set("cmpXmean canceled")
        return
    _run_python_script("cmpXmean.py", status_var, log_box, [selected_dir, generator_var.get(), "-b"])


def _make_logo(footer_frame):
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


def main():
    root = tk.Tk()
    root.title("AirShowers Master GUI")
    root.geometry("720x1040")
    root.minsize(680, 600)

    status_var = tk.StringVar(value="Ready")
    generator_var = tk.StringVar(value="EPOS")

    top_frame = tk.Frame(root, padx=14, pady=10)
    top_frame.pack(fill="x")

    tk.Label(top_frame, text="AirShowers - Personal Workflow", font=("Arial", 16, "bold")).pack(anchor="w")
    tk.Label(top_frame, textvariable=status_var, fg="navy").pack(anchor="w", pady=(6, 0))

    controls = tk.Frame(root, padx=14, pady=8)
    controls.pack(fill="both", expand=True)

    buttons = [
        ("Run GetAll.sh", lambda: _confirm_and_run_shell_script("GetAll.sh", status_var, log_box)),
        ("Run runCmpAll.sh", lambda: _confirm_and_run_shell_script("runCmpAll.sh", status_var, log_box)),
        ("Run drawCmpGraphs.py", lambda: _run_python_script("drawCmpGraphs.py", status_var, log_box)),
        ("Run quickPlotStdVsXmaxCmp.py", lambda: _run_python_script("quickPlotStdVsXmaxCmp.py", status_var, log_box)),
        ("Run gui.py", lambda: _run_root_python_script("gui.py", status_var, log_box)),
    ]

    button_grid = tk.Frame(controls)
    button_grid.pack(anchor="w")
    for idx, (text, action) in enumerate(buttons):
        row = idx // 2
        col = idx % 2
        tk.Button(button_grid, text=text, command=action, width=24, pady=5, bg=BTN_BG).grid(
            row=row, column=col, padx=(0, 8), pady=4, sticky="w"
        )

    cmp_frame = tk.Frame(controls, pady=8)
    cmp_frame.pack(anchor="w", fill="x")
    tk.Label(cmp_frame, text="cmpXmean generator:").pack(side="left")
    tk.OptionMenu(cmp_frame, generator_var, "EPOS", "SIBYLL").pack(side="left", padx=8)
    tk.Button(
        cmp_frame,
        text="Run cmpXmean.py (select directory...)",
        command=lambda: _run_cmpxmean(status_var, generator_var, log_box),
        pady=4,
        bg=BTN_BG,
    ).pack(side="left", padx=8)

    tk.Button(button_grid, text="Exit", command=root.destroy, width=24, pady=5, bg=EXIT_BG).grid(
        row=(len(buttons) // 2) + (len(buttons) % 2), column=0, padx=(0, 8), pady=(12, 0), sticky="w"
    )

    log_frame = tk.Frame(root, padx=14, pady=8)
    log_frame.pack(fill="both", expand=True)
    tk.Label(log_frame, text="Script output").pack(anchor="w")
    log_box = scrolledtext.ScrolledText(log_frame, height=10, wrap="word", state="disabled")
    log_box.pack(fill="both", expand=True)

    footer = tk.Frame(root, padx=14, pady=10)
    footer.pack(side="bottom", fill="x")

    logo_image = _make_logo(footer)
    if logo_image is not None:
        logo_label = tk.Label(footer, image=logo_image)
        logo_label.image = logo_image
        logo_label.pack()

    tk.Label(footer, text="(c) Jiri Kvita 2025--2027").pack(pady=(6, 0))

    root.mainloop()


if __name__ == "__main__":
    main()
