// SC-06 の区画のまとまりが画面と受け渡す形
import type { ReactNode } from "react";
import type { Action } from "../../../../shared";
import type { ApiError } from "../../../../shared/app/api";
import type { ScreenText } from "../../../../shared/app/failure";
import type { InstitutionDetail } from "./masterTypes";
import type { Done } from "./useRecord";

export type Texts = Readonly<Record<string, ScreenText>>;

export interface BlockContext {
  code: string;
  /** null は新しい医療機関 */
  detail: InstitutionDetail | null;
  busy: boolean;
  /**
   * API を 1 回呼び、返った文を知らせて読み直す。action は操作の名前（ボタンと同じ。保存するタブは screen/SectionTabs.ts の表で決まる）、
   * texts はその操作の誤りの文、after は成功の後の入れ直し
   */
  operate: (
    action: string,
    run: () => Promise<string | Done>,
    texts?: Texts | ((error: ApiError) => Texts),
    after?: () => Promise<unknown> | void,
  ) => void;
  /** そのタブを保存する操作で API が返した項目ごとの誤り */
  errorsOf: (tab: string) => Readonly<Record<string, string>>;
  /** 画面の確認で誤りがあったとき。action は押した操作の名前 */
  invalid: (action: string) => void;
  /** 登録できた医療機関を、続けて読んで変更で開く */
  openCreated: (code: string) => void;
  /** 変わった所が無いので送らなかったとき */
  unchanged: () => void;
  /** 直した項目の、API が返した誤りを消す。tab は直した欄のあるタブ */
  fix: (tab: string, names: readonly string[]) => void;
}

/** 1 つのタブの中身 */
export interface TabSection {
  /** タブの名前（screen/SectionTabs.ts の表と同じ） */
  tab: string;
  view: ReactNode;
  /** 保存していない入力がある */
  dirty: boolean;
  /** 押した操作で分かった誤りのうち、まだ直していない数 */
  errors: number;
  /** 表のあるタブで選んでいる行 */
  row?: string;
  /** 「読み直す」を押した後、入れかけを捨てて読んだ値にする */
  revert: () => void;
}

export interface Block {
  sections: readonly TabSection[];
  /** どれを帯に出すかは、開いているタブで画面が決める */
  actions: Action[];
}

export const institutionUrl = (code: string, path = "") =>
  `/api/internal/institutions/${encodeURIComponent(code)}${path}`;

/** 誤りのある項目の数。画面の確認（found）は操作を押した後だけ、API が返した誤り（returned）はいつも数える */
export function countWrong(
  returned: Readonly<Record<string, string>>,
  asked: boolean,
  found: Readonly<Record<string, boolean>>,
): number {
  return Object.entries(found).filter(([name, wrong]) => (asked && wrong) || Boolean(returned[name])).length;
}
