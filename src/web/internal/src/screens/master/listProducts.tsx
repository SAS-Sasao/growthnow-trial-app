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
  formatQuantity,
} from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { useListSearch } from "../../../../shared/app/listSearch";
import { screenPath } from "../../../../shared/app/paths";
import type { Page } from "../../../../shared/app/types";
import { PAGE_SIZE, type Columns, type TabProps, type TabView } from "./listCommon";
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

const fetchProducts = (c: Conditions, page: number) =>
  request<Page<ProductRow>>("/api/internal/products", {
    query: {
      product_code: c.code,
      keyword: c.keyword,
      maker_name: c.maker,
      gtin: c.gtin,
      class_code: c.classes,
      sales_status: c.status,
      page,
      size: PAGE_SIZE,
    },
  });

const columns = (classes: readonly CodeItem[]): Columns<ProductRow> => [
  { key: "code", header: "商品コード", width: 130, mono: true, render: (r) => r.product_code },
  { key: "name", header: "商品名", width: 220, pinned: true, render: (r) => r.product_name },
  { key: "spec", header: "規格", width: 160, render: (r) => r.specification },
  { key: "maker", header: "メーカー名", width: 140, render: (r) => r.maker_name },
  { key: "class", header: "医療機器分類", width: 140, render: (r) => nameOf(classes, r.class_code) },
  { key: "gtin", header: "GS1 バーコード番号", width: 160, mono: true, render: (r) => r.gtin },
  { key: "unit", header: "販売単位", width: 90, render: (r) => r.sales_unit },
  { key: "units", header: "入数", width: 80, align: "end", render: (r) => formatQuantity(r.units_per_sales_unit) },
  { key: "status", header: "販売状態", width: 110, render: (r) => r.sales_status && <StatusMark kind="販売状態" status={r.sales_status} /> },
  { key: "price", header: "標準単価", width: 120, align: "end", render: (r) => formatMoney(r.standard_price, { decimals: 2 }) },
];

export function useProductTab(props: TabProps & { classes: readonly CodeItem[] }): TabView {
  const { classes } = props;
  const navigate = useNavigate();
  const list = useListSearch<Conditions, ProductRow>({
    key: "master-products",
    defaults,
    fetch: fetchProducts,
    onError: props.onError,
    enabled: props.active,
  });
  const { cond, setCond } = list;

  const search = (
    <SearchPanel
      key="products"
      primary
      searching={list.searching}
      onSearch={() => {
        props.onSearch();
        list.search(cond);
      }}
      onClear={list.clear}
    >
      <TextField label="商品コード" code maxLength={20} value={cond.code} onChange={(code) => setCond({ ...cond, code })} />
      <TextField label="商品名" hint="商品名・カナ・規格の一部" value={cond.keyword} onChange={(keyword) => setCond({ ...cond, keyword })} />
      <TextField label="メーカー名" maxLength={100} value={cond.maker} onChange={(maker) => setCond({ ...cond, maker })} />
      <TextField label="GS1 バーコード番号" code maxLength={14} value={cond.gtin} onChange={(gtin) => setCond({ ...cond, gtin })} />
      <MultiSelectField
        label="医療機器分類"
        options={optionsOf(classes)}
        values={cond.classes}
        onChange={(next) => setCond({ ...cond, classes: next })}
      />
      <SelectField label="販売状態" placeholder="指定なし" options={choicesOf(SALES_STATUSES.map((s) => s.value))} value={cond.status} onChange={(status) => setCond({ ...cond, status })} />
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
      pageSize={PAGE_SIZE}
      onPageChange={list.goPage}
      loading={list.loading}
      overLimit={list.over}
      rowKey={(r) => r.product_code}
      onActivate={props.canOpen ? (r) => navigate(`${screenPath("SC-07")}?code=${encodeURIComponent(r.product_code)}`) : undefined}
    />
  );
  return { search, list: table };
}
