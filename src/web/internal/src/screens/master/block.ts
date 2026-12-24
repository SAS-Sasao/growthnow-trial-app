// SC-06 の区画のまとまりが画面と受け渡す形
import type { ReactNode } from "react";
import type { Action } from "../../../../shared";
import type { ApiError } from "../../../../shared/app/api";
import type { ScreenText } from "../../../../shared/app/failure";
import type { InstitutionDetail } from "./masterTypes";

export type Texts = Readonly<Record<string, ScreenText>>;

export interface BlockContext {
  code: string;
  /** null は新しい医療機関 */
  detail: InstitutionDetail | null;
  busy: boolean;
  /**
   * API を 1 回呼び、返った文を知らせて読み直す。block は API の項目の誤りを出す区画、
   * texts はその操作の誤りの文、after は成功の後の入れ直し
   */
  operate: (block: string, run: () => Promise<string>, texts?: Texts | ((error: ApiError) => Texts), after?: () => void) => void;
  /** その区画の操作で API が返した項目ごとの誤り */
  errorsOf: (block: string) => Readonly<Record<string, string>>;
  /** 画面の確認で誤りがあったとき */
  invalid: () => void;
}

export interface Block {
  view: ReactNode;
  actions: Action[];
  dirty: boolean;
}

export const institutionUrl = (code: string, path = "") => `/api/internal/institutions/${encodeURIComponent(code)}${path}`;
