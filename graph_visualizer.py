#!/usr/bin/env python3
"""
Neo4j-style Interactive Graph Visualizer
-----------------------------------------
Features:
  • Dark themed canvas inspired by Neo4j Desktop
  • Force-directed physics layout (repulsion + spring attraction)
  • Drag nodes, pan canvas, scroll-to-zoom
  • Add / delete nodes  (toolbar or right-click context menu)
  • Add / delete edges  (click-to-connect mode)
  • Node labels & custom colors (via color picker)
  • Edge labels
  • Highlight neighbors on hover
  • Export graph to JSON / Import from JSON
  • Save canvas as PNG (requires Pillow)
  • Mini-map overview
  • Keyboard shortcuts
"""

import tkinter as tk
from tkinter import ttk, simpledialog, colorchooser, filedialog, messagebox
import math, json, random, time, colorsys, os

# Optional: Pillow enables high-quality PNG export.
# Install with: pip install Pillow
try:
    from PIL import Image, ImageDraw, ImageFont
    PIL_AVAILABLE = True
except ImportError:
    PIL_AVAILABLE = False

# ──────────────────────────────────────────────
# Theme constants  (Neo4j-like dark palette)
# ──────────────────────────────────────────────
BG          = "#1a1a2e"
CANVAS_BG   = "#0f0f1a"
PANEL_BG    = "#16213e"
ACCENT      = "#0f3460"
BTN_BG      = "#1a1a3e"
BTN_FG      = "#e0e0ff"
EDGE_COLOR  = "#4a4a8a"
EDGE_HOVER  = "#8888ff"
SELECTED_C  = "#ffdd57"
LABEL_FG    = "#e0e0ff"
GRID_COLOR  = "#1e1e2e"
MINIMAP_BG  = "#0a0a14"

NODE_PALETTES = [
    "#4e79d4","#e05c5c","#5cba6e","#e0a030",
    "#9b59b6","#1abc9c","#e74c3c","#3498db",
]

# ──────────────────────────────────────────────
# Data model
# ──────────────────────────────────────────────
class Node:
    _id = 0
    def __init__(self, x, y, label="", color=None):
        Node._id += 1
        self.id     = Node._id
        self.x      = x
        self.y      = y
        self.vx     = random.uniform(-1, 1)
        self.vy     = random.uniform(-1, 1)
        self.label  = label or f"Node {self.id}"
        self.color  = color or random.choice(NODE_PALETTES)
        self.radius = 28
        self.pinned = False
        self.tags   = []

class Edge:
    _id = 0
    def __init__(self, src: Node, dst: Node, label=""):
        Edge._id += 1
        self.id    = Edge._id
        self.src   = src
        self.dst   = dst
        self.label = label

# ──────────────────────────────────────────────
# Force-directed physics
# ──────────────────────────────────────────────
class Physics:
    REPULSION  = 8000
    SPRING_K   = 0.04
    REST_LEN   = 160
    DAMPING    = 0.85
    MIN_ENERGY = 0.3

    def step(self, nodes, edges):
        if not nodes:
            return
        for n in nodes:
            n.fx = 0.0
            n.fy = 0.0

        # Repulsion (Barnes-Hut approximation skipped; N is small)
        node_list = list(nodes)
        for i, a in enumerate(node_list):
            for b in node_list[i+1:]:
                dx = a.x - b.x or 0.01
                dy = a.y - b.y or 0.01
                d2 = dx*dx + dy*dy
                d  = math.sqrt(d2) + 0.1
                f  = self.REPULSION / d2
                fx, fy = f*dx/d, f*dy/d
                a.fx += fx; a.fy += fy
                b.fx -= fx; b.fy -= fy

        # Spring attraction along edges
        for e in edges:
            dx = e.dst.x - e.src.x
            dy = e.dst.y - e.src.y
            d  = math.sqrt(dx*dx + dy*dy) or 0.01
            f  = self.SPRING_K * (d - self.REST_LEN)
            fx, fy = f*dx/d, f*dy/d
            e.src.fx += fx; e.src.fy += fy
            e.dst.fx -= fx; e.dst.fy -= fy

        # Integrate
        for n in nodes:
            if n.pinned:
                continue
            n.vx = (n.vx + n.fx) * self.DAMPING
            n.vy = (n.vy + n.fy) * self.DAMPING
            n.x += n.vx
            n.y += n.vy

