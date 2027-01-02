// 画面の型（PT-01〜14）の見本の一覧。型 1 つにつき代表の 1 画面。頁は型の枠が AppShell を持つ
import type { ReactNode } from "react";
import type { ShellSettings } from "../../parts/ShellProvider";
import type { CatalogPage } from "../types";
import { ACCOUNTING, ANONYMOUS, APPROVER, SALES } from "./common";
import {
  GuideErrorSample,
  LoginSample,
  MenuSample,
  OrderEntrySample,
  OrderViewSample,
  PasswordChangeSample,
  ProductEntrySample,
} from "./forms";
import {
  ApprovalSample,
  ImportErrorSample,
  MasterListSample,
  OrderListSample,
  PaymentSample,
  ReportSample,
  SendErrorSample,
} from "./lists";

const page = (path: string, title: string, element: ReactNode, shell: ShellSettings = SALES): CatalogPage => ({
  path,
  title,
  group: "画面の型",
  element,
  bare: true,
  shell,
});

export const patternPages: CatalogPage[] = [
  page("pt-01", "検索と一覧（受注検索・一覧）", <OrderListSample />),
  page("pt-02", "検索と一覧と選んだ 1 件（入金消込）", <PaymentSample />, ACCOUNTING),
  page("pt-03", "検索と一覧と一括の操作（送信エラー一覧）", <SendErrorSample />),
  page("pt-04", "対象を切り替える一覧（マスタ一覧）", <MasterListSample />),
  page("pt-05", "帳票の出力（帳票出力）", <ReportSample />),
  page("pt-06", "伝票型の登録（受注登録）", <OrderEntrySample />),
  page("pt-07", "照会（受注照会）", <OrderViewSample />),
  page("pt-08", "マスタの登録（商品マスタ登録）", <ProductEntrySample />),
  page("pt-09", "メニュー（社内）", <MenuSample />),
  page("pt-10", "ログイン", <LoginSample />, ANONYMOUS),
  page("pt-11", "取込エラーの再処理（取込エラー注文一覧）", <ImportErrorSample />),
  page("pt-12", "承認（保留受注承認）", <ApprovalSample />, APPROVER),
  page("pt-13", "本人の入力（パスワード変更）", <PasswordChangeSample />),
  page("pt-14", "案内（エラー案内）", <GuideErrorSample />),
];
