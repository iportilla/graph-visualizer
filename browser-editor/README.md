# Browser Graph Editor

This folder contains a browser-native version of the graph editor.

## What changed
- The editor is now a standalone static web app.
- Code, styles, and sample data live in separate folders under `browser-editor/`.
- The JSON graph schema stays compatible with the desktop app.
- Browser state is saved locally in `localStorage`.

## Run it

```bash
python3 -m http.server 8000 --directory browser-editor
```

Then open `http://localhost:8000`.

## Features
- Add, select, drag, and delete nodes
- Create edges in connect mode
- Edit node and edge properties in the side panel
- Pan and zoom the canvas
- Import and export JSON

