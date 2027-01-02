// コードの一覧（API-062）。読めないときは空で、値はコードのまま出す
import { useEffect, useState } from "react";
import type { FieldOption } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import type { CodeItem } from "./masterTypes";

export type CodeKind =
  "sales-offices" | "distribution-centers" | "device-classes" | "license-types" | "tax-categories" | "employees";

/** 読み終わる前の一覧。読めなかったとき（空）と見分ける */
const LOADING: readonly CodeItem[] = [];

export function useCodes(kind: CodeKind): readonly CodeItem[] {
  const [items, setItems] = useState<readonly CodeItem[]>(LOADING);
  useEffect(() => {
    let alive = true;
    request<{ items: CodeItem[] }>(`/api/internal/codes/${kind}`).then(
      (list) => alive && setItems(list.items),
      () => alive && setItems([]),
    );
    return () => {
      alive = false;
    };
  }, [kind]);
  return items;
}

export const nameOf = (items: readonly CodeItem[], code: string | null | undefined): string =>
  code ? (items.find((item) => item.code === code)?.name ?? code) : "";

/** システムが採る 36 桁の識別子。画面には出さない（DC-257） */
const INTERNAL_ID = /^[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}$/i;

/** 人は決まっているのに、氏名を引けないとき。まだ居ない（承認の前の「－」）のと見分ける */
const UNNAMED = "氏名不明";

/** 利用者 ID（確認者・設定者・入力者・承認者）から社員の氏名。一覧を読み終わるまでは空にする。バッチの行は BATCH のまま出す */
export const userNameOf = (items: readonly CodeItem[], userId: string | null | undefined): string => {
  if (!userId) return "";
  const name = items.find((item) => item.user_id === userId)?.name;
  if (name !== undefined || !INTERNAL_ID.test(userId)) return name ?? userId;
  return items === LOADING ? "" : UNNAMED;
};

/** 選択肢。使えないコードは出さないが、今の値は残す */
export function optionsOf(items: readonly CodeItem[], current = ""): FieldOption[] {
  const options = items
    .filter((item) => item.active !== false || item.code === current)
    .map((item) => ({ value: item.code, label: item.name }));
  return current && !options.some((o) => o.value === current)
    ? [...options, { value: current, label: current }]
    : options;
}
