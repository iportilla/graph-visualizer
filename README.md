# 🕸️ Graph Visualizer

[![CI](https://github.com/your-username/graph-visualizer/actions/workflows/ci.yml/badge.svg)](https://github.com/your-username/graph-visualizer/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.8%20%7C%203.9%20%7C%203.10%20%7C%203.11%20%7C%203.12-blue)](https://www.python.org/)
[![Pillow](https://img.shields.io/badge/Pillow-optional%20PNG%20export-green)](https://pillow.readthedocs.io/)
[![Docker](https://img.shields.io/badge/docker-noVNC%20%3A6080-2496ED?logo=docker)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![Changelog](https://img.shields.io/badge/changelog-CHANGELOG.md-orange)](CHANGELOG.md)

A **Neo4j Desktop–style** interactive node-edge graph visualizer built with Python and Tkinter.  
Drag nodes, connect them, tune physics, export to JSON or PNG — all in a dark, glowing UI.  
Runs locally, inside Docker, or on any cloud VM accessible via browser (noVNC).

---

## ✨ Features at a Glance

| Category | Features |
|---|---|
| **Interaction** | Drag nodes · pan · scroll-to-zoom · multi-select · right-click menu |
| **Graph editing** | Add / rename / recolor / delete nodes · click-to-connect edges · edge labels |
| **Physics** | Force-directed layout (repulsion + spring) · pause/resume · tunable sliders |
| **Visual** | Dark Neo4j theme · glow rings · hover highlight · animated arrows · mini-map |
| **Export** | JSON (full graph) · PNG (2× retina, 144 dpi via Pillow) |
| **Deployment** | Local Python · Docker + noVNC browser access on `:6080` |

---

## 🚀 Quick Start

```bash
# Recommended: cross-platform bootstrap (venv + system deps auto-detected)
./setup.sh && source .venv/bin/activate
python3 graph_visualizer.py

# Or manually
pip install Pillow
python3 graph_visualizer.py
```

> **Requires** Python 3.8+ with Tkinter.  
> **Pillow** (`pip install Pillow`) enables PNG export — the app works fine without it.

---

## 📁 Project Structure

```
graph-visualizer/
├── graph_visualizer.py       # Application (single file, no framework)
├── requirements.txt          # Pillow + optional dev tools
├── .python-version           # Pins Python 3.11 (pyenv / mise)
├── setup.sh                  # Cross-platform bootstrap script
├── Makefile                  # Developer shortcuts
├── Dockerfile                # Container image (Xvfb + x11vnc + noVNC)
├── docker-compose.yml        # One-command cloud deployment
├── entrypoint.sh             # Container boot script
├── config/
│   └── supervisord.conf      # Process manager config (5 services)
├── .github/
│   ├── workflows/ci.yml      # CI: lint · import check · docker build
│   ├── ISSUE_TEMPLATE/       # Bug report & feature request forms
│   └── pull_request_template.md
├── LICENSE                   # MIT
├── CHANGELOG.md
└── CONTRIBUTING.md
```

---

## 🏗️ Architecture Overview

```mermaid
graph TD
    A[GraphApp<br/>Main Window] --> B[Toolbar]
    A --> C[Canvas<br/>Tkinter Canvas]
    A --> D[Side Panel]
    A --> E[Status Bar]

    C --> F[Drawing Engine<br/>_draw]
    C --> G[Event Handlers<br/>click · drag · scroll]
    C --> PNG[PNG Export<br/>_export_png]

    F --> H[Edge Renderer<br/>_draw_edge]
    F --> I[Node Renderer<br/>_draw_node]
    F --> J[Grid Renderer]
    F --> K[Mini-map<br/>_draw_minimap]

    D --> L[Stats Display]
    D --> M[Properties Pane<br/>_show_props]
    D --> N[Mini-map Canvas]
    D --> O[Physics Sliders]

    A --> P[Physics Engine<br/>Physics.step]
    P --> Q[Repulsion<br/>node ↔ node]
    P --> R[Spring Attraction<br/>along edges]
    P --> S[Velocity Damping]

    A --> T[Data Model]
    T --> U[Node]
    T --> V[Edge]
```

---

## 📦 Data Model

```mermaid
classDiagram
    class Node {
        +int id
        +float x
        +float y
        +float vx
        +float vy
        +float fx
        +float fy
        +str label
        +str color
        +int radius
        +bool pinned
        +list tags
    }

    class Edge {
        +int id
        +Node src
        +Node dst
        +str label
    }

    class GraphApp {
        +dict nodes
        +dict edges
        +Physics physics
        +float scale
        +float offset_x
        +float offset_y
        +str mode
        +set selected
        +Node hovered
        +Node connect_src
        +_draw()
        +_run_physics()
        +_fit_view()
        +_export_json()
        +_import_json()
        +_export_png()
        +_render_to_png()
    }

    class Physics {
        +float REPULSION
        +float SPRING_K
        +float REST_LEN
        +float DAMPING
        +step(nodes, edges)
    }

    GraphApp "1" --> "0..*" Node : owns
    GraphApp "1" --> "0..*" Edge : owns
    GraphApp "1" --> "1" Physics : drives
    Edge --> Node : src
    Edge --> Node : dst
```

---

## 🔄 Physics Simulation Loop

The force-directed layout runs at ~60 fps using `after(16, ...)` and applies two forces each tick:

```mermaid
flowchart LR
    A([Every 16 ms]) --> B{sim_active?}
    B -- Yes --> C[Reset forces\nfx = fy = 0]
    B -- No  --> G
    C --> D[Repulsion\nall node pairs\nF = k ÷ d²]
    D --> E[Spring attraction\nalong each edge\nF = k × Δd]
    E --> F[Integrate velocity\nvx += fx · damping\nx  += vx]
    F --> G[_draw canvas]
    G --> A
```

**Force equations:**

| Force | Formula | Parameter |
|---|---|---|
| Repulsion | `F = REPULSION / d²` | Default: 8 000 |
| Spring | `F = SPRING_K × (d − REST_LEN)` | Default: 0.04 |
| Damping | `v *= DAMPING` each tick | Default: 0.85 |

---

## 🖱️ Interaction State Machine

```mermaid
stateDiagram-v2
    [*] --> SELECT : app start

    SELECT --> CONNECT  : click 🔗 Connect
    SELECT --> DELETE   : click 🗑 Delete
    SELECT --> SELECT   : Esc

    CONNECT --> CONNECT_WAITING : click source node
    CONNECT_WAITING --> CONNECT : edge created / Esc

    DELETE --> DELETE : click node → node removed
    DELETE --> DELETE : click edge → edge removed
    DELETE --> SELECT : Esc

    CONNECT --> SELECT : Esc
    DELETE  --> SELECT : Esc
```

---

## 🗺️ Coordinate System

The app maintains two coordinate spaces and translates between them on every event:

```mermaid
flowchart LR
    subgraph World["🌐 World Space"]
        W["Node positions\n(x, y) — float, unbounded"]
    end

    subgraph Canvas["🖥️ Canvas Space"]
        C["Pixel positions\n(cx, cy) — screen pixels"]
    end

    W -- "cx = x·scale + offset_x\ncy = y·scale + offset_y" --> C
    C -- "x = (cx − offset_x) / scale\ny = (cy − offset_y) / scale" --> W
```

Zooming keeps the cursor fixed by updating `offset_x/y` after adjusting `scale`.

---

## 🖼️ PNG Export

The **🖼 Save PNG** toolbar button renders the full graph to a high-resolution PNG (2× retina quality). It uses a two-strategy fallback:

```mermaid
flowchart TD
    CLICK["🖼 Save PNG clicked"] --> PILLOW{Pillow\ninstalled?}

    PILLOW -- No --> WARN["⚠️ Show install prompt\npip install Pillow"]

    PILLOW -- Yes --> PAUSE["Pause physics\nFreeze current frame"]
    PAUSE --> DIALOG["📁 File save dialog\nchoose output path"]
    DIALOG --> CANCEL{Cancelled?}
    CANCEL -- Yes --> RESUME["Resume physics"]

    CANCEL -- No --> GRAB["Strategy 1\nImageGrab.grab\nPixel-perfect screen capture\nmacOS · Windows"]
    GRAB --> GRABOK{Success?}
    GRABOK -- Yes --> SAVE1["💾 Save PNG\n144 dpi"]

    GRABOK -- No --> RENDER["Strategy 2\nOff-screen re-render\nImageDraw on PIL.Image\nCross-platform fallback"]
    RENDER --> GRID["Draw grid"]
    GRID --> EDGES["Draw edges\n+ arrowheads\n+ edge labels"]
    EDGES --> NODES["Draw nodes\n+ glow rings\n+ text labels"]
    NODES --> SAVE2["💾 Save PNG\n144 dpi  ·  2× scale"]

    SAVE1 --> TOAST["✅ Success toast\npath + file size KB"]
    SAVE2 --> TOAST
    TOAST --> RESUME
```

### PNG render pipeline (Strategy 2 detail)

```mermaid
flowchart LR
    subgraph Input["Input — world coords"]
        N["Node list\n(x, y, color, label, radius)"]
        E["Edge list\n(src, dst, label)"]
    end

    subgraph Transform["Coordinate transform"]
        BB["Compute bounding box\nminx · maxx · miny · maxy"]
        SC["Apply 2× scale\n+ padding 60 px"]
    end

    subgraph Render["PIL ImageDraw layers"]
        G["1. Grid lines\nCANVAS_BG fill"]
        EL["2. Edge lines\n+ polygon arrowheads\n+ edge labels"]
        NL["3. Node ellipses\n  glow ring → fill → outline\n  text label (Helvetica / DejaVu)"]
    end

    subgraph Output["Output"]
        PNG["PNG file\n144 dpi · RGB"]
    end

    Input --> Transform --> Render --> Output
```

### Font resolution order

```mermaid
flowchart LR
    A["Try system font\n/System/Library/Fonts/Helvetica.ttc"] --> B{found?}
    B -- Yes --> USE["Use TrueType\nfont_size = 12 × scale"]
    B -- No  --> C["Try DejaVuSans-Bold.ttf\n(bundled with Pillow)"]
    C --> D{found?}
    D -- Yes --> USE
    D -- No  --> E["PIL default bitmap font\n(always available)"]
    E --> USE
```

---

## 📂 JSON Graph Format

Graphs can be saved and loaded via **💾 Export / 📂 Import**:

```mermaid
graph LR
    subgraph JSON File
        N["nodes[ ]\n  id, x, y\n  label, color"]
        E["edges[ ]\n  id, src, dst\n  label"]
    end

    APP[GraphApp] -- export --> JSON File
    JSON File     -- import --> APP
```

**Example file:**

```json
{
  "nodes": [
    { "id": 1, "x": 300, "y": 250, "label": "Alice", "color": "#4e79d4" },
    { "id": 2, "x": 500, "y": 180, "label": "Bob",   "color": "#e05c5c" }
  ],
  "edges": [
    { "id": 1, "src": 1, "dst": 2, "label": "KNOWS" }
  ]
}
```

---

## ⌨️ Keyboard Shortcuts

| Key | Action |
|---|---|
| `Esc` | Return to **Select** mode |
| `Delete` / `Backspace` | Delete selected node(s) |
| `Ctrl + A` | Select all nodes |
| `Space` | Pause / resume physics |
| `F` | Fit graph to view |

## 💾 Export Formats

| Format | Button | Output | Requires |
|---|---|---|---|
| **JSON** | 💾 Export | Graph data — nodes, edges, positions, colors | stdlib only |
| **PNG** | 🖼 Save PNG | Pixel-perfect canvas image at 2× / 144 dpi | `pip install Pillow` |

---

## 🖥️ UI Layout

```mermaid
graph TD
    subgraph Window["Application Window  1280 × 800"]
        TB["🔧 Toolbar\n➕ Add  🔗 Connect  🗑 Delete  📐 Layout  ⏸ Pause  🔍 Fit  📂 Import  💾 Export"]
        subgraph Main["Main Area"]
            CV["🖼️ Canvas\nGrid · Edges · Nodes · Arrows"]
            subgraph SP["Side Panel  220 px"]
                ST["📊 Stats\nNodes / Edges / Zoom / Sim"]
                PR["📋 Properties\nSelected node details"]
                MM["🗺️ Mini-map\nViewport overview"]
                PH["⚙️ Physics Sliders\nRepulsion · Spring"]
            end
        end
        SB["ℹ️ Status Bar\nMode hints · hover info"]
    end

    TB --> Main
    Main --> SB
```

---

## 🐍 Python Environment Setup

### Cross-platform bootstrap (`setup.sh`)

```mermaid
flowchart TD
    START(["./setup.sh [--dev] [--run]"]) --> OS["Detect OS\nmacOS · Debian · RHEL · Alpine"]
    OS --> PYCHECK{"Python 3.8+\navailable?"}

    PYCHECK -- No --> PYINST["Auto-install Python\nbrew / apt / dnf / apk"]
    PYINST --> TKCHECK
    PYCHECK -- Yes --> TKCHECK{"tkinter\nimportable?"}

    TKCHECK -- No --> TKINST["Auto-install system lib\nbrew install python-tk@3.x\napt-get install python3-tk\ndnf install python3-tkinter\napk add py3-tkinter"]
    TKINST --> VENV
    TKCHECK -- Yes --> VENV["Create .venv\npython -m venv .venv"]

    VENV --> PIP["Upgrade pip\npip install --upgrade pip"]
    PIP --> REQ["pip install -r requirements.txt\n→ installs Pillow"]

    DEV{"--dev flag?"} --> |Yes| DEVPKG["pip install\nblack flake8 mypy pytest pyinstaller"]
    REQ --> DEV
    DEVPKG --> VERIFY
    DEV --> |No| VERIFY["Verify imports\nimport tkinter, PIL ..."]

    VERIFY --> DONE["✅ Setup complete\nsource .venv/bin/activate"]
    DONE --> RUN{"--run flag?"}
    RUN -- Yes --> LAUNCH["python graph_visualizer.py"]
    RUN -- No  --> EXIT(["Exit"])
```

### Dependencies

```mermaid
graph LR
    subgraph stdlib["🐍 Python stdlib\n(always available)"]
        TK["tkinter\nGUI framework"]
        MATH["math · colorsys\ncoordinate maths"]
        JSON["json\nImport / Export"]
        OS["os · random · time"]
    end

    subgraph optional["📦 pip install (optional)"]
        PIL["Pillow ≥ 10\nPNG export\nImageDraw · ImageGrab"]
        BLACK["black\nFormatter"]
        FLAKE["flake8\nLinter"]
        MYPY["mypy\nType checker"]
        PYTEST["pytest\nTests"]
    end

    APP["graph_visualizer.py"] --> stdlib
    APP -. "PNG export\n(graceful no-op if absent)" .-> PIL
```

### Makefile targets

```mermaid
graph LR
    M(["make"]) --> S["setup\ncreate venv + install deps"]
    M --> D["dev\n+ black flake8 mypy pytest"]
    M --> R["run\nlaunch app"]
    M --> C["check\nformat + lint + typecheck"]
    M --> DO["docker\nbuild image"]
    M --> U["up\ndocker compose → :6080"]
    M --> CL["clean\nremove .venv + caches"]
```

---

## 🎨 Theme Palette

```mermaid
graph LR
    A["#0f0f1a\nCanvas BG"]:::dark
    B["#1a1a2e\nApp BG"]:::dark
    C["#16213e\nPanel BG"]:::panel
    D["#0f3460\nAccent"]:::accent
    E["#4a4a8a\nEdge"]:::edge
    F["#8888ff\nEdge Hover"]:::hover
    G["#ffdd57\nSelected"]:::sel

    classDef dark   fill:#0f0f1a,color:#aaa,stroke:#333
    classDef panel  fill:#16213e,color:#aaa,stroke:#333
    classDef accent fill:#0f3460,color:#fff,stroke:#333
    classDef edge   fill:#4a4a8a,color:#fff,stroke:#333
    classDef hover  fill:#8888ff,color:#fff,stroke:#333
    classDef sel    fill:#ffdd57,color:#000,stroke:#333
```

---

## 🔧 Extending the Visualizer

```mermaid
flowchart TD
    A[Want to extend?] --> B{What kind?}
    B --> C[New node shape]
    B --> D[Custom layout algorithm]
    B --> E[Different data source]
    B --> F[New visual style]

    C --> C1["Override _draw_node\nUse canvas.create_polygon\nor create_image"]
    D --> D1["Subclass Physics\nOverride step method\ne.g. hierarchical / radial"]
    E --> E1["Add _import_* method\nParse CSV / GraphML / Cypher\nPopulate self.nodes + self.edges"]
    F --> F1["Change BG / PANEL_BG\nNODE_PALETTES constants\nat top of file"]
```

---

---

## 🐳 Docker / Cloud VM Deployment

The app runs inside a headless container using a virtual display stack, exposed to any browser via **noVNC** — no VNC client or X server needed on the host.

### Container Architecture

```mermaid
graph TD
    subgraph Container["🐳 Docker Container"]
        direction TB
        SUP["supervisord\nProcess Manager"]

        SUP -->|"priority 1"| XVF["Xvfb :99\nVirtual Framebuffer\n1280×800×24"]
        SUP -->|"priority 2"| OB["Openbox\nWindow Manager"]
        SUP -->|"priority 3"| VNC["x11vnc\nVNC Server\n:5900"]
        SUP -->|"priority 4"| NOVNC["noVNC + websockify\nHTTP Bridge\n:6080"]
        SUP -->|"priority 5"| APP["graph_visualizer.py\nTkinter GUI\nDISPLAY=:99"]

        XVF -.->|"renders to"| OB
        OB  -.->|"renders to"| APP
        APP -.->|"DISPLAY :99"| VNC
        VNC -.->|"websocket"| NOVNC
    end

    BROWSER["🌐 Browser\nhttp://vm-ip:6080"] -->|"HTTP / WebSocket"| NOVNC
    VNCC["🖥️ VNC Client\nvm-ip:5900"]       -->|"RFB protocol"| VNC

    VOL["💾 Volume\ngraph_data"] <-->|"JSON files"| APP
```

### Startup Sequence

```mermaid
sequenceDiagram
    participant D  as Docker
    participant E  as entrypoint.sh
    participant S  as supervisord
    participant X  as Xvfb
    participant OB as Openbox
    participant V  as x11vnc
    participant N  as noVNC
    participant G  as graph_visualizer.py

    D  ->> E  : container start
    E  ->> E  : set VNC password (if env override)
    E  ->> S  : exec supervisord

    S  ->> X  : start Xvfb :99
    X  -->> S : display ready
    S  ->> OB : start openbox
    OB -->> S : WM ready
    S  ->> V  : start x11vnc → :5900
    V  -->> S : VNC ready
    S  ->> N  : start noVNC → :6080
    N  -->> S : HTTP ready
    S  ->> G  : start graph_visualizer.py

    Note over G: Tkinter window renders on :99

    G  -->> V : X11 frames via DISPLAY=:99
    V  -->> N : RFB stream
    N  -->> D : WebSocket on :6080
```

### File Structure

```mermaid
graph LR
    subgraph Repo["📁 visualizer/"]
        PY["graph_visualizer.py\nApplication code"]
        RQ["requirements.txt\nPillow + optional dev tools"]
        PV[".python-version\nPins Python 3.11"]
        SH["setup.sh\nCross-platform bootstrap"]
        MK["Makefile\nOne-command workflows"]
        DF["Dockerfile\nImage definition"]
        DC["docker-compose.yml\nOrchestration"]
        DI[".dockerignore"]
        EP["entrypoint.sh\nBoot script"]
        subgraph cfg["config/"]
            SC["supervisord.conf\nProcess definitions"]
        end
        RM["README.md"]
    end
```

---

### 🚢 Build & Run

#### Option A — Docker Compose (recommended)

```bash
# Build and start
docker compose up -d --build

# Open in browser
open http://localhost:6080

# Tail logs
docker compose logs -f

# Stop
docker compose down
```

#### Option B — Plain Docker

```bash
docker build -t graph-visualizer .

docker run -d \
  --name graph-visualizer \
  -p 6080:6080 \
  -p 5900:5900 \
  -e VNC_PASSWORD=mysecret \
  -v graph_data:/app/graphs \
  graph-visualizer
```

---

### ☁️ Cloud VM Deployment

```mermaid
flowchart TD
    A([SSH into VM]) --> B[Install Docker & Compose]
    B --> C[Clone / upload repo]
    C --> D["docker compose up -d --build"]
    D --> E{Firewall open?}
    E -- No  --> F["Open port 6080\n(and optionally 5900)"]
    F --> G
    E -- Yes --> G["Browse to\nhttp://vm-ip:6080"]
    G --> H["🎉 Graph Visualizer\nlive in browser"]
```

**Firewall rules to open** (port 5900 optional — VNC client only):

| Cloud | Command |
|---|---|
| **GCP** | `gcloud compute firewall-rules create novnc --allow tcp:6080` |
| **AWS** | Add inbound rule TCP 6080 to the instance Security Group |
| **Azure** | `az network nsg rule create ... --destination-port-ranges 6080` |
| **DigitalOcean** | Networking → Firewall → Inbound TCP 6080 |

---

### 🔒 Production Hardening

```mermaid
flowchart LR
    BROWSER["Browser"] -->|HTTPS :443| NGINX["Nginx\nReverse Proxy\n+ TLS termination"]
    NGINX -->|HTTP :6080| NOVNC["noVNC\ncontainer"]

    subgraph Recommendations
        A["Set strong VNC_PASSWORD env var"]
        B["Put noVNC behind Nginx + Let's Encrypt"]
        C["Restrict port 5900 to VPN / localhost only"]
        D["Use Docker secrets for passwords"]
    end
```

**Minimal Nginx config snippet:**

```nginx
server {
    listen 443 ssl;
    server_name graph.example.com;

    ssl_certificate     /etc/letsencrypt/live/graph.example.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/graph.example.com/privkey.pem;

    location / {
        proxy_pass         http://localhost:6080;
        proxy_http_version 1.1;
        proxy_set_header   Upgrade    $http_upgrade;
        proxy_set_header   Connection "upgrade";
        proxy_set_header   Host       $host;
    }
}
```

---

### 🌡️ Health Check & Monitoring

```mermaid
flowchart LR
    HC["Docker HEALTHCHECK\nGET /index.html :6080\nevery 15s"] --> OK{200 OK?}
    OK -- Yes --> HEALTHY["✅ healthy"]
    OK -- No  --> RETRY["retry × 3\nthen unhealthy"]
    RETRY --> RS["Docker restarts\ncontainer\n(restart: unless-stopped)"]
```

```bash
# Check container health
docker inspect --format='{{.State.Health.Status}}' graph-visualizer

# View supervisor process statuses inside container
docker exec graph-visualizer supervisorctl status
```

---

*Built with Python 3 · Tkinter · Pillow (optional PNG export) · No other third-party dependencies*
