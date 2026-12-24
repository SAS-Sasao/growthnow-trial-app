// 社内向け（internal）と医療機関向け（portal）の 2 つのビルド（TS-04・ADR-003）。--mode で選ぶ。
// 片方の画面のコードをもう片方に含めない（ディレクトリを分ける）
import react from "@vitejs/plugin-react";
import { fileURLToPath } from "node:url";
import { defineConfig } from "vite";

const PORTS = { internal: 5173, portal: 5174 } as const;

export default defineConfig(({ mode }) => {
  if (mode !== "internal" && mode !== "portal") {
    throw new Error("--mode internal か --mode portal を指定する");
  }
  const api = process.env.API_PROXY_TARGET ?? "http://127.0.0.1:18000";
  return {
    root: fileURLToPath(new URL(`./${mode}`, import.meta.url)),
    plugins: [react()],
    build: {
      outDir: fileURLToPath(new URL(`./dist/${mode}`, import.meta.url)),
      emptyOutDir: true,
    },
    server: {
      // コンテナの中では全ての口で受ける。手元に出すのは compose.yaml の 127.0.0.1 だけ
      host: process.env.API_PROXY_TARGET ? "0.0.0.0" : "127.0.0.1",
      port: PORTS[mode],
      strictPort: true,
      proxy: { "/api": api, "/health": api },
      // root の外にある共有の部品（src/web/shared）を開発のサーバが返せるようにする
      fs: { allow: [fileURLToPath(new URL(".", import.meta.url))] },
    },
  };
});
