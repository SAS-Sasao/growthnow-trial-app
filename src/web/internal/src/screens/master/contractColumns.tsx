// 契約単価の一覧の列（SC-08 の一覧と履歴・SC-21 の契約単価のタブ）。画面は列を選んで並べる。単価は小数 2 桁
import { StatusMark, formatDate, formatDateTime, formatMoney } from "../../../../shared";
import type { ContractRow } from "./contractData";
import { endDateOf } from "./edits";
import type { Columns } from "./listCommon";

type NameOf = (userId: string | null | undefined) => string | undefined;

const price = (value: ContractRow["standard_price"]) => formatMoney(value, { decimals: 2 });

export function contractColumns(nameOf: NameOf) {
  return {
    institutionCode: { key: "institution_code", header: "医療機関", width: 110, mono: true, render: (r) => r.institution_code },
    institutionName: { key: "institution_name", header: "医療機関名", width: 200, render: (r) => r.institution_name ?? r.institution_code },
    productCode: { key: "product_code", header: "商品", width: 110, mono: true, render: (r) => r.product_code },
    productName: { key: "product_name", header: "商品名", width: 200, render: (r) => r.product_name ?? r.product_code },
    validFrom: { key: "valid_from", header: "適用開始日", width: 110, render: (r) => formatDate(r.valid_from) },
    validTo: { key: "valid_to", header: "適用終了日", width: 110, render: (r) => formatDate(endDateOf(r.valid_to)) },
    contractPrice: { key: "contract_price", header: "契約単価", width: 120, align: "end", render: (r) => price(r.contract_price) },
    standardPrice: { key: "standard_price", header: "標準単価", width: 120, align: "end", render: (r) => price(r.standard_price) },
    status: { key: "approval_status", header: "承認状態", width: 110, render: (r) => <StatusMark kind="承認状態" status={r.approval_status} /> },
    enteredBy: { key: "entered_by", header: "入力者", width: 130, render: (r) => nameOf(r.entered_by) },
    approvedBy: { key: "approved_by", header: "承認者", width: 130, render: (r) => nameOf(r.approved_by) },
    approvedAt: { key: "approved_at", header: "承認日時", width: 150, render: (r) => formatDateTime(r.approved_at) },
    rejectReason: { key: "reject_reason", header: "差し戻し理由", width: 200, render: (r) => r.reject_reason },
  } satisfies Record<string, Columns<ContractRow>[number]>;
}
