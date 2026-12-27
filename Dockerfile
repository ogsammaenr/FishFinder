ARG PYTHON_VERSION=3.11

# =============================================================================
# Base stage: Debian Bookworm (glibc), geospatial/oceanography C libs,
# agentic CLI tools, uv, non-root user (no sudo), and Antigravity CLI (agy).
# =============================================================================
FROM python:${PYTHON_VERSION}-slim-bookworm AS base

ARG UID=1000
ARG GID=1000
ARG USERNAME=dev

ENV DEBIAN_FRONTEND=noninteractive \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON_DOWNLOADS=never \
    HOME=/home/${USERNAME} \
    PATH="/home/${USERNAME}/.local/bin:/opt/venv/bin:/usr/local/sbin:/usr/local/bin:/usr/sbin:/usr/bin:/sbin:/bin"

# System runtime libraries (GDAL/PROJ CLI & runtime, GEOS, NetCDF, OpenMP) + agentic CLI tools.
# Intentionally excludes sudo for non-root privilege isolation.
RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt,sharing=locked \
    rm -f /etc/apt/apt.conf.d/docker-clean \
    && apt-get update \
    && apt-get install -y --no-install-recommends \
        ca-certificates \
        curl \
        fd-find \
        gdal-bin \
        git \
        jq \
        less \
        libgeos-c1v5 \
        libgomp1 \
        libnetcdf19 \
        make \
        nano \
        openssh-client \
        procps \
        proj-bin \
        proj-data \
        ripgrep \
        tini \
        tmux \
        vim-tiny \
    && ln -sf /usr/bin/fdfind /usr/local/bin/fd

# Install uv package manager
COPY --from=ghcr.io/astral-sh/uv:latest /uv /uvx /usr/local/bin/

# Create non-root user matching host UID/GID and prepare writable directories
RUN groupadd --gid "${GID}" "${USERNAME}" \
    && useradd --uid "${UID}" --gid "${GID}" --create-home --shell /bin/bash "${USERNAME}" \
    && mkdir -p \
        "/home/${USERNAME}/.local/bin" \
        "/home/${USERNAME}/.gemini" \
        "/home/${USERNAME}/.cache" \
        "/opt/venv" \
        "/opt/deps" \
        "/workspace" \
        "/data" \
    && chown -R "${UID}:${GID}" \
        "/home/${USERNAME}" \
        "/opt/venv" \
        "/opt/deps" \
        "/workspace" \
        "/data"

USER ${USERNAME}

# Install Antigravity CLI (agy) into ~/.local/bin/agy as non-root user
RUN curl -fsSL https://antigravity.google/cli/install.sh | bash \
    && agy --version

WORKDIR /opt/deps
COPY --chown=${UID}:${GID} pyproject.toml uv.lock ./

EXPOSE 8888 5000 6006
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["bash"]

# =============================================================================
# CPU target: PyTorch CPU wheels + full marine/GIS/ML stack (smaller & faster)
# =============================================================================
FROM base AS cpu

ARG UID=1000
ARG GID=1000
ARG USERNAME=dev

RUN --mount=type=cache,target=/home/${USERNAME}/.cache/uv,uid=${UID},gid=${GID} \
    UV_HTTP_TIMEOUT=300 UV_HTTP_RETRIES=10 UV_CONCURRENT_DOWNLOADS=4 \
    uv sync --frozen --no-install-project --no-dev --extra cpu

RUN printf '\n# Keep virtualenv and user binaries on PATH for login/interactive shells\nexport VIRTUAL_ENV=/opt/venv\nexport PATH="/home/%s/.local/bin:/opt/venv/bin:$PATH"\n' "${USERNAME}" \
    | tee -a "/home/${USERNAME}/.profile" "/home/${USERNAME}/.bashrc" >/dev/null

WORKDIR /workspace

# =============================================================================
# GPU target (default): PyTorch CUDA 12.6 wheels + full marine/GIS/ML stack
# Works on NVIDIA GPUs with `--gpus all` and falls back to CPU without it.
# =============================================================================
FROM base AS gpu

ARG UID=1000
ARG GID=1000
ARG USERNAME=dev

RUN --mount=type=cache,target=/home/${USERNAME}/.cache/uv,uid=${UID},gid=${GID} \
    UV_HTTP_TIMEOUT=300 UV_HTTP_RETRIES=10 UV_CONCURRENT_DOWNLOADS=4 \
    uv sync --frozen --no-install-project --no-dev --extra cu126

RUN printf '\n# Keep virtualenv and user binaries on PATH for login/interactive shells\nexport VIRTUAL_ENV=/opt/venv\nexport PATH="/home/%s/.local/bin:/opt/venv/bin:$PATH"\n' "${USERNAME}" \
    | tee -a "/home/${USERNAME}/.profile" "/home/${USERNAME}/.bashrc" >/dev/null

WORKDIR /workspace
