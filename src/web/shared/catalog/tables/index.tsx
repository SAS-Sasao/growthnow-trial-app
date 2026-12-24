// 部品の見本（PA-02〜06・13・18・20〜22）の一覧
import type { CatalogPage } from "../types";
import {
  BarcodeSample,
  CodeFieldSample,
  DataTableSample,
  DetailPaneSample,
  ExportSample,
  FileImportSample,
  JobStatusSample,
  LinesTableSample,
  PickerSample,
  SearchPanelSample,
} from "./samples";

export const tablePages: CatalogPage[] = [
  { path: "pa-02", title: "一覧の表", group: "一覧と検索", element: <DataTableSample /> },
  { path: "pa-03", title: "検索条件", group: "一覧と検索", element: <SearchPanelSample /> },
  { path: "pa-06", title: "探して選ぶ小窓", group: "一覧と検索", element: <PickerSample /> },
  { path: "pa-22", title: "選んだ 1 件の区画", group: "一覧と検索", element: <DetailPaneSample /> },
  { path: "pa-04", title: "明細の入力の表", group: "入力", element: <LinesTableSample /> },
  { path: "pa-05", title: "コードで名前を引く欄", group: "入力", element: <CodeFieldSample /> },
  { path: "pa-18", title: "バーコードの読み取り", group: "入力", element: <BarcodeSample /> },
  { path: "pa-13", title: "CSV と PDF の出力", group: "出力と取り込み", element: <ExportSample /> },
  { path: "pa-20", title: "ファイルの取り込み", group: "出力と取り込み", element: <FileImportSample /> },
  { path: "pa-21", title: "処理の状況", group: "出力と取り込み", element: <JobStatusSample /> },
];
