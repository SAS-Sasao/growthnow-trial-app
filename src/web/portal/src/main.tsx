// 起動の確認用の空の画面（医療機関向け）。実装チームが置き換える
import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter, Route, Routes } from "react-router";

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter>
      <Routes>
        <Route path="*" element={<p>販売管理（医療機関向け）。起動の確認用の画面</p>} />
      </Routes>
    </BrowserRouter>
  </StrictMode>,
);
