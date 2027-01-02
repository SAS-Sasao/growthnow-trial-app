// SC-21 請求先のタブ（API-048）
import { useNavigate } from "react-router";
import { DataTable, SearchPanel, SelectField, TextField, choicesOf } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { useListSearch } from "../../../../shared/app/listSearch";
import { screenPath } from "../../../../shared/app/paths";
import { RETURN_KEYS } from "../../../../shared/parts/returnRow";
import type { Page } from "../../../../shared/app/types";
import type { Columns, TabProps, TabView } from "./listCommon";
import { BILLING_TYPES, type BillingListRow } from "./masterTypes";

interface Conditions {
  code: string;
  keyword: string;
  type: string;
}

const defaults = (): Conditions => ({ code: "", keyword: "", type: "" });

const fetchBillingParties = (c: Conditions, page: number, size: number) =>
  request<Page<BillingListRow>>("/api/internal/billing-parties", {
    query: { billing_code: c.code, keyword: c.keyword, billing_type: c.type, page, size },
  });

const COLUMNS: Columns<BillingListRow> = [
  { key: "code", header: "請求先コード", width: 120, mono: true, render: (r) => r.billing_code },
  { key: "name", header: "請求先名", width: 400, pinned: true, stretch: true, render: (r) => r.billing_name },
  { key: "type", header: "請求区分", width: 120, render: (r) => r.billing_type },
  { key: "kana", header: "振込名義カナ", width: 400, stretch: true, render: (r) => r.payer_name_kana },
];

export function useBillingTab(props: TabProps): TabView {
  const navigate = useNavigate();
  const list = useListSearch<Conditions, BillingListRow>({
    key: "master-billing",
    defaults,
    fetch: fetchBillingParties,
    onError: props.onError,
    fitted: true,
  });
  const { cond, setCond } = list;

  const submit = () => {
    if (list.searching) return;
    props.onSearch();
    list.search(list.cond);
  };

  const search = (
    <SearchPanel key="billing" primary searching={list.searching} onSearch={submit} onClear={list.clear}>
      <TextField
        label="請求先コード"
        code
        maxLength={10}
        value={cond.code}
        onChange={(code) => setCond({ ...cond, code })}
      />
      <TextField
        label="請求先名"
        hint="振込名義カナの一部も可"
        value={cond.keyword}
        onChange={(keyword) => setCond({ ...cond, keyword })}
      />
      <SelectField
        label="請求区分"
        placeholder="指定なし"
        options={choicesOf(BILLING_TYPES)}
        value={cond.type}
        onChange={(type) => setCond({ ...cond, type })}
      />
    </SearchPanel>
  );

  const table = (
    <DataTable
      key="billing"
      caption="請求先の一覧"
      subject="請求先"
      columns={COLUMNS}
      rows={list.rows}
      total={list.total}
      page={list.query.page}
      pageSize={list.query.size}
      fit
      onSizeChange={list.fit}
      onPageChange={list.goPage}
      loading={list.loading}
      overLimit={list.over}
      unread={list.unread}
      rowKey={(r) => r.billing_code}
      returnKey={RETURN_KEYS.billing}
      onActivate={
        props.canOpen ? (r) => navigate(`${screenPath("SC-29")}?code=${encodeURIComponent(r.billing_code)}`) : undefined
      }
    />
  );
  return { search, list: table, keys: { search: submit, clear: list.clear, primary: true } };
}
