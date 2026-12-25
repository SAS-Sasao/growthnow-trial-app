// SC-06 請求の設定の区画。法人一括の請求先を選んだときは、請求先の締め日区分を写して表示だけにする
import { useEffect, useRef, useState } from "react";
import { CheckField, CodeField, FieldGrid, FieldList, Section, SelectField, choicesOf } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import type { Page } from "../../../../shared/app/types";
import type { PartProps } from "./InstitutionBasic";
import { billingCodePicker, lookupBilling } from "./masterLookups";
import { CLOSING_DAY_TYPES, type BillingListRow } from "./masterTypes";

/** 読むだけの区画で出す請求先の名前。引けない役割は呼ばない */
function useBillingName(code: string, allowed: boolean): string {
  const [row, setRow] = useState<BillingListRow | null>(null);
  useEffect(() => {
    if (!allowed || !code) return;
    let alive = true;
    request<Page<BillingListRow>>("/api/internal/billing-parties", { query: { billing_code: code } }).then(
      (found) => alive && setRow(found.items[0] ?? null),
      () => {},
    );
    return () => {
      alive = false;
    };
  }, [code, allowed]);
  return row?.billing_code === code ? row.billing_name : "";
}

export function BillingSection({ form, set, editable, showErrors, errors, canRead }: PartProps & { canRead: boolean }) {
  const rows = useRef(new Map<string, BillingListRow>());
  const [party, setParty] = useState<BillingListRow | null>(null);
  const name = useBillingName(form.billing, canRead && !editable);
  const corporate = party?.billing_code === form.billing && party?.billing_type === "法人一括";

  if (!editable) {
    return (
      <Section title="請求の設定">
        <FieldList
          items={[
            { label: "請求先", value: `${form.billing} ${name}`.trim() },
            { label: "締め日区分", value: form.closing },
            { label: "請求書郵送要否", value: form.invoiceMail ? "はい" : "いいえ" },
            { label: "ロット番号記載要否", value: form.lotOnInvoice ? "はい" : "いいえ" },
          ]}
        />
      </Section>
    );
  }
  return (
    <Section title="請求の設定">
      <FieldGrid>
        <CodeField
          label="請求先"
          subject="請求先"
          required
          showErrors={showErrors}
          error={errors.billing_code}
          value={form.billing}
          onChange={(billing) => set({ billing })}
          lookup={lookupBilling((row) => rows.current.set(row.billing_code, row))}
          picker={billingCodePicker}
          onResolved={(match) => {
            const row = match ? (rows.current.get(match.code) ?? null) : null;
            setParty(row);
            if (row?.billing_type === "法人一括" && row.closing_day_type) set({ closing: row.closing_day_type });
          }}
        />
        <SelectField
          label="締め日区分"
          required
          disabled={corporate}
          hint={corporate ? "請求先の締め日区分です。変えるときは請求先マスタ登録で変えます。" : undefined}
          error={errors.closing_day_type}
          options={choicesOf(CLOSING_DAY_TYPES)}
          value={form.closing}
          onChange={(closing) => set({ closing })}
        />
        <CheckField label="請求書郵送要否" checked={form.invoiceMail} onChange={(invoiceMail) => set({ invoiceMail })} />
        <CheckField label="ロット番号記載要否" checked={form.lotOnInvoice} onChange={(lotOnInvoice) => set({ lotOnInvoice })} />
      </FieldGrid>
    </Section>
  );
}
