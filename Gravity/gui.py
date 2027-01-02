#!/usr/bin/env python3

import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

from gravity_pyplot import SOLAR_CONFIGS, BINARY_CONFIGS, TERTIARY_CONFIGS, SYSTEM_CONFIGS


class GravityLauncher:
    def __init__(self, root):
        self.root = root
        self.root.title('Gravity launcher')
        self.root.protocol('WM_DELETE_WINDOW', self.exit_app)

        self.proc_by_key = {}
        self.button_by_key = {}
        self.button_style_by_key = {}
        self.status_var = tk.StringVar(value='Idle')

        self.script_dir = os.path.dirname(os.path.abspath(__file__))
        self.script_path = os.path.join(self.script_dir, 'gravity_pyplot.py')

        self._build_ui()
        self.root.after(500, self._poll_process)

    def _build_ui(self):
        frm = tk.Frame(self.root, padx=12, pady=12)
        frm.grid(row=0, column=0, sticky='nsew')

        tk.Label(frm, text='Planets configuration:', font=('TkDefaultFont', 10, 'bold')).grid(
            row=0, column=0, columnspan=3, sticky='w', pady=(0, 8)
        )

        families = [
            ('Solar system', 'solar', SOLAR_CONFIGS, 'light green', 'pale green'),
            ('Binary system', 'binary', BINARY_CONFIGS, 'light yellow', 'lemon chiffon'),
            ('Tertiary system', 'tertiary', TERTIARY_CONFIGS, 'plum1', 'plum2'),
        ]

        for col, (title, system_name, presets, bg, active_bg) in enumerate(families):
            col_frame = tk.LabelFrame(frm, text=title, padx=8, pady=8)
            col_frame.grid(row=1, column=col, sticky='n', padx=4)
            for idx, (preset_key, preset_label) in enumerate(presets.items()):
                key = f'{system_name}:{preset_key}'
                btn = tk.Button(
                    col_frame,
                    text=preset_label,
                    bg=bg,
                    activebackground=active_bg,
                    width=34,
                    command=lambda cfg=key: self.toggle_config(cfg),
                )
                btn.grid(row=idx, column=0, sticky='we', pady=2)
                self.button_by_key[key] = btn
                self.button_style_by_key[key] = (bg, active_bg)

        tk.Label(frm, textvariable=self.status_var).grid(row=2, column=0, columnspan=3, sticky='w', pady=(10, 6))
        screenshot_path = os.path.join(self.script_dir, 'png', 'Screenshot_from_2027-01-02_15-11-46.png')
        self.preview_image = None
        if os.path.exists(screenshot_path):
            try:
                img = tk.PhotoImage(file=screenshot_path)
                max_w, max_h = 840, 380
                fw = max(1, (img.width() + max_w - 1) // max_w)
                fh = max(1, (img.height() + max_h - 1) // max_h)
                factor = max(fw, fh)
                if factor > 1:
                    img = img.subsample(factor, factor)
                self.preview_image = img
                tk.Label(frm, image=self.preview_image).grid(row=3, column=0, columnspan=3, sticky='w', pady=(0, 8))
            except tk.TclError:
                pass

        tk.Label(frm, text='(c) Jiri Kvita 2021-2027').grid(row=4, column=0, columnspan=3, sticky='w', pady=(0, 10))

        exit_btn = tk.Button(frm, text='Exit', bg='light coral', activebackground='salmon', command=self.exit_app)
        exit_btn.grid(row=5, column=0, columnspan=3, sticky='we')

    def toggle_config(self, config_key):
        proc = self.proc_by_key.get(config_key)
        if proc is not None and proc.poll() is None:
            proc.terminate()
            self.status_var.set(f'Stopping: {config_key}')
            return

        if not os.path.exists(self.script_path):
            messagebox.showerror('Gravity launcher', 'Cannot find gravity_pyplot.py')
            return
        system_name, preset_name = config_key.split(':', 1)
        if system_name not in SYSTEM_CONFIGS:
            messagebox.showerror('Gravity launcher', f'Invalid system: {system_name}')
            return
        if system_name == 'solar' and preset_name not in SOLAR_CONFIGS:
            messagebox.showerror('Gravity launcher', f'Invalid solar configuration: {preset_name}')
            return
        if system_name == 'binary' and preset_name not in BINARY_CONFIGS:
            messagebox.showerror('Gravity launcher', f'Invalid binary configuration: {preset_name}')
            return
        if system_name == 'tertiary' and preset_name not in TERTIARY_CONFIGS:
            messagebox.showerror('Gravity launcher', f'Invalid tertiary configuration: {preset_name}')
            return

        cmd = [sys.executable, self.script_path, f'--system={system_name}']
        if system_name == 'solar':
            cmd.append(f'--solar-config={preset_name}')
        elif system_name == 'binary':
            cmd.append(f'--binary-config={preset_name}')
        elif system_name == 'tertiary':
            cmd.append(f'--tertiary-config={preset_name}')
        try:
            self.proc_by_key[config_key] = subprocess.Popen(cmd, cwd=self.script_dir)
            self.button_by_key[config_key].configure(bg='light blue', activebackground='powder blue')
            self.status_var.set(f'Running: {system_name} ({preset_name})')
        except OSError as exc:
            messagebox.showerror('Gravity launcher', f'Failed to start simulation:\n{exc}')
            self.proc_by_key.pop(config_key, None)
            self.button_by_key[config_key].configure(bg='light green', activebackground='pale green')
            self.status_var.set('Idle')

    def _poll_process(self):
        finished_any = False
        for key in list(self.proc_by_key.keys()):
            proc = self.proc_by_key[key]
            if proc.poll() is not None:
                finished_any = True
                bg, active_bg = self.button_style_by_key[key]
                self.button_by_key[key].configure(bg=bg, activebackground=active_bg)
                self.proc_by_key.pop(key, None)
        if finished_any and not self.proc_by_key:
            self.status_var.set('Idle')
        self.root.after(500, self._poll_process)

    def exit_app(self):
        for key in list(self.proc_by_key.keys()):
            proc = self.proc_by_key[key]
            if proc.poll() is None:
                proc.terminate()
        self.root.destroy()


def main():
    root = tk.Tk()
    GravityLauncher(root)
    root.mainloop()


if __name__ == '__main__':
    main()
