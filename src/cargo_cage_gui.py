"""Interactive standalone GUI for the cargo cage / bottle mount.

Run:
    .venv/bin/python src/cargo_cage_gui.py
    .venv/bin/python src/cargo_cage.py --gui

Sliders and numeric boxes control build_cage() parameters. The right side is a
software-rendered preview: drag to orbit, wheel to zoom. Export writes both
STEP and STL.
"""

from __future__ import annotations

import math
import queue
import sys
import threading
from pathlib import Path

import tkinter as tk
from tkinter import filedialog, messagebox, ttk

import build123d as bd
import numpy as np

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))

from cargo_cage import DEFAULTS, build_cage


# (tab, key, label, kind, min, max, slider step, unit)
CONTROLS = [
    ("Main", "width", "Width", "float", 50, 200, 1, "mm"),
    ("Main", "wrap", "Wrap % (0=auto)", "float", 0, 95, 1, ""),
    ("Main", "height", "Height", "float", 80, 340, 1, "mm"),
    ("Main", "radius", "Radius", "float", 20, 300, 1, "mm"),
    ("Main", "thickness", "Thickness", "float", 1, 5, 0.5, "mm"),
    ("Main", "bottom_depth", "Shelf depth", "float", 5, 40, 1, "mm"),
    ("Main", "bottom_thickness", "Shelf thickness", "float", 2, 5, 0.5, "mm"),
    ("Slots", "slot_width", "Slot width (0=auto)", "float", 0, 20, 0.5, "mm"),
    ("Slots", "cols", "Columns per side (0=auto)", "int", 0, 10, 1, ""),
    ("Slots", "rows", "Rows (0=auto)", "int", 0, 10, 1, ""),
    ("Slots", "row_gap", "Row gap", "float", 2, 30, 1, "mm"),
    ("Slots", "edge_margin", "Edge margin", "float", 2, 20, 1, "mm"),
    ("Slots", "min_gap", "Min slot gap", "float", 1, 20, 0.1, "mm"),
    ("Slots", "pocket_width", "Centre recess width", "float", 4, 40, 1, "mm"),
    ("Slots", "pocket_depth", "Centre recess depth", "float", 0, 5, 0.5, "mm"),
    ("Rail & Mount", "rail_height", "Rail height", "float", 0, 12, 0.5, "mm"),
    ("Rail & Mount", "rail_top_width", "Rail top width", "float", 8, 30, 1, "mm"),
    ("Rail & Mount", "rail_base_width", "Rail base width", "float", 8, 40, 1, "mm"),
    ("Rail & Mount", "mount_bolt", "Mount bolt", "float", 3, 8, 0.5, "mm"),
    ("Rail & Mount", "mount_pitch", "Mount pitch", "float", 20, 120, 1, "mm"),
    ("Rail & Mount", "mount_z0", "First mount Z (0=auto)", "float", 0, 100, 1, "mm"),
    ("Rail & Mount", "mount_holes", "Mount holes (0=auto)", "int", 0, 10, 1, ""),
]

TABS = ["Main", "Slots", "Rail & Mount"]


