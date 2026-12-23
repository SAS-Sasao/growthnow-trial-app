# アプリ（画面と API・定時のジョブ・連携のワーカー）の手元の開発用イメージ。
# TS-03: ubuntu:24.04 を元にし、uv で Python 3.13 を入れる
# 元のイメージは digest で固定する（版の再現のため。上げるときはここと docker/web/Dockerfile・compose.yaml を書き換える）
FROM ghcr.io/astral-sh/uv:0.11.21@sha256:ff07b86af50d4d9391d9daf4ff89ce427bc544f9aae87057e69a1cc0aa369946 AS uv
FROM node:24-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202 AS node

FROM ubuntu:24.04@sha256:541f4bc68ba6724c7bbf055e3f8e9fd1be134f690a5521a22e7904249ed82f09 AS base
ENV DEBIAN_FRONTEND=noninteractive \
    UV_PYTHON_INSTALL_DIR=/opt/python \
    UV_PYTHON=3.13 \
    UV_LINK_MODE=copy \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    UV_PROJECT_ENVIRONMENT=/opt/venv \
    LANG=C.UTF-8
# libpango・libharfbuzz-subset と fonts-noto-cjk は帳票（TS-08 WeasyPrint）に要る OS の部品と日本語のフォント
RUN apt-get update \
 && apt-get install -y --no-install-recommends ca-certificates curl tzdata \
      libpango-1.0-0 libpangoft2-1.0-0 libharfbuzz-subset0 fonts-noto-cjk \
 && rm -rf /var/lib/apt/lists/*
COPY --from=uv /uv /usr/local/bin/uv
RUN uv python install 3.13 \
 && ln -s "$(uv python find 3.13)" /usr/local/bin/python

# 開発の道具入り（.devcontainer で使う。画面のビルド・テスト・見かけの検査）
FROM base AS dev
ENV PLAYWRIGHT_BROWSERS_PATH=/opt/ms-playwright
# libatomic1 は Node.js（画面のビルドと Playwright の中の node）に要る
RUN apt-get update \
 && apt-get install -y --no-install-recommends git openssh-client postgresql-client libatomic1 \
      libreoffice-writer libreoffice-calc libreoffice-impress \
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
ENV PYTHONPATH=/app/src \
    PATH=/opt/venv/bin:$PATH
# 依存は pyproject.toml と uv.lock のとおりに build で入る（開発の道具の群は入れない）
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY src/growthnow_trial src/growthnow_trial
USER ubuntu
EXPOSE 8000
CMD ["uvicorn", "growthnow_trial.adapter.web_api.app:app", "--host", "0.0.0.0", "--port", "8000"]
