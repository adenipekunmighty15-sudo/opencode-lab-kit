# syntax=docker/dockerfile:1
# Isolated, on-demand Kali Linux MCP server for authorized lab work only.
FROM kalilinux/kali-rolling:latest

LABEL org.opencontainers.image.title="kali-mcp-lab" \
      org.opencontainers.image.description="Authorized-lab-only Kali Linux MCP server" \
      org.opencontainers.image.licenses="MIT"

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

# Curated, non-interactive security utilities for authorized lab diagnostics.
# No Docker CLI, no credential tools, no remote-access daemons are installed.
RUN apt-get update && apt-get install -y --no-install-recommends \
        python3 \
        python3-venv \
        python3-pip \
        ca-certificates \
        curl \
        nmap \
        openssl \
        iproute2 \
        procps \
        net-tools \
        nikto \
        sslscan \
        whatweb \
        jq \
    && rm -rf /var/lib/apt/lists/*

# Create an unprivileged runtime user and a root-owned Python virtualenv.
RUN groupadd --system kalimcp \
    && useradd --system --gid kalimcp --home-dir /nonexistent --no-create-home --shell /usr/sbin/nologin kalimcp \
    && python3 -m venv /opt/venv \
    && /opt/venv/bin/pip install --no-cache-dir --upgrade pip

WORKDIR /app
COPY requirements.txt /app/requirements.txt
RUN /opt/venv/bin/pip install --no-cache-dir -r /app/requirements.txt

COPY server.py /app/server.py
RUN chown -R root:kalimcp /app && chmod -R a+rX /app \
    && chmod 755 /opt/venv/bin/python

# Drop privileges: the MCP server never runs as root (nmap uses non-root -sT).
USER kalimcp

# Default transport is stdio (used by OpenCode local MCP and Docker MCP Gateway).
# Optionally pass --transport streamable-http --host 0.0.0.0 --port 8000.
EXPOSE 8000

STOPSIGNAL SIGTERM

ENTRYPOINT ["/opt/venv/bin/python", "/app/server.py"]
CMD ["--transport", "stdio"]
