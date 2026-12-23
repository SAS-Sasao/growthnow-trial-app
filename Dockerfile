# アプリ（画面と API・定時のジョブ・連携のワーカー）の手元の開発用イメージ。
# TS-03: ubuntu:24.04 を元にし、uv で Python 3.13 を入れる
FROM ghcr.io/astral-sh/uv:0.11.21 AS uv
FROM node:24-bookworm-slim AS node

FROM ubuntu:24.04 AS base
ENV DEBIAN_FRONTEND=noninteractive \
    UV_PYTHON_INSTALL_DIR=/opt/python \
    UV_PYTHON=3.13 \
    UV_LINK_MODE=copy \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    LANG=C.UTF-8
# postgresql-client は仮の /health（psql で select 1）と手元の調べ物に使う
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl postgresql-client tzdata \
 && rm -rf /var/lib/apt/lists/*
COPY --from=uv /uv /usr/local/bin/uv
RUN uv python install 3.13 \
 && ln -s "$(uv python find 3.13)" /usr/local/bin/python

# 開発の道具入り（.devcontainer で使う。画面のビルド・テスト・見かけの検査）
FROM base AS dev
ENV UV_PROJECT_ENVIRONMENT=/opt/venv \
    PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright
RUN apt-get update \
 && apt-get install -y --no-install-recommends git openssh-client \
      libreoffice-writer libreoffice-calc libreoffice-impress fonts-noto-cjk \
 && rm -rf /var/lib/apt/lists/*
COPY --from=node /usr/local/bin/node /usr/local/bin/node
COPY --from=node /usr/local/lib/node_modules /usr/local/lib/node_modules
RUN ln -s ../lib/node_modules/npm/bin/npm-cli.js /usr/local/bin/npm \
 && ln -s ../lib/node_modules/npm/bin/npx-cli.js /usr/local/bin/npx
WORKDIR /workspace
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-install-project \
 && /opt/venv/bin/playwright install --with-deps chromium \
 && chown -R ubuntu:ubuntu /opt/venv
USER ubuntu

# 起動の確認用のアプリ（仮の /health だけ。実装チームが置き換える）
FROM base AS app
WORKDIR /app
ENV PYTHONPATH=/app/src
COPY src/growthnow_trial src/growthnow_trial
USER ubuntu
EXPOSE 8000
CMD ["python", "-m", "growthnow_trial.adapter.web_api.app"]
