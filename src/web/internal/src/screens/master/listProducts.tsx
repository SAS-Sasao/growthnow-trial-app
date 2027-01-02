// SC-21 商品のタブ（API-052）
import { useNavigate } from "react-router";
import {
  DataTable,
  MultiSelectField,
  SALES_STATUSES,
  SearchPanel,
  SelectField,
  StatusMark,
  TextField,
  choicesOf,
  formatMoney,
} from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { useListSearch } from "../../../../shared/app/listSearch";
import { screenPath } from "../../../../shared/app/paths";
import { RETURN_KEYS } from "../../../../shared/parts/returnRow";
import type { Page } from "../../../../shared/app/types";
import type { Columns, TabProps, TabView } from "./listCommon";
import { nameOf, optionsOf } from "./masterCodes";
import type { CodeItem, ProductRow } from "./masterTypes";

interface Conditions {
  code: string;
  keyword: string;
  maker: string;
  gtin: string;
  classes: string[];
  status: string;
}

const defaults = (): Conditions => ({ code: "", keyword: "", maker: "", gtin: "", classes: [], status: "販売中" });

/** 「ほかの条件」に入れる条件 */
const moreOf = ({ gtin, classes }: Conditions) => ({ gtin, classes });

const fetchProducts = (c: Conditions, page: number, size: number) =>
  request<Page<ProductRow>>("/api/internal/products", {
    query: {
      product_code: c.code,
      keyword: c.keyword,
      maker_name: c.maker,
      gtin: c.gtin,
      class_code: c.classes,
      sales_status: c.status,
      page,
      size,
    },
  });

const columns = (classes: readonly CodeItem[]): Columns<ProductRow> => [
  { key: "code", header: "商品コード", width: 168, mono: true, render: (r) => r.product_code },
  { key: "name", header: "商品名", width: 220, pinned: true, stretch: true, render: (r) => r.product_name },
  { key: "spec", header: "規格", width: 196, render: (r) => r.specification },
  { key: "maker", header: "メーカー名", width: 160, render: (r) => r.maker_name },
  { key: "class", header: "医療機器分類", width: 128, render: (r) => nameOf(classes, r.class_code) },
  { key: "unit", header: "販売単位", width: 72, render: (r) => r.sales_unit },
  {
    key: "status",
    header: "販売状態",
    width: 100,
    render: (r) => r.sales_status && <StatusMark kind="販売状態" status={r.sales_status} />,
  },
  {
    key: "price",
    header: "標準単価",
    width: 140,
    align: "end",
    render: (r) => formatMoney(r.standard_price, { decimals: 2 }),
  },
];

export function useProductTab(props: TabProps & { classes: readonly CodeItem[] }): TabView {
  const { classes } = props;
  const navigate = useNavigate();
  const list = useListSearch<Conditions, ProductRow>({
    key: "master-products",
    defaults,
    fetch: fetchProducts,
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
    <SearchPanel
      key="products"
      primary
      searching={list.searching}
      onSearch={submit}
      onClear={list.clear}
      more={{
        values: moreOf(cond),
        defaults: moreOf(defaults()),
        children: (
          <>
            <TextField
              label="GS1 バーコード番号"
              code
              maxLength={14}
              value={cond.gtin}
              onChange={(gtin) => setCond({ ...cond, gtin })}
            />
            <MultiSelectField
              label="医療機器分類"
              options={optionsOf(classes)}
              values={cond.classes}
              onChange={(next) => setCond({ ...cond, classes: next })}
            />
          </>
        ),
      }}
    >
      <TextField
        label="商品コード"
        code
        maxLength={20}
        value={cond.code}
        onChange={(code) => setCond({ ...cond, code })}
      />
      <TextField
        label="商品名"
        hint="カナ・規格の一部も可"
        value={cond.keyword}
        onChange={(keyword) => setCond({ ...cond, keyword })}
      />
      <TextField
        label="メーカー名"
        maxLength={100}
        value={cond.maker}
        onChange={(maker) => setCond({ ...cond, maker })}
      />
      <SelectField
        label="販売状態"
        placeholder="指定なし"
        options={choicesOf(SALES_STATUSES.map((s) => s.value))}
        value={cond.status}
        onChange={(status) => setCond({ ...cond, status })}
      />
    </SearchPanel>
  );

  const table = (
    <DataTable
      key="products"
      caption="商品の一覧"
      subject="商品"
      columns={columns(classes)}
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
      rowKey={(r) => r.product_code}
      returnKey={RETURN_KEYS.products}
      onActivate={
        props.canOpen ? (r) => navigate(`${screenPath("SC-07")}?code=${encodeURIComponent(r.product_code)}`) : undefined
      }
    />
  );
  return { search, list: table, keys: { search: submit, clear: list.clear, primary: true } };
}
