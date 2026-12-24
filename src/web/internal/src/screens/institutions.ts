// 医療機関と営業所を引く口（API-038・062）。どちらも後の周で作るので、引けないときは入れたコードのまま扱う
import { useEffect, useRef, useState } from "react";
import { institutionPicker, type CodeMatch, type CodePicker, type FieldOption } from "../../../shared";
import { ApiError, request } from "../../../shared/app/api";
import type { CodeList, InstitutionRow, Page } from "../../../shared/app/types";

async function search(query: Record<string, string | number | undefined>) {
  return request<Page<InstitutionRow>>("/api/internal/institutions", { query });
}

export async function lookupInstitution(input: string): Promise<CodeMatch | readonly CodeMatch[] | null> {
  const toMatch = (row: InstitutionRow) => ({ code: row.institution_code, name: row.institution_name });
  try {
    const exact = await search({ institution_code: input });
    if (exact.items.length > 0) return toMatch(exact.items[0]);
    const found = await search({ keyword: input, size: 20 });
    return found.items.length > 0 ? found.items.map(toMatch) : null;
  } catch (error) {
    // 引く口がまだ無いとき。存在は登録のときに API が確かめる
    if (error instanceof ApiError && (error.status === 404 || error.status === 403)) return { code: input, name: "" };
    throw error;
  }
}

type Picker = typeof institutionPicker;
type Condition = Picker["conditions"][number]["key"];
type Column = Picker["columns"][number]["key"];

export function institutionCodePicker(offices: readonly FieldOption[]): CodePicker<Condition, Column> {
  return {
    definition: institutionPicker,
    codeOf: (row) => String(row.institution_code),
    options: {
      institution_type: ["病院", "診療所", "調剤薬局"].map((v) => ({ value: v, label: v })),
      office_code: offices,
    },
    search: async (conditions, page) => {
      const found = await search({ ...conditions, page, size: 50 });
      return {
        total: found.total,
        rows: found.items.map((row) => ({
          id: row.institution_code,
          institution_code: row.institution_code,
          institution_name: row.institution_name,
          institution_type: row.institution_type ?? null,
          office_code: row.office_code ?? null,
          trade_status: row.trade_status ?? null,
        })),
      };
    },
  };
}

/** 営業所の選択肢。読めないときは null（コードを手で入れる） */
export function useOffices(): readonly FieldOption[] | null {
  const [offices, setOffices] = useState<readonly FieldOption[] | null>(null);
  const started = useRef(false);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    request<CodeList>("/api/internal/codes/sales-offices").then(
      (list) => setOffices(list.items.map((o) => ({ value: o.code, label: o.name }))),
      () => {},
    );
  }, []);
  return offices;
}
