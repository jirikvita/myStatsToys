#!/usr/bin/env python3

import os
import subprocess
import sys
import tkinter as tk
from tkinter import messagebox

from gravity_pyplot import SOLAR_CONFIGS


class GravityLauncher:
    def __init__(self, root):
        self.root = root
        self.root.title('Gravity launcher')
        self.root.protocol('WM_DELETE_WINDOW', self.exit_app)

        self.config_options = [
            ('Sun + Earth', 'sun-earth'),
            ('Sun + Earth + Dooms Day + Jupiter', 'sun-earth-doomsday-jupiter'),
            ('Inner planets + Dooms Day', 'inner-with-doomsday'),
            ('Full system (with Dooms Day)', 'full-with-doomsday'),
            ('Full system (without Dooms Day)', 'full-without-doomsday'),
        ]
        self.proc_by_key = {}
        self.button_by_key = {}
        self.status_var = tk.StringVar(value='Idle')

        self.script_dir = os.path.dirname(os.path.abspath(__file__))
        self.script_path = os.path.join(self.script_dir, 'gravity_pyplot.py')

        self._build_ui()
        self.root.after(500, self._poll_process)

    def _build_ui(self):
        frm = tk.Frame(self.root, padx=12, pady=12)
        frm.grid(row=0, column=0, sticky='nsew')

        tk.Label(frm, text='Planets configuration:', font=('TkDefaultFont', 10, 'bold')).grid(row=0, column=0, sticky='w', pady=(0, 8))

        for idx, (label, key) in enumerate(self.config_options, start=1):
            btn = tk.Button(
                frm,
                text=label,
                bg='light green',
                activebackground='pale green',
                width=42,
                command=lambda cfg=key: self.toggle_config(cfg),
            )
            btn.grid(row=idx, column=0, sticky='we', pady=2)
            self.button_by_key[key] = btn

        tk.Label(frm, textvariable=self.status_var).grid(row=len(self.config_options) + 1, column=0, sticky='w', pady=(10, 6))
        tk.Label(frm, text='(c) Jiri Kvita 2020-2026').grid(row=len(self.config_options) + 2, column=0, sticky='w', pady=(0, 10))

        exit_btn = tk.Button(frm, text='Exit', bg='light coral', activebackground='salmon', command=self.exit_app)
        exit_btn.grid(row=len(self.config_options) + 3, column=0, sticky='we')

    def toggle_config(self, config_key):
        proc = self.proc_by_key.get(config_key)
        if proc is not None and proc.poll() is None:
            proc.terminate()
            self.status_var.set(f'Stopping: {config_key}')
            return

        if not os.path.exists(self.script_path):
            messagebox.showerror('Gravity launcher', 'Cannot find gravity_pyplot.py')
            return
        if config_key not in SOLAR_CONFIGS:
            messagebox.showerror('Gravity launcher', f'Invalid configuration: {config_key}')
            return

        cmd = [sys.executable, self.script_path, f'--solar-config={config_key}']
        try:
            self.proc_by_key[config_key] = subprocess.Popen(cmd, cwd=self.script_dir)
            self.button_by_key[config_key].configure(bg='light blue', activebackground='powder blue')
            self.status_var.set(f'Running: {config_key}')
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
                self.button_by_key[key].configure(bg='light green', activebackground='pale green')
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