class ParamRow:
    """One label + slider + numeric entry row.

    The slider covers its own range; the numeric entry is authoritative and may
    sit outside that range as an override. The build itself decides whether an
    override is physically possible.
    """

    def __init__(self, parent, key, label, kind, lo, hi, step, unit, default, on_change):
        self.key = key
        self.kind = kind
        self.lo = float(lo)
        self.hi = float(hi)
        self.step = float(step)
        self.integer = kind == "int"
        self.on_change = on_change
        self._syncing = False
        self._override_style = None

        self.frame = ttk.Frame(parent)
        self.frame.pack(fill="x", pady=3)
        text = f"{label} ({unit})" if unit else label
        ttk.Label(self.frame, text=text, width=21, anchor="w").pack(side="left")
        self.var = tk.DoubleVar(value=self._coerce(default))
        self.slider_var = tk.DoubleVar(value=self._slider_value(default))
        self.entry_var = tk.StringVar(value=self._fmt(default))
        self.scale = ttk.Scale(
            self.frame, from_=lo, to=hi, variable=self.slider_var,
            command=self._on_scale, length=150,
        )
        self.scale.pack(side="left", fill="x", expand=True, padx=(4, 6))
        self.entry = ttk.Entry(
            self.frame, textvariable=self.entry_var, width=7, justify="right"
        )
        self.entry.pack(side="left")
        self.entry.bind("<Return>", self._commit)
        self.entry.bind("<FocusOut>", self._commit)
        self._set_override_style(float(default))

    def _fmt(self, value):
        if self.integer:
            return str(int(round(float(value))))
        return f"{float(value):.2f}".rstrip("0").rstrip(".")

    def _coerce(self, value):
        value = float(value)
        return float(int(round(value))) if self.integer else value

    def _slider_value(self, value):
        value = min(max(float(value), self.lo), self.hi)
        if self.integer:
            return float(int(round(value)))
        if self.step:
            value = round(round(value / self.step) * self.step, 4)
        return min(max(value, self.lo), self.hi)

    def _set_override_style(self, value):
        style = "Override.TEntry" if value < self.lo - 1e-9 or value > self.hi + 1e-9 else "TEntry"
        if style != self._override_style:
            self.entry.configure(style=style)
            self._override_style = style

    def _apply(self, value, update_slider=True, notify=False):
        value = self._coerce(value)
        self._syncing = True
        self.var.set(value)
        self.entry_var.set(self._fmt(value))
        if update_slider:
            self.slider_var.set(self._slider_value(value))
        self._syncing = False
        self._set_override_style(value)
        if notify:
            self.on_change()

    def set_value(self, value, notify=False):
        self._apply(value, update_slider=True, notify=notify)

    def _on_scale(self, raw):
        if self._syncing:
            return
        value = self._slider_value(raw)
        self._apply(value, update_slider=False, notify=True)

    def _commit(self, event=None):
        try:
            value = float(self.entry_var.get())
        except ValueError:
            self._apply(float(self.var.get()), update_slider=True, notify=False)
            return
        if not math.isfinite(value):
            self._apply(float(self.var.get()), update_slider=True, notify=False)
            return
        self._apply(value, update_slider=True, notify=True)

    def value(self):
        value = float(self.var.get())
        return int(round(value)) if self.integer else value


