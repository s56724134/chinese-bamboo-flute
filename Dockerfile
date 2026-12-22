# 開發容器：Python 3.11、FFmpeg、LilyPond、uv。
# Python 3.11 是為了避開 Basic Pitch（TensorFlow）在 3.12 上的相容性風險。
FROM python:3.11-slim-bookworm

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg lilypond \
    && rm -rf /var/lib/apt/lists/*

COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /uvx /usr/local/bin/

# 以 UID/GID 1000 執行，讓掛載資料夾中產生的檔案在主機上屬於使用者。
ARG UID=1000
ARG GID=1000
RUN groupadd --gid ${GID} dev \
    && useradd --uid ${UID} --gid ${GID} --create-home dev \
    && mkdir -p /home/dev/.cache/uv \
    && chown -R dev:dev /home/dev/.cache

# 使用映像檔內的 Python，不讓 uv 另外下載。
ENV UV_PYTHON_DOWNLOADS=never \
    UV_PYTHON=/usr/local/bin/python3.11 \
    UV_LINK_MODE=copy

USER dev
WORKDIR /workspace
