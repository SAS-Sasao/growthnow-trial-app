// 見本の 1 頁。base・tables・patterns の 3 つの配列を Catalog.tsx が束ねる
import type { ReactNode } from "react";
import type { ShellSettings } from "../parts/ShellProvider";

export interface CatalogPage {
  /** /catalog/ の後ろ（pa-01・pt-01・state-empty）。目次の小さい番号はここから出す */
  path: string;
  /** 業務の言葉の名前（番号は入れない）。見出し（h1）と画面の題になる */
  title: string;
  /**
   * 目次の表の区切り。同じ言葉の頁がまとまる。base は「土台」「入力」「表示」「操作と知らせ」「画面の骨組み」「状態」を使う。
   * ほかの配列は「一覧と検索」「画面の型」など
   */
  group: string;
  element: ReactNode;
  /** この頁の利用者とメニュー。省くとログインの前の形 */
  shell?: ShellSettings;
  /**
   * true は AppShell で包まない（頁が自分で AppShell や型の枠を持つ）。h1 は頁の中に 1 つだけ置く。
   * false の頁の element は main の直下に並ぶ（ActionBar は最後に直下へ置く）
   */
  bare?: boolean;
}