class PreviewCanvas(tk.Canvas):
    """Small shaded software renderer for the tessellated build123d solid."""

    def __init__(self, parent, **kwargs):
        super().__init__(parent, bg="#f5f7fa", highlightthickness=0, **kwargs)
        self.verts = None
        self.faces = None
        self.message = "Generating preview…"
        self.yaw = 25.0
        self.pitch = 15.0
        self.zoom = 1.0
        self._drag = None
        self.bind("<ButtonPress-1>", self._press)
        self.bind("<B1-Motion>", self._motion)
        self.bind("<ButtonRelease-1>", self._release)
        self.bind("<MouseWheel>", self._wheel)
        self.bind("<Button-4>", self._wheel)
        self.bind("<Button-5>", self._wheel)
        self.bind("<Configure>", lambda e: self._draw())

    def set_mesh(self, verts, faces):
        self.verts = np.asarray(verts, dtype=np.float64)
        self.faces = np.asarray(faces, dtype=np.int32)
        self._draw()

    def set_message(self, message):
        self.message = message
        if self.verts is None:
            self._draw()

    def reset_view(self):
        self.yaw = 25.0
        self.pitch = 15.0
        self.zoom = 1.0
        self._draw()

    def _press(self, event):
        self._drag = (event.x, event.y)

    def _motion(self, event):
        if self._drag is None:
            return
        dx = event.x - self._drag[0]
        dy = event.y - self._drag[1]
        self._drag = (event.x, event.y)
        self.yaw = (self.yaw + dx * 0.6) % 360.0
        self.pitch = min(max(self.pitch + dy * 0.6, -85.0), 85.0)
        self._draw()

    def _release(self, event):
        self._drag = None

    def _wheel(self, event):
        up = getattr(event, "delta", 0) > 0 or getattr(event, "num", None) == 4
        self.zoom = min(max(self.zoom * (1.1 if up else 1 / 1.1), 0.3), 6.0)
        self._draw()

    def _draw(self):
        self.delete("all")
        w, h = self.winfo_width(), self.winfo_height()
        if w < 20 or h < 20:
            return
        if self.verts is None or self.faces is None or not len(self.faces):
            self.create_text(
                w / 2, h / 2, text=self.message,
                fill="#6b7280", font=("TkDefaultFont", 12),
            )
            return

        yaw, pitch = math.radians(self.yaw), math.radians(self.pitch)
        cy, sy = math.cos(yaw), math.sin(yaw)
        cx, sx = math.cos(pitch), math.sin(pitch)
        rz = np.array([[cy, -sy, 0.0], [sy, cy, 0.0], [0.0, 0.0, 1.0]])
        rx = np.array([[1.0, 0.0, 0.0], [0.0, cx, -sx], [0.0, sx, cx]])
        rot = rx @ rz

        points = self.verts @ rot.T
        tri = points[self.faces]  # (M, 3, 3)
        normals = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
        lengths = np.linalg.norm(normals, axis=1)
        valid = lengths > 1e-9
        # Outward winding: faces with normal toward the camera (-Y) are visible.
        visible = valid & (normals[:, 1] < 0.0)
        if not np.any(visible):
            return

        light = np.array([-0.25, -0.78, 0.57])
        light /= np.linalg.norm(light)
        shade = np.zeros(len(tri))
        shade[valid] = np.abs(normals[valid] @ light) / lengths[valid]

        x = tri[:, :, 0]
        z = tri[:, :, 2]
        xmin, xmax = x.min(), x.max()
        zmin, zmax = z.min(), z.max()
        pad = 28
        scale = min(
            max(w - 2 * pad, 1) / max(xmax - xmin, 1e-6),
            max(h - 2 * pad, 1) / max(zmax - zmin, 1e-6),
        ) * self.zoom
        ox = w / 2 - (xmin + xmax) / 2 * scale
        oy = h / 2 + (zmin + zmax) / 2 * scale

        depth = tri[:, :, 1].mean(axis=1)
        order = np.argsort(-depth)
        base = np.array([120.0, 160.0, 235.0])
        for idx in order:
            if not visible[idx]:
                continue
            px = x[idx] * scale + ox
            py = oy - z[idx] * scale
            f = 0.55 + 0.45 * (shade[idx] ** 0.7)
            r, g, b = (int(c * f) for c in base)
            color = f"#{r:02x}{g:02x}{b:02x}"
            self.create_polygon(
                float(px[0]), float(py[0]),
                float(px[1]), float(py[1]),
                float(px[2]), float(py[2]),
                fill=color, outline=color, width=1,
            )


