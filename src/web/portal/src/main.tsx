// 起動の確認用の画面（医療機関向け）。業務の画面は実装チームが足す
import { lazy, StrictMode, Suspense } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Link, Route, Routes } from "react-router";
import "../../shared/styles/base.css";

document.documentElement.dataset.side = "portal";

// 部品の見本は開発のサーバだけ。本番のビルドでは条件が偽になり、読み込みごと落ちる
const Catalog = import.meta.env.DEV ? lazy(() => import("../../shared/catalog/Catalog")) : null;

function Start() {
  return (
    <main>
      <p>販売管理（医療機関向け）。起動の確認用の画面</p>
      {Catalog && (
        <p>
          <Link to="/catalog">部品の見本</Link>
        </p>
      )}
    </main>
  );
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        {Catalog && (
          <Route
            path="/catalog/*"
            element={
              <Suspense>
                <Catalog />
              </Suspense>
            }
          />
        )}
        <Route path="*" element={<Start />} />
      </Routes>
    </BrowserRouter>
  </StrictMode>,
);
