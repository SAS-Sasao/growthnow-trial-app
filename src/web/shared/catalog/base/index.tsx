// 土台・部品（PA-01・07〜12・14〜17・19・24〜26）・状態の見本の一覧
import type { CatalogPage } from "../types";
import { EntryFormSample, NoticeTextSample, SearchLabelSample, SectionSample, TextBlockSample } from "./entry";
import { Formats, Messages, Statuses, Tokens } from "./foundations";
import { FavoritesSample, MenuRowsSample, PasswordFieldSample, SectionTabsSample } from "./menu";
import { MessageWindowSample } from "./windows";
import {
  ActionBarSample,
  AppShellSample,
  CalendarSample,
  ConflictSample,
  FieldListSample,
  FieldSample,
  FormatPartSample,
  GuideSample,
  LoadingSample,
  MessageSample,
  NoticeCountSample,
  PermittedSample,
  StatusPartSample,
} from "./parts";
import { FirstPasswordHelp, FirstPasswordOther, FirstPasswordState, RESTRICTED } from "./password";
import { RetainedState } from "./retained";
import { ConfirmState,ConflictState, DisabledState, EmptyState, ErrorState, LimitRowsState, LimitState, LoadingState } from "./states";

export const basePages: CatalogPage[] = [
  { path: "tokens", title: "色・字・余白", group: "土台", element: <Tokens /> },
  { path: "formats", title: "金額・日付・番号の表し方", group: "土台", element: <Formats /> },
  { path: "messages", title: "共通の知らせの文", group: "土台", element: <Messages /> },
  { path: "statuses", title: "状態の印", group: "土台", element: <Statuses /> },
  { path: "pa-15", title: "入力の欄", group: "入力", element: <FieldSample /> },
  { path: "entry-form", title: "本人の入力のまとまり", group: "入力", element: <EntryFormSample /> },
  { path: "search-label", title: "検索条件（言葉を替える形）", group: "入力", element: <SearchLabelSample /> },
  { path: "section", title: "区画の区切り", group: "表示", element: <SectionSample /> },
  { path: "text-block", title: "読むための文", group: "表示", element: <TextBlockSample /> },
  { path: "notice-text", title: "知らせの件数（画面の文言）", group: "操作と知らせ", element: <NoticeTextSample /> },
  { path: "pa-09", title: "書式", group: "表示", element: <FormatPartSample /> },
  { path: "pa-10", title: "区分の値", group: "表示", element: <StatusPartSample /> },
  { path: "calendar-table", title: "日ごとの暦の表", group: "表示", element: <CalendarSample /> },
  { path: "pa-16", title: "項目の表示", group: "表示", element: <FieldListSample /> },
  { path: "pa-19", title: "案内の区画", group: "表示", element: <GuideSample /> },
  { path: "pa-01", title: "操作の帯", group: "操作と知らせ", element: <ActionBarSample /> },
  { path: "pa-07", title: "画面の中の知らせ", group: "操作と知らせ", element: <MessageSample /> },
  { path: "pa-23", title: "メッセージの窓", group: "操作と知らせ", element: <MessageWindowSample /> },
  { path: "pa-08", title: "同時に操作したときの扱い", group: "操作と知らせ", element: <ConflictSample /> },
  { path: "pa-11", title: "読み込み中", group: "操作と知らせ", element: <LoadingSample /> },
  { path: "pa-12", title: "権限での出し分け", group: "操作と知らせ", element: <PermittedSample /> },
  { path: "pa-17", title: "知らせの件数", group: "操作と知らせ", element: <NoticeCountSample /> },
  { path: "pa-14", title: "見出しとメニュー", group: "画面の骨組み", element: <AppShellSample />, bare: true },
  { path: "pa-24", title: "メニューの行", group: "画面の骨組み", element: <MenuRowsSample /> },
  { path: "pa-25", title: "よく使う機能", group: "画面の骨組み", element: <FavoritesSample /> },
  { path: "pa-27", title: "区画のタブ", group: "画面の骨組み", element: <SectionTabsSample /> },
  { path: "pa-26", title: "パスワードの欄", group: "入力", element: <PasswordFieldSample /> },
  { path: "state-empty", title: "探した結果が無いとき", group: "状態", element: <EmptyState /> },
  { path: "state-limit", title: "件数が上限を超えたとき", group: "状態", element: <LimitState /> },
  { path: "state-limit-rows", title: "上限を超えても行を出す一覧", group: "状態", element: <LimitRowsState /> },
  { path: "state-first-password", title: "仮のパスワードの間", group: "状態", element: <FirstPasswordState />, bare: true, shell: RESTRICTED },
  { path: "state-first-password-help", title: "仮のパスワードの間の問合せ窓口", group: "状態", element: <FirstPasswordHelp />, bare: true, shell: RESTRICTED },
  { path: "state-first-password-other", title: "仮のパスワードの間のほかの画面", group: "状態", element: <FirstPasswordOther />, bare: true, shell: RESTRICTED },
  { path: "state-retained", title: "検索条件の保持", group: "状態", element: <RetainedState /> },
  { path: "state-loading",title: "読み込んでいるとき", group: "状態", element: <LoadingState /> },
  { path: "state-error", title: "失敗と入力の誤り", group: "状態", element: <ErrorState /> },
  { path: "state-confirm", title: "取り消す前の確認", group: "状態", element: <ConfirmState /> },
  { path: "state-conflict", title: "他の人が先に更新したとき", group: "状態", element: <ConflictState /> },
  { path: "state-disabled", title: "押せない操作", group: "状態", element: <DisabledState /> },
];
