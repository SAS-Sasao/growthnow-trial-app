// 契約単価の一覧の 7 列（SC-08 と SC-21 の契約単価のタブで同じ）。単価は小数 2 桁
import { StatusMark, formatDate, formatMoney } from "../../../../shared";
import type { ContractRow } from "./contractData";
import { endDateOf } from "./edits";
import type { Columns } from "./listCommon";

type NameOf = (userId: string | null | undefined) => string | undefined;

const price = (value: ContractRow["standard_price"]) => formatMoney(value, { decimals: 2 });

export function contractColumns(nameOf: NameOf): Columns<ContractRow> {
  return [
    {
      key: "institution_name",
      header: "医療機関名",
      width: 124,
      pinned: true,
      stretch: true,
      render: (r) => r.institution_name ?? r.institution_code,
    },
    {
      key: "product_name",
      header: "商品名",
      width: 124,
      stretch: true,
      render: (r) => r.product_name ?? r.product_code,
    },
    { key: "valid_from", header: "適用開始日", width: 92, mono: true, render: (r) => formatDate(r.valid_from) },
    { key: "valid_to", header: "適用終了日", width: 92, mono: true, render: (r) => formatDate(endDateOf(r.valid_to)) },
    { key: "contract_price", header: "契約単価", width: 140, align: "end", render: (r) => price(r.contract_price) },
    {
      key: "approval_status",
      header: "承認状態",
      width: 100,
      render: (r) => <StatusMark kind="承認状態" status={r.approval_status} />,
    },
    { key: "entered_by", header: "入力者", width: 134, render: (r) => nameOf(r.entered_by) },
  ];
}