# ──────────────────────────────────────────────
# Main Application
# ──────────────────────────────────────────────
class GraphApp(tk.Tk):
    def __init__(self):
        super().__init__()
        self.title("Graph Visualizer  —  Neo4j Style")
        self.configure(bg=BG)
        self.geometry("1280x800")
        self.minsize(900, 600)

        self.nodes       = {}           # id → Node
        self.edges       = {}           # id → Edge
        self.physics     = Physics()
        self.running     = True         # physics loop active
        self.sim_active  = True

        # Canvas transform
        self.offset_x    = 0.0
        self.offset_y    = 0.0
        self.scale       = 1.0

        # Interaction state
        self.drag_node   = None
        self.drag_start  = None
        self.pan_start   = None
        self.hovered     = None
        self.selected    = set()
        self.connect_src = None         # edge-drawing mode
        self.mode        = "select"     # select | connect | delete

        self._build_ui()
        self._load_sample()
        self._run_physics()

    # ─────────────── UI construction ──────────────
    def _build_ui(self):
        # ── Top toolbar ──
        tb = tk.Frame(self, bg=PANEL_BG, pady=4)
        tb.pack(side=tk.TOP, fill=tk.X)

        def tbtn(text, cmd, tooltip="", **kw):
            b = tk.Button(tb, text=text, command=cmd,
                          bg=BTN_BG, fg=BTN_FG, relief=tk.FLAT,
                          activebackground=ACCENT, activeforeground="white",
                          bd=0, padx=10, pady=4, cursor="hand2", **kw)
            b.pack(side=tk.LEFT, padx=2)
            return b

        tbtn("➕ Add Node",   self._add_node_dialog)
        tbtn("🔗 Connect",    self._toggle_connect_mode)
        tbtn("🗑 Delete",     self._toggle_delete_mode)
        tbtn("📐 Layout",    self._auto_layout)
        tbtn("⏸ Pause",      self._toggle_sim)
        tbtn("🔍 Fit",        self._fit_view)
        tk.Frame(tb, bg=PANEL_BG, width=20).pack(side=tk.LEFT)
        tbtn("📂 Import",     self._import_json)
        tbtn("💾 Export",     self._export_json)
        tbtn("🖼 Save PNG",   self._export_png)

        # Mode indicator
        self.mode_var = tk.StringVar(value="Mode: SELECT")
        tk.Label(tb, textvariable=self.mode_var,
                 bg=PANEL_BG, fg="#aaaadd", font=("Helvetica", 10)).pack(side=tk.RIGHT, padx=12)

        # ── Main area: canvas + side panel ──
        main = tk.Frame(self, bg=BG)
        main.pack(fill=tk.BOTH, expand=True)

        # Canvas
        self.canvas = tk.Canvas(main, bg=CANVAS_BG,
                                highlightthickness=0, cursor="crosshair")
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        # Side panel
        side = tk.Frame(main, bg=PANEL_BG, width=220)
        side.pack(side=tk.RIGHT, fill=tk.Y)
        side.pack_propagate(False)
        self._build_side_panel(side)

        # Status bar
        self.status_var = tk.StringVar(value="Ready  |  Scroll to zoom  |  Drag to pan")
        sb = tk.Label(self, textvariable=self.status_var,
                      bg=PANEL_BG, fg="#6666aa", anchor=tk.W, padx=8)
        sb.pack(side=tk.BOTTOM, fill=tk.X)

        # Canvas bindings
        c = self.canvas
        c.bind("<ButtonPress-1>",   self._on_lclick)
        c.bind("<B1-Motion>",       self._on_ldrag)
        c.bind("<ButtonRelease-1>", self._on_lrelease)
        c.bind("<ButtonPress-2>",   self._on_pan_start)
        c.bind("<B2-Motion>",       self._on_pan)
        c.bind("<ButtonPress-3>",   self._on_rclick)
        c.bind("<MouseWheel>",      self._on_scroll)
        c.bind("<Button-4>",        self._on_scroll)
        c.bind("<Button-5>",        self._on_scroll)
        c.bind("<Motion>",          self._on_motion)
        c.bind("<Configure>",       lambda e: self._draw())

        # Keyboard
        self.bind("<Escape>",       lambda e: self._set_mode("select"))
        self.bind("<Delete>",       lambda e: self._delete_selected())
        self.bind("<BackSpace>",    lambda e: self._delete_selected())
        self.bind("<Control-a>",    lambda e: self._select_all())
        self.bind("<space>",        lambda e: self._toggle_sim())
        self.bind("<f>",            lambda e: self._fit_view())

    def _build_side_panel(self, parent):
        tk.Label(parent, text="GRAPH EXPLORER", bg=PANEL_BG,
                 fg="#8888cc", font=("Helvetica", 9, "bold"),
                 pady=8).pack(fill=tk.X)

        # Stats
        self.stats_var = tk.StringVar()
        tk.Label(parent, textvariable=self.stats_var,
                 bg=PANEL_BG, fg=LABEL_FG, justify=tk.LEFT,
                 font=("Courier", 9), padx=8).pack(anchor=tk.W)

        ttk.Separator(parent, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=6)

        # Properties pane
        tk.Label(parent, text="PROPERTIES", bg=PANEL_BG,
                 fg="#8888cc", font=("Helvetica", 9, "bold"),
                 padx=8).pack(anchor=tk.W)

        self.prop_frame = tk.Frame(parent, bg=PANEL_BG)
        self.prop_frame.pack(fill=tk.X, padx=8, pady=4)
        self._show_props(None)

        ttk.Separator(parent, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=6)

        # Mini-map
        tk.Label(parent, text="OVERVIEW", bg=PANEL_BG,
                 fg="#8888cc", font=("Helvetica", 9, "bold"),
                 padx=8).pack(anchor=tk.W)
        self.minimap = tk.Canvas(parent, bg=MINIMAP_BG,
                                 width=204, height=140,
                                 highlightthickness=1,
                                 highlightbackground="#333366")
        self.minimap.pack(padx=8, pady=4)

        ttk.Separator(parent, orient=tk.HORIZONTAL).pack(fill=tk.X, pady=6)

        # Physics controls
        tk.Label(parent, text="PHYSICS", bg=PANEL_BG,
                 fg="#8888cc", font=("Helvetica", 9, "bold"),
                 padx=8).pack(anchor=tk.W)

        def slider(label, attr, mn, mx, val):
            tk.Label(parent, text=label, bg=PANEL_BG, fg=LABEL_FG,
                     font=("Helvetica", 8), padx=8).pack(anchor=tk.W)
            s = tk.Scale(parent, from_=mn, to=mx, orient=tk.HORIZONTAL,
                         bg=PANEL_BG, fg=LABEL_FG, troughcolor=ACCENT,
                         highlightthickness=0, bd=0, length=200)
            s.set(val)
            s.pack(padx=8)
            def _upd(v, a=attr): setattr(self.physics, a, float(v))
            s.config(command=_upd)

        slider("Repulsion",  "REPULSION",  500,  20000, 8000)
        slider("Spring k",   "SPRING_K",   1,    100,   4)     # stored ×0.01
        # patch: SPRING_K slider goes 1-100, divide by 100 in setter
        # Rebuild correctly:
        for w in parent.winfo_children()[-2:]:
            w.destroy()
        tk.Label(parent, text="Repulsion", bg=PANEL_BG, fg=LABEL_FG,
                 font=("Helvetica", 8), padx=8).pack(anchor=tk.W)
        s1 = tk.Scale(parent, from_=500, to=20000, orient=tk.HORIZONTAL,
                      bg=PANEL_BG, fg=LABEL_FG, troughcolor=ACCENT,
                      highlightthickness=0, bd=0, length=200)
        s1.set(8000); s1.pack(padx=8)
        s1.config(command=lambda v: setattr(self.physics, "REPULSION", float(v)))

        tk.Label(parent, text="Spring Strength", bg=PANEL_BG, fg=LABEL_FG,
                 font=("Helvetica", 8), padx=8).pack(anchor=tk.W)
        s2 = tk.Scale(parent, from_=1, to=100, orient=tk.HORIZONTAL,
                      bg=PANEL_BG, fg=LABEL_FG, troughcolor=ACCENT,
                      highlightthickness=0, bd=0, length=200)
        s2.set(4); s2.pack(padx=8)
        s2.config(command=lambda v: setattr(self.physics, "SPRING_K", float(v)/100))

    # ─────────────── Sample data ──────────────
    def _load_sample(self):
        # Mirrors the Mermaid flowchart:
        #   A[Christmas] -->|Get money| B(Go shopping)
        #   B --> C{Let me think}
        #   C -->|One|   D[Laptop]
        #   C -->|Two|   E[iPhone]
        #   C -->|Three| F[Car]
        #
        #  Layout (top-down):
        #            Christmas          ← row 0  (green  — starting event)
        #            Go shopping        ← row 1  (blue   — action)
        #            Let me think       ← row 2  (amber  — decision diamond)
        #     Laptop   iPhone   Car     ← row 3  (purple — outcomes)

        positions = [
            ( 450,  80, "Christmas",    "#5cba6e"),   # A  – [rect]   green
            ( 450, 220, "Go shopping",  "#4e79d4"),   # B  – (round)  blue
            ( 450, 360, "Let me think", "#e0a030"),   # C  – {diamond}amber
            ( 200, 500, "Laptop",       "#9b59b6"),   # D  – [rect]   purple
            ( 450, 500, "iPhone",       "#9b59b6"),   # E  – [rect]   purple
            ( 700, 500, "Car",          "#9b59b6"),   # F  – [rect]   purple
        ]
        nmap = {}
        for x, y, lbl, col in positions:
            n = Node(x, y, lbl, col)
            self.nodes[n.id] = n
            nmap[lbl] = n

        edge_defs = [
            ("Christmas",    "Go shopping",  "Get money"),
            ("Go shopping",  "Let me think", ""),
            ("Let me think", "Laptop",       "One"),
            ("Let me think", "iPhone",       "Two"),
            ("Let me think", "Car",          "Three"),
        ]
        for s, d, lbl in edge_defs:
            e = Edge(nmap[s], nmap[d], lbl)
            self.edges[e.id] = e

    # ─────────────── Coordinate helpers ──────────────
    def _w2c(self, wx, wy):          # world → canvas
        cx = wx * self.scale + self.offset_x
        cy = wy * self.scale + self.offset_y
        return cx, cy

    def _c2w(self, cx, cy):          # canvas → world
        wx = (cx - self.offset_x) / self.scale
        wy = (cy - self.offset_y) / self.scale
        return wx, wy

    def _node_at(self, cx, cy):
        wx, wy = self._c2w(cx, cy)
        for n in self.nodes.values():
            if math.hypot(n.x - wx, n.y - wy) <= n.radius:
                return n
        return None

    # ─────────────── Drawing ──────────────
    def _draw(self):
        c = self.canvas
        c.delete("all")
        W = c.winfo_width()
        H = c.winfo_height()

        # Grid
        step  = max(20, int(60 * self.scale))
        ox    = self.offset_x % step
        oy    = self.offset_y % step
        for x in range(int(ox), W, step):
            c.create_line(x, 0, x, H, fill=GRID_COLOR, width=1)
        for y in range(int(oy), H, step):
            c.create_line(0, y, W, y, fill=GRID_COLOR, width=1)

        # Edges
        for e in self.edges.values():
            self._draw_edge(c, e)

        # Nodes
        for n in self.nodes.values():
            self._draw_node(c, n)

        # Mini-map
        self._draw_minimap()

        # Stats
        self.stats_var.set(
            f"Nodes : {len(self.nodes)}\n"
            f"Edges : {len(self.edges)}\n"
            f"Zoom  : {self.scale:.2f}×\n"
            f"Sim   : {'▶ running' if self.sim_active else '⏸ paused'}"
        )

    def _draw_edge(self, c, e):
        sx, sy = self._w2c(e.src.x, e.src.y)
        dx, dy = self._w2c(e.dst.x, e.dst.y)

        # Arrow direction clipped to node radius
        dx_v = dx - sx; dy_v = dy - sy
        length = math.hypot(dx_v, dy_v) or 1
        ux, uy = dx_v/length, dy_v/length
        r = e.dst.radius * self.scale
        ex = dx - ux*r; ey = dy - uy*r     # end point on edge of circle

        hover = (e.src is self.hovered or e.dst is self.hovered)
        col   = EDGE_HOVER if hover else EDGE_COLOR
        width = 2.5 if hover else 1.5

        c.create_line(sx, sy, ex, ey, fill=col, width=width,
                      arrow=tk.LAST, arrowshape=(10*self.scale, 12*self.scale, 4*self.scale),
                      smooth=True, tags="edge")

        # Edge label (mid-point)
        if e.label and self.scale > 0.5:
            mx = (sx + ex) / 2
            my = (sy + ey) / 2
            c.create_text(mx, my-8, text=e.label,
                          fill="#7777bb", font=("Helvetica", max(7, int(8*self.scale))),
                          tags="elabel")

    def _draw_node(self, c, n):
        cx, cy   = self._w2c(n.x, n.y)
        r        = n.radius * self.scale
        selected = n.id in self.selected
        hovered  = (n is self.hovered)
        col      = n.color

        # Glow for hover / selected
        if selected:
            for glow in range(3, 0, -1):
                alpha_col = self._lighten(col, 0.3)
                c.create_oval(cx-r-glow*4, cy-r-glow*4,
                              cx+r+glow*4, cy+r+glow*4,
                              outline=alpha_col, width=2, fill="")
            outline, ow = SELECTED_C, 3
        elif hovered:
            outline, ow = self._lighten(col, 0.5), 2
        else:
            outline, ow = self._darken(col, 0.3), 1

        c.create_oval(cx-r, cy-r, cx+r, cy+r,
                      fill=col, outline=outline, width=ow, tags=f"node_{n.id}")

        # Pinned indicator
        if n.pinned:
            c.create_text(cx, cy-r-8, text="📌",
                          font=("Helvetica", int(10*self.scale)), fill="white")

        # Label
        if self.scale > 0.3:
            font_size = max(7, int(10 * self.scale))
            c.create_text(cx, cy,
                          text=n.label, fill="white",
                          font=("Helvetica", font_size, "bold"),
                          width=r*2, tags=f"label_{n.id}")

    def _draw_minimap(self):
        m = self.minimap
        m.delete("all")
        if not self.nodes:
            return
        mw, mh = 204, 140
        xs = [n.x for n in self.nodes.values()]
        ys = [n.y for n in self.nodes.values()]
        minx, maxx = min(xs)-50, max(xs)+50
        miny, maxy = min(ys)-50, max(ys)+50
        rw = maxx-minx or 1; rh = maxy-miny or 1
        sx = mw/rw; sy = mh/rh; s = min(sx,sy)*0.9
        ox = (mw - rw*s)/2; oy = (mh - rh*s)/2

        for e in self.edges.values():
            x1 = (e.src.x-minx)*s+ox; y1 = (e.src.y-miny)*s+oy
            x2 = (e.dst.x-minx)*s+ox; y2 = (e.dst.y-miny)*s+oy
            m.create_line(x1,y1,x2,y2, fill="#333366", width=1)

        for n in self.nodes.values():
            nx = (n.x-minx)*s+ox; ny = (n.y-miny)*s+oy
            r  = max(3, n.radius*s)
            m.create_oval(nx-r,ny-r,nx+r,ny+r, fill=n.color, outline="")

        # Viewport rect
        cw = self.canvas.winfo_width() or 800
        ch = self.canvas.winfo_height() or 600
        vx1,vy1 = self._c2w(0,0); vx2,vy2 = self._c2w(cw,ch)
        rx1=(vx1-minx)*s+ox; ry1=(vy1-miny)*s+oy
        rx2=(vx2-minx)*s+ox; ry2=(vy2-miny)*s+oy
        m.create_rectangle(rx1,ry1,rx2,ry2, outline="#aaaaff", width=1)

    # ─────────────── Color helpers ──────────────
    @staticmethod
    def _adjust(hex_col, factor):
        hex_col = hex_col.lstrip("#")
        r,g,b = (int(hex_col[i:i+2],16)/255 for i in (0,2,4))
        h,s,v = colorsys.rgb_to_hsv(r,g,b)
        v = min(1.0, max(0.0, v * factor))
        r2,g2,b2 = colorsys.hsv_to_rgb(h,s,v)
        return "#{:02x}{:02x}{:02x}".format(int(r2*255),int(g2*255),int(b2*255))

    def _lighten(self, c, a): return self._adjust(c, 1+a)
    def _darken(self, c, a):  return self._adjust(c, 1-a)

    # ─────────────── Event handlers ──────────────
    def _on_lclick(self, ev):
        n = self._node_at(ev.x, ev.y)

        if self.mode == "connect":
            if n:
                if self.connect_src is None:
                    self.connect_src = n
                    self.status_var.set(f"Connect: click destination node  (Esc to cancel)")
                    self.selected = {n.id}
                else:
                    if n is not self.connect_src:
                        lbl = simpledialog.askstring("Edge Label", "Relationship type:",
                                                     initialvalue="RELATES_TO", parent=self)
                        e = Edge(self.connect_src, n, lbl or "")
                        self.edges[e.id] = e
                    self.connect_src = None
                    self.status_var.set("Connect: click source node")
            return

        if self.mode == "delete":
            if n:
                self._delete_node(n)
            else:
                # Check edge proximity
                self._delete_edge_at(ev.x, ev.y)
            return

        # SELECT mode
        if n:
            if ev.state & 0x0001:           # Shift-click → multi-select
                self.selected ^= {n.id}
            else:
                self.selected = {n.id}
            self.drag_node  = n
            self.drag_start = (ev.x, ev.y)
            self._show_props(n)
        else:
            self.selected.clear()
            self.drag_node  = None
            self.pan_start  = (ev.x, ev.y, self.offset_x, self.offset_y)
            self._show_props(None)

    def _on_ldrag(self, ev):
        if self.drag_node:
            if self.drag_start:
                dx = (ev.x - self.drag_start[0]) / self.scale
                dy = (ev.y - self.drag_start[1]) / self.scale
                self.drag_node.x += dx
                self.drag_node.y += dy
                self.drag_node.pinned = True
                self.drag_start = (ev.x, ev.y)
            self._draw()
        elif self.pan_start:
            px, py, ox, oy = self.pan_start
            self.offset_x = ox + (ev.x - px)
            self.offset_y = oy + (ev.y - py)
            self._draw()

    def _on_lrelease(self, ev):
        self.drag_node  = None
        self.drag_start = None
        self.pan_start  = None

    def _on_pan_start(self, ev):
        self.pan_start = (ev.x, ev.y, self.offset_x, self.offset_y)

    def _on_pan(self, ev):
        if self.pan_start:
            px, py, ox, oy = self.pan_start
            self.offset_x = ox + (ev.x - px)
            self.offset_y = oy + (ev.y - py)
            self._draw()

    def _on_rclick(self, ev):
        n = self._node_at(ev.x, ev.y)
        menu = tk.Menu(self, tearoff=0, bg=PANEL_BG, fg=BTN_FG,
                       activebackground=ACCENT)
        if n:
            menu.add_command(label=f"✏  Rename '{n.label}'",
                             command=lambda: self._rename_node(n))
            menu.add_command(label="🎨 Change Color",
                             command=lambda: self._recolor_node(n))
            menu.add_command(label="📌 Toggle Pin",
                             command=lambda: self._toggle_pin(n))
            menu.add_separator()
            menu.add_command(label="🗑 Delete Node",
                             command=lambda: self._delete_node(n))
        else:
            wx, wy = self._c2w(ev.x, ev.y)
            menu.add_command(label="➕ Add Node Here",
                             command=lambda: self._add_node_at(wx, wy))
            menu.add_separator()
            menu.add_command(label="🔍 Fit View",   command=self._fit_view)
            menu.add_command(label="📐 Auto Layout", command=self._auto_layout)
        menu.tk_popup(ev.x_root, ev.y_root)

    def _on_scroll(self, ev):
        delta = 0
        if ev.num == 4:   delta =  1
        elif ev.num == 5: delta = -1
        else:             delta =  1 if ev.delta > 0 else -1
        factor = 1.1 ** delta
        # Zoom toward cursor
        wx, wy = self._c2w(ev.x, ev.y)
        self.scale = max(0.1, min(5.0, self.scale * factor))
        self.offset_x = ev.x - wx * self.scale
        self.offset_y = ev.y - wy * self.scale
        self._draw()

    def _on_motion(self, ev):
        prev = self.hovered
        self.hovered = self._node_at(ev.x, ev.y)
        if self.hovered != prev:
            if self.hovered:
                n = self.hovered
                nb_in  = sum(1 for e in self.edges.values() if e.dst is n)
                nb_out = sum(1 for e in self.edges.values() if e.src is n)
                self.status_var.set(
                    f"{n.label}  |  in: {nb_in}  out: {nb_out}  |  "
                    f"({n.x:.0f}, {n.y:.0f})")
            else:
                mode_hints = {
                    "select":  "Left-drag to pan  |  Scroll to zoom  |  Shift+click multi-select",
                    "connect": "Click source node, then destination",
                    "delete":  "Click node or edge to delete",
                }
                self.status_var.set(mode_hints.get(self.mode, ""))
            self._draw()

    # ─────────────── Node / Edge actions ──────────────
    def _add_node_dialog(self):
        cw = self.canvas.winfo_width()  / 2
        ch = self.canvas.winfo_height() / 2
        wx, wy = self._c2w(cw, ch)
        self._add_node_at(wx + random.uniform(-40,40), wy + random.uniform(-40,40))

    def _add_node_at(self, wx, wy):
        lbl = simpledialog.askstring("New Node", "Node label:", parent=self)
        if lbl is None:
            return
        n = Node(wx, wy, lbl)
        self.nodes[n.id] = n
        self.selected = {n.id}
        self._show_props(n)
        self._draw()

    def _rename_node(self, n):
        lbl = simpledialog.askstring("Rename", "New label:", initialvalue=n.label, parent=self)
        if lbl:
            n.label = lbl
            self._show_props(n)
            self._draw()

    def _recolor_node(self, n):
        color = colorchooser.askcolor(color=n.color, parent=self)[1]
        if color:
            n.color = color
            self._draw()

    def _toggle_pin(self, n):
        n.pinned = not n.pinned
        self._draw()

    def _delete_node(self, n):
        # Remove connected edges
        dead = [eid for eid, e in self.edges.items()
                if e.src is n or e.dst is n]
        for eid in dead:
            del self.edges[eid]
        del self.nodes[n.id]
        self.selected.discard(n.id)
        self._show_props(None)
        self._draw()

    def _delete_edge_at(self, cx, cy, threshold=8):
        wx, wy = self._c2w(cx, cy)
        best, best_d = None, threshold
        for eid, e in self.edges.items():
            d = self._pt_seg_dist(wx, wy, e.src.x, e.src.y, e.dst.x, e.dst.y)
            if d < best_d:
                best_d = d; best = eid
        if best:
            del self.edges[best]
            self._draw()

    @staticmethod
    def _pt_seg_dist(px, py, ax, ay, bx, by):
        dx, dy = bx-ax, by-ay
        if dx==0 and dy==0:
            return math.hypot(px-ax, py-ay)
        t = ((px-ax)*dx + (py-ay)*dy) / (dx*dx + dy*dy)
        t = max(0, min(1, t))
        return math.hypot(px - (ax+t*dx), py - (ay+t*dy))

    def _delete_selected(self):
        for nid in list(self.selected):
            if nid in self.nodes:
                self._delete_node(self.nodes[nid])
        self.selected.clear()

    def _select_all(self):
        self.selected = set(self.nodes.keys())
        self._draw()

    # ─────────────── Mode helpers ──────────────
    def _set_mode(self, m):
        self.mode        = m
        self.connect_src = None
        hints = {
            "select":  "Mode: SELECT  (Esc to reset)",
            "connect": "Mode: CONNECT  —  click source node",
            "delete":  "Mode: DELETE  —  click node or edge",
        }
        self.mode_var.set(hints.get(m, m))
        cursor = {"select":"crosshair","connect":"crosshair","delete":"X_cursor"}
        self.canvas.config(cursor=cursor.get(m,"crosshair"))

    def _toggle_connect_mode(self):
        self._set_mode("select" if self.mode=="connect" else "connect")

    def _toggle_delete_mode(self):
        self._set_mode("select" if self.mode=="delete" else "delete")

    # ─────────────── Layout & View ──────────────
    def _auto_layout(self):
        if not self.nodes:
            return
        n = len(self.nodes)
        r = 200 + n * 20
        for i, node in enumerate(self.nodes.values()):
            angle  = 2 * math.pi * i / n
            node.x = math.cos(angle) * r
            node.y = math.sin(angle) * r
            node.pinned = False
        self._fit_view()

    def _fit_view(self):
        if not self.nodes:
            return
        cw = self.canvas.winfo_width()  or 800
        ch = self.canvas.winfo_height() or 600
        xs = [n.x for n in self.nodes.values()]
        ys = [n.y for n in self.nodes.values()]
        minx, maxx = min(xs)-60, max(xs)+60
        miny, maxy = min(ys)-60, max(ys)+60
        rw = maxx-minx or 1; rh = maxy-miny or 1
        self.scale    = min(cw/rw, ch/rh, 2.0) * 0.9
        self.offset_x = (cw - rw*self.scale)/2 - minx*self.scale
        self.offset_y = (ch - rh*self.scale)/2 - miny*self.scale
        self._draw()

    def _toggle_sim(self):
        self.sim_active = not self.sim_active

    # ─────────────── Properties panel ──────────────
    def _show_props(self, node):
        for w in self.prop_frame.winfo_children():
            w.destroy()
        if node is None:
            tk.Label(self.prop_frame, text="(no selection)",
                     bg=PANEL_BG, fg="#555588",
                     font=("Helvetica", 9)).pack(anchor=tk.W)
            return

        def row(k, v):
            f = tk.Frame(self.prop_frame, bg=PANEL_BG)
            f.pack(fill=tk.X, pady=1)
            tk.Label(f, text=k+":", bg=PANEL_BG, fg="#8888cc",
                     font=("Helvetica", 8), width=8, anchor=tk.E).pack(side=tk.LEFT)
            tk.Label(f, text=str(v), bg=PANEL_BG, fg=LABEL_FG,
                     font=("Helvetica", 9)).pack(side=tk.LEFT, padx=4)

        row("ID",    node.id)
        row("Label", node.label)
        row("X",     f"{node.x:.0f}")
        row("Y",     f"{node.y:.0f}")
        row("Color", node.color)
        row("Pinned", "Yes" if node.pinned else "No")

        nb_in  = sum(1 for e in self.edges.values() if e.dst is node)
        nb_out = sum(1 for e in self.edges.values() if e.src is node)
        row("In",  nb_in)
        row("Out", nb_out)

        # Inline color swatch
        sw = tk.Label(self.prop_frame, bg=node.color, width=6, height=1)
        sw.pack(anchor=tk.W, padx=4, pady=2)

    # ─────────────── Import / Export ──────────────
    def _export_json(self):
        path = filedialog.asksaveasfilename(
            defaultextension=".json",
            filetypes=[("JSON","*.json"),("All","*.*")],
            title="Export Graph")
        if not path:
            return
        data = {
            "nodes": [{"id":n.id,"x":n.x,"y":n.y,
                        "label":n.label,"color":n.color} for n in self.nodes.values()],
            "edges": [{"id":e.id,"src":e.src.id,"dst":e.dst.id,
                        "label":e.label} for e in self.edges.values()],
        }
        with open(path,"w") as f:
            json.dump(data, f, indent=2)
        messagebox.showinfo("Export", f"Graph saved to:\n{path}")

    def _import_json(self):
        path = filedialog.askopenfilename(
            filetypes=[("JSON","*.json"),("All","*.*")],
            title="Import Graph")
        if not path:
            return
        try:
            with open(path) as f:
                data = json.load(f)
            self.nodes.clear(); self.edges.clear()
            id_map = {}
            for nd in data["nodes"]:
                n = Node(nd["x"], nd["y"], nd["label"], nd["color"])
                n.id = nd["id"]
                self.nodes[n.id] = n
                id_map[n.id] = n
                Node._id = max(Node._id, n.id)
            for ed in data["edges"]:
                e = Edge(id_map[ed["src"]], id_map[ed["dst"]], ed.get("label",""))
                e.id = ed["id"]
                self.edges[e.id] = e
                Edge._id = max(Edge._id, e.id)
            self._fit_view()
        except Exception as ex:
            messagebox.showerror("Import Error", str(ex))

    # ─────────────── PNG Export ──────────────
    def _export_png(self):
        """Render the full graph to a PNG file.

        Strategy (in order of preference):
          1. Pillow ImageGrab — captures the live canvas pixel-perfect
             (works on macOS & Windows; Linux needs python3-xlib).
          2. Pillow re-render — redraws every node/edge via ImageDraw
             onto an off-screen image (cross-platform, no screen grab).
          3. No Pillow — prompt the user to install it.
        """
        if not PIL_AVAILABLE:
            messagebox.showwarning(
                "Pillow not installed",
                "PNG export requires Pillow.\n\n"
                "Install it with:\n  pip install Pillow\n\n"
                "Then restart the app.")
            return

        path = filedialog.asksaveasfilename(
            defaultextension=".png",
            filetypes=[("PNG Image", "*.png"), ("All Files", "*.*")],
            title="Save Graph as PNG",
            initialfile="graph.png")
        if not path:
            return

        # Pause physics so the frame is stable during export
        was_running = self.sim_active
        self.sim_active = False
        self._draw()
        self.update_idletasks()

        try:
            # ── Method 1: ImageGrab (pixel-perfect screen capture) ──
            try:
                from PIL import ImageGrab
                self.canvas.update_idletasks()
                x = self.canvas.winfo_rootx()
                y = self.canvas.winfo_rooty()
                w = self.canvas.winfo_width()
                h = self.canvas.winfo_height()
                img = ImageGrab.grab(bbox=(x, y, x + w, y + h))
                img.save(path, "PNG")
                self._png_success(path)
                return
            except Exception:
                pass   # fall through to re-render

            # ── Method 2: Off-screen Pillow re-render ──────────────
            self._render_to_png(path)
            self._png_success(path)

        except Exception as ex:
            messagebox.showerror("PNG Export Error", str(ex))
        finally:
            self.sim_active = was_running

    def _render_to_png(self, path: str, padding: int = 60, scale: float = 2.0):
        """Re-draw the graph into a Pillow Image and save as PNG.

        Uses its own coordinate transform so the export is independent
        of the current pan/zoom — it always fits the whole graph.
        """
        from PIL import Image, ImageDraw

        if not self.nodes:
            raise ValueError("No nodes to export.")

        # Compute bounding box in world space
        xs = [n.x for n in self.nodes.values()]
        ys = [n.y for n in self.nodes.values()]
        minx, maxx = min(xs), max(xs)
        miny, maxy = min(ys), max(ys)

        # Canvas size (at 2× for retina-quality)
        world_w = (maxx - minx) or 200
        world_h = (maxy - miny) or 200
        img_w = int((world_w + padding * 2) * scale)
        img_h = int((world_h + padding * 2) * scale)

        def w2i(wx, wy):
            """World → image pixel coords."""
            ix = (wx - minx + padding) * scale
            iy = (wy - miny + padding) * scale
            return ix, iy

        img = Image.new("RGB", (img_w, img_h), color=CANVAS_BG)
        draw = ImageDraw.Draw(img)

        # ── Grid ──────────────────────────────────────────────────
        grid_step = int(60 * scale)
        for gx in range(0, img_w, grid_step):
            draw.line([(gx, 0), (gx, img_h)], fill=GRID_COLOR, width=1)
        for gy in range(0, img_h, grid_step):
            draw.line([(0, gy), (img_w, gy)], fill=GRID_COLOR, width=1)

        # ── Edges ─────────────────────────────────────────────────
        for e in self.edges.values():
            sx, sy = w2i(e.src.x, e.src.y)
            dx, dy = w2i(e.dst.x, e.dst.y)

            # Shorten line to destination node rim
            length = math.hypot(dx - sx, dy - sy) or 1
            ux, uy = (dx - sx) / length, (dy - sy) / length
            r = e.dst.radius * scale
            ex_end = dx - ux * r
            ey_end = dy - uy * r

            draw.line([(sx, sy), (ex_end, ey_end)],
                      fill=EDGE_COLOR, width=max(1, int(2 * scale)))

            # Arrow head
            arrow_len  = 10 * scale
            arrow_half = 4  * scale
            # perpendicular
            px, py = -uy, ux
            tip   = (ex_end, ey_end)
            base1 = (ex_end - ux * arrow_len + px * arrow_half,
                     ey_end - uy * arrow_len + py * arrow_half)
            base2 = (ex_end - ux * arrow_len - px * arrow_half,
                     ey_end - uy * arrow_len - py * arrow_half)
            draw.polygon([tip, base1, base2], fill=EDGE_COLOR)

            # Edge label
            if e.label:
                mx = (sx + ex_end) / 2
                my = (sy + ey_end) / 2 - 10 * scale
                draw.text((mx, my), e.label, fill="#7777bb",
                          anchor="mm" if hasattr(draw, "textbbox") else None)

        # ── Nodes ─────────────────────────────────────────────────
        for n in self.nodes.values():
            cx, cy = w2i(n.x, n.y)
            r = n.radius * scale

            # Glow ring
            glow_col = self._lighten(n.color, 0.2)
            draw.ellipse([(cx - r - 6, cy - r - 6),
                           (cx + r + 6, cy + r + 6)],
                          fill=None, outline=glow_col,
                          width=max(1, int(3 * scale)))

            # Node circle
            outline_col = self._darken(n.color, 0.25)
            draw.ellipse([(cx - r, cy - r), (cx + r, cy + r)],
                          fill=n.color, outline=outline_col,
                          width=max(1, int(2 * scale)))

            # Label — try a truetype font, fall back to default
            try:
                font_size = max(10, int(12 * scale))
                try:
                    font = ImageFont.truetype(
                        "/System/Library/Fonts/Helvetica.ttc", font_size)
                except Exception:
                    try:
                        font = ImageFont.truetype("DejaVuSans-Bold.ttf", font_size)
                    except Exception:
                        font = ImageFont.load_default()
                draw.text((cx, cy), n.label, fill="white",
                          font=font, anchor="mm")
            except Exception:
                draw.text((cx, cy), n.label, fill="white")

        img.save(path, "PNG", dpi=(144, 144))

    def _png_success(self, path: str):
        size_kb = os.path.getsize(path) // 1024
        messagebox.showinfo(
            "PNG Saved",
            f"Graph exported successfully!\n\n"
            f"📁 {path}\n"
            f"📐 {size_kb} KB")

    # ─────────────── Physics loop ──────────────
    def _run_physics(self):
        if self.running:
            if self.sim_active:
                self.physics.step(self.nodes.values(), self.edges.values())
            self._draw()
            self.after(16, self._run_physics)     # ~60 fps

    def on_close(self):
        self.running = False
        self.destroy()

# ──────────────────────────────────────────────
if __name__ == "__main__":
    app = GraphApp()
    app.protocol("WM_DELETE_WINDOW", app.on_close)
    app.mainloop()
