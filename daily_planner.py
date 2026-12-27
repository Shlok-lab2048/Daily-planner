import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime, date, timedelta
import sqlite3
import os
import sys
import subprocess
from pathlib import Path

APP_NAME = "My Daily Planner"
DB_PATH = Path.home() / "DailyPlanner" / "planner.db"
DB_PATH.parent.mkdir(parents=True, exist_ok=True)

def today_text():
    return date.today().isoformat()

class PlannerApp:
    def __init__(self, root):
        self.root = root
        self.root.title(APP_NAME)
        self.root.geometry("1120x760")
        self.root.minsize(900, 620)
        self.root.configure(bg="#f4f6fb")
        self.conn = sqlite3.connect(DB_PATH)
        self.conn.row_factory = sqlite3.Row
        self.init_db()
        self.dark = False
        self.always_on_top = tk.BooleanVar(value=True)
        self.start_with_windows = tk.BooleanVar(value=False)
        self.view_mode = tk.StringVar(value="Day")
        self.selected_date = tk.StringVar(value=today_text())
        self._build_style()
        self._build_ui()
        self.root.attributes("-topmost", True)
        self.refresh()
        self.check_due_tasks()
        self.root.protocol("WM_DELETE_WINDOW", self.on_close)

    def init_db(self):
        self.conn.execute("""
            CREATE TABLE IF NOT EXISTS tasks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                task_date TEXT NOT NULL,
                task_time TEXT NOT NULL,
                title TEXT NOT NULL,
                category TEXT NOT NULL DEFAULT 'Personal',
                status TEXT NOT NULL DEFAULT 'Pending',
                snooze_until TEXT,
                prompted INTEGER NOT NULL DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)
        self.conn.commit()

    def _build_style(self):
        self.style = ttk.Style()
        try:
            self.style.theme_use("clam")
        except tk.TclError:
            pass
        self.apply_theme()

    def apply_theme(self):
        bg = "#171b26" if self.dark else "#f4f6fb"
        panel = "#222838" if self.dark else "#ffffff"
        fg = "#edf1f7" if self.dark else "#20283a"
        muted = "#aab4c5" if self.dark else "#657089"
        field = "#2b3345" if self.dark else "#f7f8fc"
        self.colors = dict(bg=bg, panel=panel, fg=fg, muted=muted, field=field)
        self.root.configure(bg=bg)
        self.style.configure("TFrame", background=bg)
        self.style.configure("Panel.TFrame", background=panel)
        self.style.configure("TLabel", background=bg, foreground=fg, font=("Segoe UI", 10))
        self.style.configure("Title.TLabel", background=bg, foreground=fg, font=("Segoe UI", 23, "bold"))
        self.style.configure("Sub.TLabel", background=bg, foreground=muted, font=("Segoe UI", 10))
        self.style.configure("Panel.TLabel", background=panel, foreground=fg, font=("Segoe UI", 10))
        self.style.configure("PanelTitle.TLabel", background=panel, foreground=fg, font=("Segoe UI", 12, "bold"))
        self.style.configure("TButton", font=("Segoe UI", 10), padding=7)
        self.style.configure("Accent.TButton", font=("Segoe UI", 10, "bold"), padding=8)
        self.style.configure("Treeview", background=panel, fieldbackground=panel, foreground=fg,
                             rowheight=31, font=("Segoe UI", 10), borderwidth=0)
        self.style.configure("Treeview.Heading", background=field, foreground=fg, font=("Segoe UI", 9, "bold"))
        self.style.map("Treeview", background=[("selected", "#4263eb")], foreground=[("selected", "#ffffff")])
        self.style.configure("TEntry", fieldbackground=field, foreground=fg, padding=6)
        self.style.configure("TCombobox", fieldbackground=field, foreground=fg, padding=5)
        self.style.configure("TCheckbutton", background=bg, foreground=fg)
        self.style.configure("TLabelframe", background=panel, foreground=fg)
        self.style.configure("TLabelframe.Label", background=panel, foreground=fg)

    def panel(self, parent, **kwargs):
        return ttk.Frame(parent, style="Panel.TFrame", padding=14, **kwargs)

    def _build_ui(self):
        outer = ttk.Frame(self.root, padding=20)
        outer.pack(fill="both", expand=True)

        header = ttk.Frame(outer)
        header.pack(fill="x", pady=(0, 15))
        titlebox = ttk.Frame(header)
        titlebox.pack(side="left", fill="x", expand=True)
        ttk.Label(titlebox, text="My Daily Planner", style="Title.TLabel").pack(anchor="w")
        ttk.Label(titlebox, text="Plan your day. Stay on track. Celebrate every completed task.",
                  style="Sub.TLabel").pack(anchor="w", pady=(3, 0))
        controls = ttk.Frame(header)
        controls.pack(side="right")
        ttk.Button(controls, text="🌙 / ☀ Theme", command=self.toggle_theme).pack(side="left", padx=4)
        ttk.Checkbutton(controls, text="Always on top", variable=self.always_on_top,
                        command=self.toggle_topmost).pack(side="left", padx=8)

        stats = ttk.Frame(outer)
        stats.pack(fill="x", pady=(0, 14))
        self.stat_labels = {}
        for key, label in [("total", "TOTAL TASKS"), ("done", "COMPLETED"), ("pending", "PENDING"), ("rate", "COMPLETION")]:
            card = self.panel(stats)
            card.pack(side="left", fill="x", expand=True, padx=(0, 10))
            ttk.Label(card, text=label, style="Sub.TLabel").pack(anchor="w")
            val = ttk.Label(card, text="0", style="PanelTitle.TLabel", font=("Segoe UI", 21, "bold"))
            val.pack(anchor="w", pady=(4, 0))
            self.stat_labels[key] = val

        content = ttk.Frame(outer)
        content.pack(fill="both", expand=True)
        left = self.panel(content)
        left.pack(side="left", fill="y", padx=(0, 14))
        left.configure(width=300)
        left.pack_propagate(False)
        ttk.Label(left, text="ADD A TASK", style="PanelTitle.TLabel").pack(anchor="w", pady=(0, 12))

        self.title_var = tk.StringVar()
        self.date_var = tk.StringVar(value=today_text())
        self.time_var = tk.StringVar(value="09:00")
        self.category_var = tk.StringVar(value="Personal")
        self.reminder_var = tk.StringVar(value="At task time")

        self._field(left, "Task", self.title_var, "e.g. Prepare lesson plan")
        self._field(left, "Date (YYYY-MM-DD)", self.date_var, today_text())
        self._field(left, "Time (24-hour HH:MM)", self.time_var, "09:00")
        ttk.Label(left, text="Category", style="Panel.TLabel").pack(anchor="w", pady=(8, 4))
        cat = ttk.Combobox(left, textvariable=self.category_var, state="normal",
                           values=["Work", "Teaching", "Personal", "Shopping", "Health", "Other"])
        cat.pack(fill="x")
        ttk.Label(left, text="Reminder", style="Panel.TLabel").pack(anchor="w", pady=(8, 4))
        ttk.Combobox(left, textvariable=self.reminder_var, state="readonly",
                     values=["At task time", "5 minutes before", "10 minutes before"]).pack(fill="x")
        ttk.Button(left, text="+ Add task", style="Accent.TButton", command=self.add_task).pack(fill="x", pady=(16, 8))
        ttk.Button(left, text="Add today's date", command=lambda: self.date_var.set(today_text())).pack(fill="x")
        ttk.Separator(left).pack(fill="x", pady=16)
        ttk.Label(left, text="DESKTOP SETTINGS", style="PanelTitle.TLabel").pack(anchor="w", pady=(0, 8))
        ttk.Checkbutton(left, text="Launch when Windows starts", variable=self.start_with_windows,
                        command=self.set_startup).pack(anchor="w", pady=5)
        ttk.Label(left, text="Your tasks are saved automatically on this computer.",
                  style="Sub.TLabel", wraplength=250).pack(anchor="w", pady=(10, 0))

        right = ttk.Frame(content)
        right.pack(side="left", fill="both", expand=True)
        toolbar = self.panel(right)
        toolbar.pack(fill="x", pady=(0, 12))
        ttk.Label(toolbar, text="YOUR SCHEDULE", style="PanelTitle.TLabel").pack(side="left")
        ttk.Label(toolbar, text="Date:", style="Panel.TLabel").pack(side="left", padx=(18, 5))
        date_entry = ttk.Entry(toolbar, textvariable=self.selected_date, width=13)
        date_entry.pack(side="left")
        date_entry.bind("<Return>", lambda e: self.refresh())
        ttk.Button(toolbar, text="Today", command=self.go_today).pack(side="left", padx=5)
        ttk.Label(toolbar, text="View:", style="Panel.TLabel").pack(side="left", padx=(12, 5))
        view = ttk.Combobox(toolbar, textvariable=self.view_mode, state="readonly",
                            values=["Day", "Week", "Month"], width=8)
        view.pack(side="left")
        view.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        ttk.Button(toolbar, text="Refresh", command=self.refresh).pack(side="right")

        list_panel = self.panel(right)
        list_panel.pack(fill="both", expand=True)
        columns = ("time", "task", "category", "status")
        self.tree = ttk.Treeview(list_panel, columns=columns, show="headings", selectmode="browse")
        for col, label, width in [("time", "TIME", 100), ("task", "TASK", 330), ("category", "CATEGORY", 130), ("status", "STATUS", 130)]:
            self.tree.heading(col, text=label)
            self.tree.column(col, width=width, anchor="w")
        self.tree.pack(fill="both", expand=True)
        self.tree.tag_configure("Completed", foreground="#20a36b")
        self.tree.tag_configure("Not completed", foreground="#d97706")
        self.tree.bind("<Double-1>", lambda e: self.mark_completed())

        actions = ttk.Frame(right)
        actions.pack(fill="x", pady=(10, 0))
        ttk.Button(actions, text="✓ Mark completed", command=self.mark_completed).pack(side="left", padx=(0, 6))
        ttk.Button(actions, text="Not completed", command=self.mark_not_completed).pack(side="left", padx=6)
        ttk.Button(actions, text="Snooze 10 min", command=self.snooze_selected).pack(side="left", padx=6)
        ttk.Button(actions, text="Delete task", command=self.delete_selected).pack(side="left", padx=6)
        self.footer = ttk.Label(outer, text="Tip: keep this window open to receive task-time prompts.",
                                style="Sub.TLabel")
        self.footer.pack(anchor="w", pady=(12, 0))

    def _field(self, parent, label, var, placeholder):
        ttk.Label(parent, text=label, style="Panel.TLabel").pack(anchor="w", pady=(8, 4))
        entry = ttk.Entry(parent, textvariable=var)
        entry.pack(fill="x")
        return entry

    def toggle_theme(self):
        self.dark = not self.dark
        self.apply_theme()

    def toggle_topmost(self):
        self.root.attributes("-topmost", bool(self.always_on_top.get()))

    def go_today(self):
        self.selected_date.set(today_text())
        self.refresh()

    def add_task(self):
        title = self.title_var.get().strip()
        d = self.date_var.get().strip()
        t = self.time_var.get().strip()
        try:
            datetime.strptime(d, "%Y-%m-%d")
            datetime.strptime(t, "%H:%M")
        except ValueError:
            messagebox.showerror("Check date and time", "Use date YYYY-MM-DD and time HH:MM (24-hour format).")
            return
        if not title:
            messagebox.showwarning("Task needed", "Please enter a task name.")
            return
        self.conn.execute("""INSERT INTO tasks(task_date, task_time, title, category, status, created_at)
                             VALUES(?,?,?,?,?,?)""",
                          (d, t, title, self.category_var.get().strip() or "Personal",
                           "Pending", datetime.now().isoformat(timespec="seconds")))
        self.conn.commit()
        self.title_var.set("")
        self.selected_date.set(d)
        self.refresh()

    def date_range(self):
        try:
            d = datetime.strptime(self.selected_date.get().strip(), "%Y-%m-%d").date()
        except ValueError:
            d = date.today()
            self.selected_date.set(d.isoformat())
        mode = self.view_mode.get()
        if mode == "Week":
            start = d - timedelta(days=d.weekday())
            return start.isoformat(), (start + timedelta(days=6)).isoformat()
        if mode == "Month":
            start = d.replace(day=1)
            if start.month == 12:
                end = date(start.year + 1, 1, 1) - timedelta(days=1)
            else:
                end = date(start.year, start.month + 1, 1) - timedelta(days=1)
            return start.isoformat(), end.isoformat()
        return d.isoformat(), d.isoformat()

    def refresh(self):
        start, end = self.date_range()
        rows = self.conn.execute("""SELECT * FROM tasks WHERE task_date BETWEEN ? AND ?
                                    ORDER BY task_date, task_time""", (start, end)).fetchall()
        for item in self.tree.get_children():
            self.tree.delete(item)
        for r in rows:
            display_date = "" if start == end else r["task_date"] + "  "
            self.tree.insert("", "end", iid=str(r["id"]),
                             values=(display_date + r["task_time"], r["title"], r["category"], r["status"]),
                             tags=(r["status"],))
        total = len(rows)
        done = sum(1 for r in rows if r["status"] == "Completed")
        pending = sum(1 for r in rows if r["status"] == "Pending")
        rate = round(done * 100 / total) if total else 0
        self.stat_labels["total"].configure(text=str(total))
        self.stat_labels["done"].configure(text=str(done))
        self.stat_labels["pending"].configure(text=str(pending))
        self.stat_labels["rate"].configure(text=f"{rate}%")
        self.footer.configure(text=f"Showing {start} to {end} • Tasks are stored locally in {DB_PATH}")

    def selected_id(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def update_status(self, status):
        task_id = self.selected_id()
        if not task_id:
            messagebox.showinfo("Select a task", "Please select a task first.")
            return
        self.conn.execute("UPDATE tasks SET status=?, snooze_until=NULL WHERE id=?", (status, task_id))
        self.conn.commit()
        self.refresh()

    def mark_completed(self):
        self.update_status("Completed")

    def mark_not_completed(self):
        self.update_status("Not completed")

    def snooze_selected(self):
        task_id = self.selected_id()
        if not task_id:
            messagebox.showinfo("Select a task", "Please select a task first.")
            return
        until = (datetime.now() + timedelta(minutes=10)).isoformat(timespec="seconds")
        self.conn.execute("UPDATE tasks SET status='Pending', snooze_until=?, prompted=0 WHERE id=?",
                          (until, task_id))
        self.conn.commit()
        self.refresh()

    def delete_selected(self):
        task_id = self.selected_id()
        if not task_id:
            messagebox.showinfo("Select a task", "Please select a task first.")
            return
        if messagebox.askyesno("Delete task", "Delete this task permanently?"):
            self.conn.execute("DELETE FROM tasks WHERE id=?", (task_id,))
            self.conn.commit()
            self.refresh()

    def check_due_tasks(self):
        now = datetime.now()
        rows = self.conn.execute("""SELECT * FROM tasks WHERE status='Pending' ORDER BY task_date, task_time""").fetchall()
        for r in rows:
            due = datetime.strptime(r["task_date"] + " " + r["task_time"], "%Y-%m-%d %H:%M")
            snooze = datetime.fromisoformat(r["snooze_until"]) if r["snooze_until"] else None
            if (snooze and now >= snooze) or (not snooze and now >= due and not r["prompted"]):
                self.prompt_for_task(r)
                break
        self.root.after(15000, self.check_due_tasks)

    def prompt_for_task(self, task):
        self.conn.execute("UPDATE tasks SET prompted=1 WHERE id=?", (task["id"],))
        self.conn.commit()
        win = tk.Toplevel(self.root)
        win.title("Task check-in")
        win.geometry("430x245")
        win.resizable(False, False)
        win.transient(self.root)
        win.grab_set()
        win.attributes("-topmost", True)
        frame = ttk.Frame(win, padding=22)
        frame.pack(fill="both", expand=True)
        ttk.Label(frame, text="Time to check in!", font=("Segoe UI", 17, "bold")).pack(anchor="w")
        ttk.Label(frame, text=task["title"], font=("Segoe UI", 12)).pack(anchor="w", pady=(12, 4))
        ttk.Label(frame, text=f"Scheduled for {task['task_date']} at {task['task_time']}. Have you completed it?").pack(anchor="w")
        buttons = ttk.Frame(frame)
        buttons.pack(fill="x", pady=(24, 0))
        def choose(status):
            self.conn.execute("UPDATE tasks SET status=?, snooze_until=NULL WHERE id=?", (status, task["id"]))
            self.conn.commit()
            win.destroy()
            self.refresh()
        def snooze():
            until = (datetime.now() + timedelta(minutes=10)).isoformat(timespec="seconds")
            self.conn.execute("UPDATE tasks SET snooze_until=?, prompted=0 WHERE id=?", (until, task["id"]))
            self.conn.commit()
            win.destroy()
        ttk.Button(buttons, text="Yes, completed", command=lambda: choose("Completed")).pack(side="left", padx=(0, 6))
        ttk.Button(buttons, text="Not yet", command=lambda: choose("Not completed")).pack(side="left", padx=6)
        ttk.Button(buttons, text="Snooze 10 min", command=snooze).pack(side="left", padx=6)

    def set_startup(self):
        startup = Path(os.environ.get("APPDATA", str(Path.home()))) / "Microsoft" / "Windows" / "Start Menu" / "Programs" / "Startup"
        startup.mkdir(parents=True, exist_ok=True)
        shortcut = startup / "Daily Planner.bat"
        if self.start_with_windows.get():
            if getattr(sys, "frozen", False):
                target = sys.executable
                shortcut.write_text(f'@echo off\nstart "" "{target}"\n', encoding="utf-8")
            else:
                py = sys.executable
                script = Path(__file__).resolve()
                shortcut.write_text(f'@echo off\nstart "" "{py}" "{script}"\n', encoding="utf-8")
            messagebox.showinfo("Startup enabled", "Daily Planner will open when you sign in to Windows.")
        else:
            if shortcut.exists():
                shortcut.unlink()
            messagebox.showinfo("Startup disabled", "Daily Planner will no longer launch automatically.")

    def on_close(self):
        self.conn.close()
        self.root.destroy()

if __name__ == "__main__":
    root = tk.Tk()
    app = PlannerApp(root)
    root.mainloop()
