# 🕸️ Graph Visualizer

[![CI](https://github.com/iportilla/graph-visualizer/actions/workflows/ci.yml/badge.svg)](https://github.com/iportilla/graph-visualizer/actions/workflows/ci.yml)
[![Python](https://img.shields.io/badge/python-3.8%20%7C%203.9%20%7C%203.10%20%7C%203.11%20%7C%203.12-blue)](https://www.python.org/)
[![Pillow](https://img.shields.io/badge/Pillow-optional%20PNG%20export-green)](https://pillow.readthedocs.io/)
[![Docker](https://img.shields.io/badge/docker-noVNC%20%3A6080-2496ED?logo=docker)](https://www.docker.com/)
[![License: MIT](https://img.shields.io/badge/license-MIT-yellow.svg)](LICENSE)
[![Changelog](https://img.shields.io/badge/changelog-CHANGELOG.md-orange)](CHANGELOG.md)

A **Neo4j Desktop–style** interactive node-edge graph visualizer built with Python and Tkinter.  
Drag nodes, connect them, tune physics, export to JSON or PNG — all in a dark, glowing UI.  
Runs locally, inside Docker, or on any cloud VM accessible via browser (noVNC).

## 🌐 Browser edition

The repo now includes a separate browser-native version in [`browser-editor/`](browser-editor/). It keeps the graph editing flow in a standalone static web app, uses the same JSON schema, and saves browser state locally.

```bash
make browser
# or
python3 -m http.server 8000 --directory browser-editor
```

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
├── browser-editor/           # Browser-native graph editor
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
    B -- Yes --> C["Reset forces<br/>fx = fy = 0"]
    B -- No  --> G
    C --> D["Repulsion<br/>all node pairs<br/>F = k / d²"]
    D --> E["Spring attraction<br/>along each edge<br/>F = k × delta-d"]
    E --> F["Integrate velocity<br/>vx += fx · damping<br/>x  += vx"]
    F --> G["_draw canvas"]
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
    subgraph World["World Space"]
        W["Node positions<br/>(x, y) — float, unbounded"]
    end

    subgraph CanvasSpace["Canvas Space"]
        C["Pixel positions<br/>(cx, cy) — screen pixels"]
    end

    W -- "cx = x·scale + offset_x" --> C
    C -- "x = (cx - offset_x) / scale" --> W
```

Zooming keeps the cursor fixed by updating `offset_x/y` after adjusting `scale`.

---

## 🖼️ PNG Export

The **🖼 Save PNG** toolbar button renders the full graph to a high-resolution PNG (2× retina quality). It uses a two-strategy fallback:

```mermaid
flowchart TD
    CLICK["Save PNG clicked"] --> PILLOW{Pillow<br/>installed?}

    PILLOW -- No --> WARN["Show install prompt<br/>pip install Pillow"]

    PILLOW -- Yes --> PAUSE["Pause physics<br/>Freeze current frame"]
    PAUSE --> DIALOG["File save dialog<br/>choose output path"]
    DIALOG --> CANCEL{Cancelled?}
    CANCEL -- Yes --> RESUME["Resume physics"]

    CANCEL -- No --> GRAB["Strategy 1<br/>ImageGrab.grab<br/>Pixel-perfect screen capture<br/>macOS / Windows"]
    GRAB --> GRABOK{Success?}
    GRABOK -- Yes --> SAVE1["Save PNG<br/>144 dpi"]

    GRABOK -- No --> RENDER["Strategy 2<br/>Off-screen re-render<br/>ImageDraw on PIL.Image<br/>Cross-platform fallback"]
    RENDER --> GRID["Draw grid"]
    GRID --> EDGES["Draw edges<br/>+ arrowheads + edge labels"]
    EDGES --> NODES["Draw nodes<br/>+ glow rings + text labels"]
    NODES --> SAVE2["Save PNG<br/>144 dpi · 2x scale"]

    SAVE1 --> TOAST["Success toast<br/>path + file size KB"]
    SAVE2 --> TOAST
    TOAST --> RESUME
```

### PNG render pipeline (Strategy 2 detail)

```mermaid
flowchart LR
    subgraph Input["Input — world coords"]
        N["Node list<br/>(x, y, color, label, radius)"]
        E["Edge list<br/>(src, dst, label)"]
    end

    subgraph Transform["Coordinate transform"]
        BB["Compute bounding box<br/>minx · maxx · miny · maxy"]
        SC["Apply 2x scale<br/>+ padding 60 px"]
    end

    subgraph Render["PIL ImageDraw layers"]
        G["1. Grid lines<br/>CANVAS_BG fill"]
        EL["2. Edge lines<br/>+ polygon arrowheads<br/>+ edge labels"]
        NL["3. Node ellipses<br/>glow ring — fill — outline<br/>text label (Helvetica / DejaVu)"]
    end

    subgraph Output["Output"]
        PNG["PNG file<br/>144 dpi · RGB"]
    end

    Input --> Transform --> Render --> Output
```

### Font resolution order

```mermaid
flowchart LR
    A["Try system font<br/>Helvetica.ttc"] --> B{found?}
    B -- Yes --> USE["Use TrueType<br/>font_size = 12 x scale"]
    B -- No  --> C["Try DejaVuSans-Bold.ttf<br/>bundled with Pillow"]
    C --> D{found?}
    D -- Yes --> USE
    D -- No  --> E["PIL default bitmap font<br/>always available"]
    E --> USE
```

---

## 📂 JSON Graph Format

Graphs can be saved and loaded via **💾 Export / 📂 Import**:

```mermaid
flowchart LR
    APP["GraphApp"] -- export --> N
    APP -- export --> E
    N -- import --> APP
    E -- import --> APP

    subgraph JSONFILE["JSON File"]
        N["nodes<br/>id · x · y · label · color"]
        E["edges<br/>id · src · dst · label"]
    end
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
flowchart TD
    subgraph Window["Application Window 1280x800"]
        TB["Toolbar<br/>Add · Connect · Delete · Layout · Pause · Fit · Import · Export · PNG"]
        CV["Canvas<br/>Grid · Edges · Nodes · Arrows"]
        subgraph SP["Side Panel 220px"]
            ST["Stats<br/>Nodes / Edges / Zoom / Sim"]
            PR["Properties<br/>Selected node details"]
            MM["Mini-map<br/>Viewport overview"]
            PH["Physics Sliders<br/>Repulsion · Spring"]
        end
        SB["Status Bar<br/>Mode hints · hover info"]
    end

    TB --> CV
    CV --> SB
```

---

## 🐍 Python Environment Setup

### Cross-platform bootstrap (`setup.sh`)

```mermaid
flowchart TD
    START(["setup.sh"]) --> OS["Detect OS<br/>macOS · Debian · RHEL · Alpine"]
    OS --> PYCHECK{"Python 3.8+<br/>available?"}

    PYCHECK -- No --> PYINST["Auto-install Python<br/>brew / apt / dnf / apk"]
    PYINST --> TKCHECK
    PYCHECK -- Yes --> TKCHECK{"tkinter<br/>importable?"}

    TKCHECK -- No --> TKINST["Auto-install system lib<br/>brew install python-tk<br/>apt-get install python3-tk<br/>dnf install python3-tkinter<br/>apk add py3-tkinter"]
    TKINST --> VENV
    TKCHECK -- Yes --> VENV["Create .venv<br/>python -m venv .venv"]

    VENV --> PIP["Upgrade pip"]
    PIP --> REQ["pip install -r requirements.txt<br/>installs Pillow"]

    REQ --> DEV{"--dev flag?"}
    DEV -- Yes --> DEVPKG["pip install<br/>black flake8 mypy pytest pyinstaller"]
    DEVPKG --> VERIFY
    DEV -- No --> VERIFY["Verify imports<br/>tkinter · PIL"]

    VERIFY --> DONE["Setup complete<br/>source .venv/bin/activate"]
    DONE --> RUN{"--run flag?"}
    RUN -- Yes --> LAUNCH["python graph_visualizer.py"]
    RUN -- No  --> EXIT(["Exit"])
```

### Dependencies

```mermaid
flowchart LR
    APP["graph_visualizer.py"]

    subgraph stdlib["Python stdlib — always available"]
        TK["tkinter<br/>GUI framework"]
        MATH["math · colorsys<br/>coordinate maths"]
        JSONM["json<br/>Import / Export"]
        OSM["os · random · time"]
    end

    subgraph optional["pip install — optional"]
        PIL["Pillow >= 10<br/>PNG export<br/>ImageDraw · ImageGrab"]
        BLACK["black<br/>Formatter"]
        FLAKE["flake8<br/>Linter"]
        MYPY["mypy<br/>Type checker"]
        PYTEST["pytest<br/>Tests"]
    end

    APP --> TK
    APP --> MATH
    APP --> JSONM
    APP --> OSM
    APP -. "PNG export<br/>graceful no-op if absent" .-> PIL
```

### Makefile targets

```mermaid
flowchart LR
    M(["make"]) --> S["setup<br/>create venv + install deps"]
    M --> D["dev<br/>+ black flake8 mypy pytest"]
    M --> R["run<br/>launch app"]
    M --> C["check<br/>format + lint + typecheck"]
    M --> DO["docker<br/>build image"]
    M --> U["up<br/>docker compose :6080"]
    M --> CL["clean<br/>remove .venv + caches"]
```

---

## 🎨 Theme Palette

```mermaid
flowchart LR
    A["#0f0f1a<br/>Canvas BG"]:::dark
    B["#1a1a2e<br/>App BG"]:::dark
    C["#16213e<br/>Panel BG"]:::panel
    D["#0f3460<br/>Accent"]:::accent
    E["#4a4a8a<br/>Edge"]:::edge
    F["#8888ff<br/>Edge Hover"]:::hover
    G["#ffdd57<br/>Selected"]:::sel

    A --- B --- C --- D --- E --- F --- G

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
    A["Want to extend?"] --> B{What kind?}
    B --> C["New node shape"]
    B --> D["Custom layout algorithm"]
    B --> E["Different data source"]
    B --> F["New visual style"]

    C --> C1["Override _draw_node<br/>Use canvas.create_polygon<br/>or create_image"]
    D --> D1["Subclass Physics<br/>Override step method<br/>e.g. hierarchical / radial"]
    E --> E1["Add _import_* method<br/>Parse CSV / GraphML / Cypher<br/>Populate self.nodes + self.edges"]
    F --> F1["Change BG / PANEL_BG<br/>NODE_PALETTES constants<br/>at top of file"]
```

---

---

## 🐳 Docker / Cloud VM Deployment

The app runs inside a headless container using a virtual display stack, exposed to any browser via **noVNC** — no VNC client or X server needed on the host.

### Container Architecture

```mermaid
flowchart TD
    subgraph Container["Docker Container"]
        SUP["supervisord<br/>Process Manager"]

        SUP -->|"priority 1"| XVF["Xvfb :99<br/>Virtual Framebuffer<br/>1280x800x24"]
        SUP -->|"priority 2"| OB["Openbox<br/>Window Manager"]
        SUP -->|"priority 3"| VNC["x11vnc<br/>VNC Server :5900"]
        SUP -->|"priority 4"| NOVNC["noVNC + websockify<br/>HTTP Bridge :6080"]
        SUP -->|"priority 5"| APP["graph_visualizer.py<br/>Tkinter GUI<br/>DISPLAY=:99"]

        XVF -.->|"renders to"| OB
        OB  -.->|"renders to"| APP
        APP -.->|"DISPLAY :99"| VNC
        VNC -.->|"websocket"| NOVNC
    end

    BROWSER["Browser<br/>http://vm-ip:6080"] -->|"HTTP / WebSocket"| NOVNC
    VNCC["VNC Client<br/>vm-ip:5900"]        -->|"RFB protocol"| VNC
    VOL["Volume<br/>graph_data"]             <-->|"JSON files"| APP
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
flowchart LR
    subgraph Repo["visualizer/"]
        PY["graph_visualizer.py<br/>Application code"]
        RQ["requirements.txt<br/>Pillow + optional dev tools"]
        PV[".python-version<br/>Pins Python 3.11"]
        SH["setup.sh<br/>Cross-platform bootstrap"]
        MK["Makefile<br/>One-command workflows"]
        DF["Dockerfile<br/>Image definition"]
        DC["docker-compose.yml<br/>Orchestration"]
        DI[".dockerignore"]
        EP["entrypoint.sh<br/>Boot script"]
        subgraph cfg["config/"]
            SC["supervisord.conf<br/>Process definitions"]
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
    A([SSH into VM]) --> B["Install Docker and Compose"]
    B --> C["Clone / upload repo"]
    C --> D["docker compose up -d --build"]
    D --> E{Firewall open?}
    E -- No  --> F["Open port 6080<br/>and optionally 5900"]
    F --> G
    E -- Yes --> G["Browse to<br/>http://vm-ip:6080"]
    G --> H["Graph Visualizer<br/>live in browser"]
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
    BROWSER["Browser"] -->|"HTTPS :443"| NGINX["Nginx<br/>Reverse Proxy<br/>TLS termination"]
    NGINX -->|"HTTP :6080"| NOVNC["noVNC<br/>container"]

    subgraph Recommendations["Recommendations"]
        R1["Set strong VNC_PASSWORD env var"]
        R2["Put noVNC behind Nginx + TLS"]
        R3["Restrict port 5900 to VPN only"]
        R4["Use Docker secrets for passwords"]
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
    HC["Docker HEALTHCHECK<br/>GET /index.html :6080<br/>every 15s"] --> OK{200 OK?}
    OK -- Yes --> HEALTHY["healthy"]
    OK -- No  --> RETRY["retry x3<br/>then unhealthy"]
    RETRY --> RS["Docker restarts container<br/>restart: unless-stopped"]
```

```bash
# Check container health
docker inspect --format='{{.State.Health.Status}}' graph-visualizer

# View supervisor process statuses inside container
docker exec graph-visualizer supervisorctl status
```

---

*Built with Python 3 · Tkinter · Pillow (optional PNG export) · No other third-party dependencies*
