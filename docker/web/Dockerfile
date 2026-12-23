# 画面（社内向け・医療機関向け）の開発サーバ。TS-04: ビルドは Node.js 24 LTS（本番では動かさない）
# ビルドの context は src/web
FROM node:24-bookworm-slim@sha256:57701ab7c5e907b8a28c043c4ae5dad66156fc2016bc05602f07d688cf2c0202
WORKDIR /app
RUN chown node:node /app
USER node
COPY --chown=node:node package.json package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY --chown=node:node . .
CMD ["npm", "run", "dev:internal"]
