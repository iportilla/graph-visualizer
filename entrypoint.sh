#!/usr/bin/env bash
set -euo pipefail

# ─────────────────────────────────────────────────────────────
# Entrypoint: configure runtime settings then hand off to
# supervisord which manages all processes (Xvfb, openbox,
# x11vnc, noVNC, graph_visualizer).
# ─────────────────────────────────────────────────────────────

echo "╔══════════════════════════════════════════════════╗"
echo "║       Graph Visualizer — Docker Container        ║"
echo "╚══════════════════════════════════════════════════╝"
echo ""

# ── Optional: override VNC password via env ───────────────────
if [ -n "${VNC_PASSWORD:-}" ]; then
    echo "[*] Setting custom VNC password..."
    x11vnc -storepasswd "${VNC_PASSWORD}" /root/.vnc/passwd
    echo "[✓] VNC password updated."
fi

# ── Optional: override screen resolution ─────────────────────
export RESOLUTION="${RESOLUTION:-1280x800x24}"

echo "[*] Display resolution : ${RESOLUTION}"
echo "[*] VNC port           : ${VNC_PORT:-5900}"
echo "[*] noVNC (browser)    : http://0.0.0.0:${NOVNC_PORT:-6080}"
echo ""
echo "[*] Open in browser → http://<your-vm-ip>:${NOVNC_PORT:-6080}"
echo ""

# ── Create log directory ──────────────────────────────────────
mkdir -p /var/log/supervisor

# ── Hand off to supervisord ───────────────────────────────────
exec /usr/bin/supervisord -c /etc/supervisor/supervisord.conf
