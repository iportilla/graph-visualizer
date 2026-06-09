# Changelog

All notable changes to **Graph Visualizer** are documented here.  
Format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/).  
Versioning follows [Semantic Versioning](https://semver.org/).

---

## [Unreleased]

### Added
- Browser-native graph editor in `browser-editor/`
  - Separate HTML, CSS, JS, and sample-data folders
  - Static browser editing with add / connect / delete / import / export
  - Local persistence via `localStorage`
  - `make browser` target to serve the new version on `localhost:8000`

---

## [1.2.0] — 2026-06-09

### Added
- **PNG export** (`🖼 Save PNG` toolbar button) via Pillow
  - Strategy 1: `ImageGrab.grab` — pixel-perfect screen capture (macOS / Windows)
  - Strategy 2: off-screen `ImageDraw` re-render at 2× scale / 144 dpi (cross-platform)
  - Three-level font fallback: Helvetica → DejaVu Sans → PIL default bitmap
  - Success toast showing saved path and file size
- `Pillow>=10.0` added to `requirements.txt`
- README: PNG export section with three Mermaid flowcharts

---

## [1.1.0] — 2026-06-09

### Added
- `requirements.txt` — documents stdlib deps; adds Pillow as optional runtime dep
- `.python-version` — pins Python 3.11 for pyenv / tool auto-switching
- `setup.sh` — cross-platform bootstrap script
  - Auto-detects macOS, Ubuntu/Debian, RHEL/CentOS/Amazon Linux, Alpine
  - Installs Python and Tkinter system library if missing
  - Creates `.venv`, upgrades pip, installs requirements
  - `--dev` flag adds black, flake8, mypy, pytest, pyinstaller
  - `--run` flag launches the app after setup
- `Makefile` — one-command interface for setup, run, lint, docker, clean
- README: environment setup section with Mermaid dependency and setup-flow charts

---

## [1.0.0] — 2026-06-09

### Added
- Initial release: Neo4j Desktop–style interactive graph visualizer
- Force-directed physics layout (repulsion + spring attraction, ~60 fps)
- Dark theme (CANVAS_BG `#0f0f1a`, PANEL_BG `#16213e`)
- Node features: drag, pin, rename, recolor (color picker), multi-select
- Edge features: click-to-connect mode, directional arrows, edge labels
- Three interaction modes: SELECT · CONNECT · DELETE
- Hover highlight — lights up connected edges and shows degree in status bar
- Side panel: live stats, properties pane, mini-map with viewport rect, physics sliders
- Toolbar: Add Node, Connect, Delete, Auto Layout, Pause/Resume, Fit View, Import, Export
- Right-click context menu: add node at cursor, rename, recolor, pin, delete
- JSON import / export (nodes + edges + positions + colors)
- Keyboard shortcuts: Esc, Delete, Ctrl+A, Space, F
- Docker deployment via Xvfb + x11vnc + noVNC (browser access on port 6080)
- `supervisord` process manager with startup priority ordering
- Dockerfile, docker-compose.yml, entrypoint.sh, supervisord.conf
- Sample graph matching Mermaid flowchart: Christmas → Go shopping → Let me think → Laptop / iPhone / Car
- README with 14 Mermaid diagrams
