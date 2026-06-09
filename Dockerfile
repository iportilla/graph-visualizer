# ─────────────────────────────────────────────────────────────
# Stage 1 – base system with display stack + Python
# ─────────────────────────────────────────────────────────────
FROM python:3.11-slim AS base

LABEL maintainer="graph-visualizer"
LABEL description="Neo4j-style graph visualizer — accessible via browser (noVNC)"

ENV DEBIAN_FRONTEND=noninteractive \
    DISPLAY=:99 \
    VNC_PORT=5900 \
    NOVNC_PORT=6080 \
    RESOLUTION=1280x800x24 \
    # noVNC path
    NOVNC_HOME=/opt/novnc

# ── System packages ──────────────────────────────────────────
RUN apt-get update && apt-get install -y --no-install-recommends \
    # Virtual framebuffer + window manager
    xvfb \
    openbox \
    # VNC server
    x11vnc \
    # Tkinter display libraries
    python3-tk \
    tk-dev \
    # noVNC dependencies
    wget \
    git \
    net-tools \
    # Process supervisor
    supervisor \
    # Fonts (needed so Tkinter text renders correctly)
    fonts-dejavu-core \
    && apt-get clean \
    && rm -rf /var/lib/apt/lists/*

# ── noVNC (browser VNC client) ────────────────────────────────
RUN git clone --depth 1 https://github.com/novnc/noVNC.git ${NOVNC_HOME} \
 && git clone --depth 1 https://github.com/novnc/websockify ${NOVNC_HOME}/utils/websockify \
 && ln -s ${NOVNC_HOME}/vnc.html ${NOVNC_HOME}/index.html

# ── Application ───────────────────────────────────────────────
WORKDIR /app
COPY graph_visualizer.py .

# ── Supervisor config ─────────────────────────────────────────
COPY config/supervisord.conf /etc/supervisor/conf.d/supervisord.conf

# ── Entrypoint ────────────────────────────────────────────────
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

# ── VNC password (default: "graphviz" — override via env) ─────
RUN mkdir -p /root/.vnc \
 && x11vnc -storepasswd graphviz /root/.vnc/passwd

EXPOSE ${NOVNC_PORT} ${VNC_PORT}

HEALTHCHECK --interval=15s --timeout=5s --start-period=10s --retries=3 \
    CMD curl -f http://localhost:${NOVNC_PORT}/index.html || exit 1

ENTRYPOINT ["/entrypoint.sh"]