class CageGUI:
    def __init__(self, root, initial=None):
        self.root = root
        self.root.title("Cargo Cage / Bottle Mount — build123d")
        self.root.geometry("1220x820")
        self.root.minsize(980, 650)
        self.root.protocol("WM_DELETE_WINDOW", self._close)

        self.rows = {}
        self.bottom_var = tk.BooleanVar(value=bool((initial or {}).get("bottom", DEFAULTS["bottom"])))
        self.request_id = 0
        self._after_id = None
        self._stop = threading.Event()
        self._pending = None
        self._pending_lock = threading.Lock()
        self._pending_event = threading.Event()
        self.results = queue.Queue()

        self._build_ui(initial or {})
        threading.Thread(target=self._worker, daemon=True).start()
        self.root.after(60, self._poll)
        self.root.after(120, self._request_build)

    def _build_ui(self, initial):
        style = ttk.Style(self.root)
        try:
            style.theme_use("clam")
        except tk.TclError:
            pass
        style.configure("Go.TButton", font=("TkDefaultFont", 10, "bold"))
        style.configure("Override.TEntry", fieldbackground="#fff3c4")

        main = ttk.Frame(self.root, padding=10)
        main.pack(fill="both", expand=True)
        main.columnconfigure(1, weight=1)
        main.rowconfigure(0, weight=1)

        left = ttk.Frame(main)
        left.grid(row=0, column=0, sticky="nsw", padx=(0, 10))
        right = ttk.Frame(main)
        right.grid(row=0, column=1, sticky="nsew")
        right.rowconfigure(0, weight=1)
        right.columnconfigure(0, weight=1)

        notebook = ttk.Notebook(left)
        notebook.pack(fill="x", anchor="n")

        frames = {}
        for tab in TABS:
            frame = ttk.Frame(notebook, padding=(10, 8))
            notebook.add(frame, text=tab)
            frames[tab] = frame

        # bottom shelf toggle in the Main tab
        shelf_row = ttk.Frame(frames["Main"])
        shelf_row.pack(fill="x", pady=(0, 6))
        ttk.Label(shelf_row, text="Bottom shelf", width=21, anchor="w").pack(side="left")
        ttk.Checkbutton(
            shelf_row, text="Add shelf", variable=self.bottom_var,
            command=self._schedule,
        ).pack(side="left")

        for tab, key, label, kind, lo, hi, step, unit in CONTROLS:
            default = initial.get(key, DEFAULTS[key])
            row = ParamRow(
                frames[tab], key, label, kind, lo, hi, step, unit,
                default, self._schedule,
            )
            self.rows[key] = row

        tk.Label(
            left,
            text="Numeric boxes accept values outside slider ranges; "
                 "the model rebuilds whenever the combination is valid.\n"
                 "Wrap % > 0 sets arc coverage directly (50 = semicircle, "
                 "60 = wraps past both sides); Width applies when Wrap is 0.",
            fg="#6b7280", anchor="w", justify="left", wraplength=370,
        ).pack(fill="x", pady=(8, 0))

        buttons = ttk.Frame(left)
        buttons.pack(fill="x", pady=(10, 0))
        ttk.Button(
            buttons, text="Export STEP + STL…", style="Go.TButton",
            command=self.export,
        ).pack(fill="x")
        row_buttons = ttk.Frame(buttons)
        row_buttons.pack(fill="x", pady=(6, 0))
        ttk.Button(row_buttons, text="Reset defaults", command=self.reset).pack(
            side="left", fill="x", expand=True, padx=(0, 3)
        )
        ttk.Button(row_buttons, text="Reset view", command=self._reset_view).pack(
            side="left", fill="x", expand=True, padx=(3, 0)
        )

        self.status = tk.Label(
            left, text="Starting…", justify="left", anchor="w", wraplength=370,
            fg="#374151", padx=2,
        )
        self.status.pack(fill="x", pady=(8, 0))

        self.preview = PreviewCanvas(right)
        self.preview.grid(row=0, column=0, sticky="nsew")
        info = ttk.Frame(right, padding=(8, 4))
        info.grid(row=1, column=0, sticky="ew")
        self.stats = tk.Label(info, text="", anchor="w", fg="#111827")
        self.stats.pack(side="left")
        tk.Label(
            info, text="drag to orbit  ·  wheel to zoom", fg="#6b7280"
        ).pack(side="right")

    def _schedule(self):
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
        self._after_id = self.root.after(250, self._request_build)

    def _collect(self):
        params = {key: row.value() for key, row in self.rows.items()}
        params["bottom"] = int(self.bottom_var.get())
        return params

    def _set_status(self, text, error=False):
        self.status.configure(text=text, fg="#b91c1c" if error else "#374151")

    def _submit(self, request_id, params):
        with self._pending_lock:
            self._pending = (request_id, params)
        self._pending_event.set()

    def _request_build(self):
        self._after_id = None
        params = self._collect()
        self.request_id += 1
        self._set_status("Generating preview…")
        self._submit(self.request_id, params)

    def _worker(self):
        while not self._stop.is_set():
            self._pending_event.wait(timeout=0.2)
            if self._stop.is_set():
                break
            if not self._pending_event.is_set():
                continue
            self._pending_event.clear()
            with self._pending_lock:
                job, self._pending = self._pending, None
            if job is None:
                continue
            request_id, params = job
            try:
                shape = build_cage(**params)
                vertices, faces = shape.tessellate(0.6, 0.35)
                verts = np.array([(v.X, v.Y, v.Z) for v in vertices], dtype=np.float32)
                facets = np.array(faces, dtype=np.int32)
                bb = shape.bounding_box()
                stats = {
                    "bounds": (bb.size.X, bb.size.Y, bb.size.Z),
                    "volume": shape.volume,
                    "tris": len(faces),
                }
                self.results.put(("ok", request_id, verts, facets, stats))
            except Exception as exc:  # shown in the status bar, not a crash
                self.results.put(("error", request_id, str(exc)))

    def _poll(self):
        if self._stop.is_set():
            return
        try:
            while True:
                message = self.results.get_nowait()
                kind, request_id = message[0], message[1]
                if request_id != self.request_id:
                    continue
                if kind == "ok":
                    _, _, verts, facets, stats = message
                    self.preview.set_mesh(verts, facets)
                    bx, by, bz = stats["bounds"]
                    self.stats.configure(
                        text=f"{bx:.1f} × {by:.1f} × {bz:.1f} mm   ·   "
                             f"{stats['volume'] / 1000:.1f} cm³   ·   "
                             f"{stats['tris']} triangles"
                    )
                    self._set_status("Preview updated.")
                else:
                    self._set_status(f"Error: {message[2]}", error=True)
                    self.preview.set_message("Cannot build with these settings")
        except queue.Empty:
            pass
        self.root.after(50, self._poll)

    def reset(self):
        for key, row in self.rows.items():
            row.set_value(DEFAULTS[key])
        self.bottom_var.set(bool(DEFAULTS["bottom"]))
        self._schedule()

    def _reset_view(self):
        self.preview.reset_view()

    def export_to(self, base):
        """Write STEP and STL next to base path and return both paths."""
        base = Path(base).with_suffix("")
        step, stl = base.with_suffix(".step"), base.with_suffix(".stl")
        shape = build_cage(**self._collect())
        if not bd.export_step(shape, step) or not bd.export_stl(shape, stl):
            raise RuntimeError("export failed")
        return step, stl

    def export(self):
        path = filedialog.asksaveasfilename(
            title="Export STEP + STL",
            initialfile="cargo_cage",
            defaultextension=".step",
            filetypes=[("STEP + STL", "*.step *.stl"), ("All files", "*.*")],
        )
        if not path:
            return
        self._set_status(f"Building and exporting to {Path(path).with_suffix('')}…")
        self.root.update_idletasks()
        try:
            step, stl = self.export_to(path)
        except Exception as exc:
            messagebox.showerror("Export failed", str(exc), parent=self.root)
            self._set_status(f"Export failed: {exc}", error=True)
            return
        self._set_status(f"Saved {step.name} and {stl.name}")

    def _close(self):
        self._stop.set()
        self._pending_event.set()
        self.root.destroy()


def main(initial=None):
    try:
        root = tk.Tk()
    except tk.TclError as exc:
        raise SystemExit(
            f"Cannot open the GUI ({exc}).\n"
            "Use the CLI instead: python src/cargo_cage.py --help"
        ) from exc
    CageGUI(root, initial=initial)
    root.mainloop()


if __name__ == "__main__":
    main()
