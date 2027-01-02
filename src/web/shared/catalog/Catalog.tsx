// 部品の見本（開発のサーバだけで開く）。/catalog は目次、/catalog/{path} が 1 画面ずつ
import { Link, Route, Routes, useLocation } from "react-router";
import { AppShell } from "../parts/AppShell";
import { ShellProvider } from "../parts/ShellProvider";
import { basePages } from "./base";
import { patternPages } from "./patterns";
import { ANONYMOUS } from "./patterns/common";
import { tablePages } from "./tables";
import type { CatalogPage } from "./types";
import styles from "./Catalog.module.css";

/** pa-01 → PA-01。部品と型の番号を持たない頁は空 */
function numberOf(path: string): string {
  return /^p[at]-\d+$/.test(path) ? path.toUpperCase() : "";
}

function Contents({ pages }: { pages: readonly CatalogPage[] }) {
  const groups = [...new Set(pages.map((p) => p.group))];
  return (
    <div className={styles.frame}>
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">区切り</th>
            <th scope="col">見本</th>
            <th scope="col">番号</th>
          </tr>
        </thead>
        {groups.map((group) => {
          const members = pages.filter((p) => p.group === group);
          return (
            <tbody key={group}>
              {members.map((page, i) => (
                <tr key={page.path}>
                  {i === 0 && (
                    <th scope="rowgroup" rowSpan={members.length} className={styles.group}>
                      {group}
                    </th>
                  )}
                  <td>
                    <Link className={styles.entry} to={`/catalog/${page.path}`}>
                      {page.title}
                    </Link>
                  </td>
                  <td className={styles.number}>{numberOf(page.path)}</td>
                </tr>
              ))}
            </tbody>
          );
        })}
      </table>
    </div>
  );
}

export default function Catalog() {
  const pages = [...basePages, ...tablePages, ...patternPages];
  const { pathname } = useLocation();
  const current = pages.find((page) => pathname.endsWith(`/catalog/${page.path}`));
  // 上位で 1 回だけ置く。頁を移っても同じ土台なので、メニューの開閉が残る
  return (
    <ShellProvider {...(current?.shell ?? ANONYMOUS)}>
      <Routes>
        <Route
          index
          element={
            <AppShell title="部品の見本">
              <Contents pages={pages} />
            </AppShell>
          }
        />
        {pages.map((page) => (
          <Route
            key={page.path}
            path={page.path}
            element={
              page.bare ? (
                <div key={page.path}>{page.element}</div>
              ) : (
                <AppShell key={page.path} title={page.title}>
                  <p className={styles.back}>
                    <Link to="/catalog">見本の目次へ</Link>
                    <span className={styles.number}>{numberOf(page.path)}</span>
                  </p>
                  {page.element}
                </AppShell>
              )
            }
          />
        ))}
      </Routes>
    </ShellProvider>
  );
}
