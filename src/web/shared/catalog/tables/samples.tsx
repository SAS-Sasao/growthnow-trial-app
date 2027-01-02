// 部品の見本（PA-02〜06・13・18・20〜22）。値はすべて架空
import { useState } from "react";
import { formatMoney, formatQuantity } from "../../format";
import { numberError, requiredError } from "../../validation";
import { BarcodeReader, type BarcodeRead, type ReadMethod } from "../../parts/BarcodeReader";
import { CodeField, type CodeMatch } from "../../parts/CodeField";
import { DataTable, type Column } from "../../parts/DataTable";
import { DetailPane } from "../../parts/DetailPane";
import { ExportButtons, type ExportFailure } from "../../parts/ExportButtons";
import { FieldList } from "../../parts/FieldList";
import { MultiSelectField, NumberField, TextField } from "../../parts/Fields";
import { FileImport } from "../../parts/FileImport";
import { Code, DateText, Money } from "../../parts/Formats";
import { JobStatus } from "../../parts/JobStatus";
import { LinesTable, type LineColumn } from "../../parts/LinesTable";
import { PickerDialog, type PickerSearchResult } from "../../parts/PickerDialog";
import {
  billingPicker,
  institutionPicker,
  internalProductPicker,
  portalProductPicker,
  userPicker,
  type PickerDefinition,
  type PickerRow,
} from "../../parts/pickers";
import {
  clearRetainedState,
  SearchPanel,
  useRetainedState,
  type DateRange,
  type NumberRange,
} from "../../parts/SearchPanel";
import { StatusMark, ToneMark } from "../../parts/StatusMark";
import { ORDER_LINE_STATUSES, type OrderLineStatus } from "../../statuses";
import styles from "../Catalog.module.css";

const wait = (ms: number) => new Promise<void>((resolve) => window.setTimeout(resolve, ms));

// ---- 受注の一覧（架空）

interface Order {
  no: string;
  date: string;
  institution: string;
  amount: number;
  status: OrderLineStatus;
}

const INSTITUTION_NAMES = ["架空中央病院", "架空北診療所", "架空みなと薬局"];

const ORDERS: Order[] = Array.from({ length: 53 }, (_, i) => ({
  no: String(101 + i).padStart(12, "0"),
  date: `2026-12-${String(((i * 7) % 24) + 1).padStart(2, "0")}`,
  institution: INSTITUTION_NAMES[i % 3],
  amount: 12800 + ((i * 3700) % 91000),
  status: ORDER_LINE_STATUSES[i % ORDER_LINE_STATUSES.length].value,
}));

const ORDER_COLUMNS: Column<Order>[] = [
  { key: "no", header: "受注番号", mono: true, render: (o) => <Code value={o.no} /> },
  {
    key: "date",
    header: "受注日",
    sortable: true,
    compare: (a, b) => a.date.localeCompare(b.date),
    render: (o) => <DateText value={o.date} />,
  },
  { key: "institution", header: "医療機関", width: 200, render: (o) => o.institution },
  { key: "amount", header: "金額", align: "end", render: (o) => <Money value={o.amount} /> },
  { key: "status", header: "状態", render: (o) => <StatusMark kind="受注明細" status={o.status} /> },
];

export function DataTableSample() {
  const [selected, setSelected] = useState<string[]>([]);
  const [checked, setChecked] = useState<string[]>([]);
  const [searched, setSearched] = useState(0);
  const [copied, setCopied] = useState<string[]>([]);
  return (
    <>
      <h2>1 件を選ぶ一覧（1 頁 50 件）</h2>
      <div className={styles.row}>
        <button type="button" onClick={() => setSearched((n) => n + 1)}>
          別の条件で探し直す
        </button>
      </div>
      <DataTable
        resetKey={searched}
        caption="受注の一覧"
        pageSize={50}
        subject="受注"
        columns={ORDER_COLUMNS}
        rows={ORDERS}
        rowKey={(o) => o.no}
        selection="single"
        selectedKeys={selected}
        onSelectionChange={setSelected}
      />
      <h2>複数の行を選ぶ一覧</h2>
      <DataTable
        caption="まとめて操作する受注"
        subject="受注"
        columns={ORDER_COLUMNS}
        rows={ORDERS.slice(0, 3)}
        rowKey={(o) => o.no}
        selection="multiple"
        selectedKeys={checked}
        onSelectionChange={setChecked}
        isRowSelectable={(o) => (o.status === "保留" ? "保留は選べません" : true)}
      />
      <p role="status">
        <span data-testid="selected-count">{checked.length}</span>件を選んでいます。
      </p>
      <h2>同じ行を持つ 2 つ目の表</h2>
      <DataTable
        caption="まとめて操作する受注（控え）"
        subject="受注"
        columns={ORDER_COLUMNS}
        rows={ORDERS.slice(0, 3)}
        rowKey={(o) => o.no}
        selection="multiple"
        selectedKeys={copied}
        onSelectionChange={setCopied}
        isRowSelectable={(o) => (o.status === "保留" ? "保留は選べません" : true)}
      />
    </>
  );
}

// ---- 検索条件

interface Conditions {
  orderDate: DateRange;
  orderNo: string;
  statuses: string[];
  amount: NumberRange;
}

const DEFAULT_CONDITIONS: Conditions = {
  orderDate: { from: "", to: "" },
  orderNo: "",
  statuses: [],
  amount: { from: "", to: "" },
};

export function SearchPanelSample() {
  const [conditions, setConditions, reset] = useRetainedState<Conditions>("catalog-pa-03", DEFAULT_CONDITIONS);
  const [count, setCount] = useState(0);
  return (
    <>
      <p>Enter でも、Ctrl と Enter でも探します。画面を戻ったときも条件は残ります。</p>
      <SearchPanel
        primary
        dateRanges={[
          {
            label: "受注日",
            value: conditions.orderDate,
            onChange: (orderDate) => setConditions({ ...conditions, orderDate }),
            shortcuts: [{ label: "昨日まで", range: () => ({ from: "", to: "2026-11-30" }) }],
          },
        ]}
        numberRanges={[
          {
            label: "入金額",
            unit: "円",
            hint: "例: 10000",
            value: conditions.amount,
            onChange: (amount) => setConditions({ ...conditions, amount }),
          },
        ]}
        onSearch={() => setCount((n) => n + 1)}
        onClear={reset}
      >
        <TextField
          label="受注番号"
          code
          value={conditions.orderNo}
          onChange={(orderNo) => setConditions({ ...conditions, orderNo })}
          hint="一致で探す。例: 000000000120"
        />
        <MultiSelectField
          label="状態"
          values={conditions.statuses}
          onChange={(statuses) => setConditions({ ...conditions, statuses })}
          options={ORDER_LINE_STATUSES.map((s) => ({ value: s.value, label: s.value }))}
        />
      </SearchPanel>
      <p role="status">
        探した回数: <span data-testid="search-count">{count}</span>
      </p>
      <h2>ログアウト・期限切れ・利用者の交代</h2>
      <p>残した条件を捨てます。次にこの画面を開くと、既定の条件に戻ります。</p>
      <div className={styles.row}>
        <button type="button" onClick={clearRetainedState}>
          ログアウトしたとき
        </button>
      </div>
    </>
  );
}

// ---- 明細の入力の表

interface Line {
  id: number;
  code: string;
  quantity: string;
  price: number;
}

const QUANTITY_RULE = { min: 1, max: 9999 };

const amountOf = (line: Line) => (numberError(line.quantity, QUANTITY_RULE) ? 0 : Number(line.quantity) * line.price);

export function LinesTableSample() {
  const [lines, setLines] = useState<Line[]>([
    { id: 1, code: "P0001", quantity: "10", price: 1200 },
    { id: 2, code: "P0002", quantity: "2", price: 34500 },
    { id: 3, code: "P0003", quantity: "1", price: 800 },
  ]);
  const change = (id: number, patch: Partial<Line>) =>
    setLines((list) => list.map((l) => (l.id === id ? { ...l, ...patch } : l)));
  const columns: LineColumn<Line>[] = [
    {
      key: "code",
      header: "商品コード",
      render: (line, _, inputProps) => (
        <TextField
          label="商品コード"
          hideLabel
          inputProps={inputProps}
          code
          size={12}
          value={line.code}
          onChange={(code) => change(line.id, { code })}
        />
      ),
    },
    {
      key: "quantity",
      header: "数量",
      align: "end",
      render: (line, _, inputProps) => (
        <NumberField
          label="数量"
          hideLabel
          inputProps={inputProps}
          size={6}
          {...QUANTITY_RULE}
          value={line.quantity}
          onChange={(quantity) => change(line.id, { quantity })}
        />
      ),
    },
    { key: "price", header: "単価", align: "end", render: (line) => <Money value={line.price} /> },
    { key: "amount", header: "金額", align: "end", render: (line) => <Money value={amountOf(line)} /> },
  ];
  return (
    <>
      <p>矢印のキーで欄を移ります。最後の行で Enter を押すと行を足します（この見本は 5 行まで）。</p>
      <LinesTable
        caption="受注の明細"
        columns={columns}
        rows={lines}
        rowKey={(line) => String(line.id)}
        maxRows={5}
        onAddRow={() =>
          setLines((list) => [
            ...list,
            { id: Math.max(0, ...list.map((l) => l.id)) + 1, code: "", quantity: "", price: 0 },
          ])
        }
        onRemoveRow={(index) => setLines((list) => list.filter((_, i) => i !== index))}
        rowResult={(line) => {
          // 打った字の誤りは欄が出す。空だけは行の結果で欄に結ぶ（同じ欄に誤りの文を 2 つ並べない）
          const missing = requiredError("数量", line.quantity);
          if (missing) return { tone: "error", text: "要修正", errors: { quantity: missing } };
          return numberError(line.quantity, QUANTITY_RULE)
            ? { tone: "error", text: "要修正" }
            : { tone: "ok", text: "確認済" };
        }}
        totals={{ amount: <Money value={lines.reduce((sum, l) => sum + amountOf(l), 0)} /> }}
      />
    </>
  );
}

// ---- コードで名前を引く欄と、探して選ぶ小窓

type InstitutionCondition = (typeof institutionPicker.conditions)[number]["key"];
type InstitutionColumn = (typeof institutionPicker.columns)[number]["key"];

const institution = (
  code: string,
  name: string,
  type: string,
  office: string,
  status: string,
): PickerRow<InstitutionColumn> => ({
  id: code,
  institution_code: code,
  institution_name: name,
  institution_type: type,
  office_code: office,
  trade_status: status,
});

const INSTITUTIONS = [
  institution("H0001", "架空中央病院", "病院", "E001", "取引中"),
  institution("H0002", "架空北診療所", "診療所", "E001", "取引中"),
  institution("H0003", "架空みなと薬局", "調剤薬局", "W001", "取引停止"),
];

async function lookupInstitution(input: string): Promise<CodeMatch | CodeMatch[] | null> {
  await wait(100);
  const exact = INSTITUTIONS.find((row) => row.institution_code === input);
  if (exact) return { code: input, name: String(exact.institution_name) };
  const partial = INSTITUTIONS.filter((row) => String(row.institution_name).includes(input));
  return partial.length > 0
    ? partial.map((row) => ({ code: String(row.institution_code), name: String(row.institution_name) }))
    : null;
}

/** 入れた条件のすべてに当たる行を、50 件ずつ返す（見本の探し方） */
async function searchRows<R extends string>(
  rows: readonly PickerRow<R>[],
  conditions: object,
  page = 1,
): Promise<PickerSearchResult<R>> {
  await wait(100);
  const words = Object.values(conditions).filter(Boolean).map(String);
  const matched = rows.filter((row) =>
    words.every((word) => Object.values<unknown>(row).some((v) => String(v).includes(word))),
  );
  return { rows: matched.slice((page - 1) * 50, page * 50), total: matched.length };
}

/** ページ送りを試すための 53 件の請求先 */
const BILLINGS = Array.from({ length: 53 }, (_, i) => {
  const code = `B${String(i + 1).padStart(4, "0")}`;
  return {
    id: code,
    billing_code: code,
    billing_name: i === 0 ? "架空医療法人" : `架空医療法人 ${i + 1}`,
    billing_type: "法人一括",
    closing_day_type: "月末",
  };
});

const institutionCodePicker = {
  definition: institutionPicker,
  search: (conditions: Partial<Record<InstitutionCondition, string>>, page?: number) =>
    searchRows(INSTITUTIONS, conditions, page),
  codeOf: (row: PickerRow<InstitutionColumn>) => String(row.institution_code),
  options: {
    institution_type: ["病院", "診療所", "調剤薬局"].map((v) => ({ value: v, label: v })),
    office_code: [
      { value: "E001", label: "東営業所" },
      { value: "W001", label: "西営業所" },
    ],
  },
};

/** 返事の遅いコードと、期限切れになるコードを持つ見本の引き方 */
async function lookupWithCases(input: string): Promise<CodeMatch | CodeMatch[] | null> {
  if (input === "H0009") {
    await wait(800);
    return { code: input, name: "架空南病院" };
  }
  if (input === "E0001") {
    await wait(100);
    throw { code: "UNAUTHENTICATED" };
  }
  return lookupInstitution(input);
}

export function CodeFieldSample() {
  const [code, setCode] = useState("");
  const [resolved, setResolved] = useState<CodeMatch | null>(null);
  const [shown, setShown] = useState(true);
  const [submitted, setSubmitted] = useState(false);
  return (
    <>
      <p>コードを入れて Enter を押すと名前を引きます。名前の一部でも引けます。</p>
      {shown && (
        <CodeField
          label="医療機関コード"
          subject="医療機関"
          value={code}
          onChange={setCode}
          lookup={lookupWithCases}
          onResolved={setResolved}
          hint="例: H0001（H0009 は返事が遅い。E0001 はログインの期限切れ）"
          required
          showErrors={submitted}
        />
      )}
      <div className={styles.row}>
        <button type="button" onClick={() => setSubmitted(true)}>
          登録を押したとき
        </button>
        <button type="button" onClick={() => setShown(false)}>
          欄を消す
        </button>
      </div>
      <p>
        いま引けている医療機関のコード: <span data-testid="resolved">{resolved?.code ?? "なし"}</span>
      </p>
    </>
  );
}

function PickerDemo<C extends string, R extends string>({
  label,
  definition,
  rows,
}: {
  label: string;
  definition: PickerDefinition<C, R>;
  rows: readonly PickerRow<R>[];
}) {
  const [open, setOpen] = useState(false);
  const [picked, setPicked] = useState("");
  return (
    <div className={styles.row}>
      <button type="button" onClick={() => setOpen(true)}>
        {label}
      </button>
      <span role="status">{picked && `${picked} を選びました。`}</span>
      <PickerDialog
        open={open}
        definition={definition}
        search={(conditions, page) => searchRows(rows, conditions, page)}
        onClose={() => setOpen(false)}
        onSelect={(row) => setPicked(String(row[definition.columns[0].key]))}
      />
    </div>
  );
}

export function PickerSample() {
  const [code, setCode] = useState("");
  return (
    <>
      <h2>欄から探す</h2>
      <CodeField
        label="医療機関コード"
        subject="医療機関"
        value={code}
        onChange={setCode}
        lookup={lookupInstitution}
        picker={institutionCodePicker}
      />
      <h2>ほかの小窓</h2>
      <PickerDemo
        label="商品の小窓（社内）を開く"
        definition={internalProductPicker}
        rows={[
          {
            id: "1",
            product_code: "P0001",
            product_name: "架空滅菌手袋",
            specification: "M 100枚",
            maker_name: "架空製作所",
            sales_unit: "箱",
            sales_status: "販売中",
          },
        ]}
      />
      <PickerDemo
        label="商品の小窓（医療機関向け）を開く"
        definition={portalProductPicker}
        rows={[
          {
            id: "1",
            product_name: "架空滅菌手袋",
            specification: "M 100枚",
            maker_name: "架空製作所",
            sales_unit: "箱",
            contract_price: 1200,
          },
        ]}
      />
      <PickerDemo label="請求先の小窓を開く" definition={billingPicker} rows={BILLINGS} />
      <PickerDemo
        label="利用者の小窓を開く"
        definition={userPicker}
        rows={[{ id: "1", display_name: "営業事務 A", login_id: "sales-a", user_type: "社員", user_status: "利用中" }]}
      />
    </>
  );
}

// ---- CSV と PDF の出力

export function ExportSample() {
  return (
    <>
      <h2>今の条件で出す</h2>
      <ExportButtons subject="受注一覧" total={53} onExport={() => wait(800)} />
      <h2>CSV の上限（60,000 件）を超えている</h2>
      <ExportButtons subject="請求一覧" total={70000} formats={["csv"]} onExport={() => wait(800)} />
      <h2>上限超えを受けたとき</h2>
      <ExportButtons
        subject="出荷一覧"
        label="出荷一覧"
        limitSubject="出荷"
        formats={["csv"]}
        onExport={async () => {
          await wait(300);
          throw { code: "RESULT_LIMIT_OVER" } satisfies ExportFailure;
        }}
      />
      <h2>進み具合を出す</h2>
      <ExportButtons
        subject="在庫一覧"
        label="在庫一覧"
        formats={["csv"]}
        onExport={async (_, signal, onProgress) => {
          for (let done = 1; done <= 5 && !signal.aborted; done += 1) {
            await wait(600);
            onProgress(done, 5);
          }
        }}
      />
      <h2>作れなかった</h2>
      <ExportButtons
        subject="請求書"
        formats={["pdf"]}
        onExport={async () => {
          await wait(500);
          throw new Error("見本の失敗");
        }}
      />
    </>
  );
}

// ---- バーコードの読み取り

export function BarcodeSample() {
  const [items, setItems] = useState<BarcodeRead[]>([]);
  const add = async (code: string, method: ReadMethod) => {
    if (code === "9999999999999") return false; // 預託在庫に無い番号
    setItems((list) => [
      ...list,
      { id: `${list.length}-${Date.now()}`, code, method, detail: `架空滅菌手袋（${formatMoney(1200)}）` },
    ]);
    return true;
  };
  return (
    <>
      <BarcodeReader
        description="商品の箱の GS1 バーコードを読みます。この見本はカメラを使いません。9999999999999 は預託在庫に無い番号です。"
        items={items}
        onAdd={add}
        onRemove={(id) => setItems((list) => list.filter((item) => item.id !== id))}
        scanner={({ onRead, onFail }) => (
          <div className={styles.row}>
            <button type="button" onClick={() => onRead("04900000000015")}>
              見本のバーコードを読み取る
            </button>
            <button type="button" onClick={onFail}>
              読めないときを試す
            </button>
          </div>
        )}
      />
      <CustomBarcodeSample />
    </>
  );
}

interface CountedRead extends BarcodeRead {
  remaining: number;
}

/** ボタンの文言・追加できないときの知らせ・列の寄せを替える */
function CustomBarcodeSample() {
  const [items, setItems] = useState<CountedRead[]>([]);
  const add = async (code: string, method: ReadMethod) => {
    if (code === "1111111111111") return { kind: "注意" as const, text: "50 行まで読み取れます。" };
    if (code === "2222222222222") throw { code: "UNAUTHENTICATED" };
    setItems((list) => [
      ...list,
      { id: `${list.length}-${Date.now()}`, code, method, remaining: 50 - list.length - 1 },
    ]);
    return true;
  };
  return (
    <section role="group" aria-labelledby="custom-barcode">
      <h2 id="custom-barcode">文言と知らせを替える</h2>
      <BarcodeReader
        description="1111111111111 は行の上限、2222222222222 はログインの期限切れになります。"
        items={items}
        onAdd={add}
        addLabel="番号を確認"
        manualLabel="確認する番号"
        columns={[
          { key: "remaining", header: "残り", align: "end", render: (item) => formatQuantity(item.remaining, "行") },
        ]}
      />
    </section>
  );
}

// ---- ファイルの取り込み

export function FileImportSample() {
  return (
    <FileImport
      label="注文のファイル"
      accept=".csv"
      hint="CSV のファイル。この見本は中身を読みません。"
      onImport={async () => {
        await wait(500);
        return { imported: 12, processed: 11, remaining: 1 };
      }}
    />
  );
}

// ---- 処理の状況

export function JobStatusSample() {
  const [checks, setChecks] = useState(0);
  const finished = checks >= 6;
  return (
    <JobStatus
      receiptNo="000000000045"
      receivedAt="2026-12-01T01:30:00Z"
      status={<ToneMark label={finished ? "完了" : "処理中"} tone={finished ? "完了" : "操作"} />}
      finished={finished}
      onCheck={async () => setChecks((n) => n + 1)}
    />
  );
}

// ---- 選んだ 1 件の区画

export function DetailPaneSample() {
  const [selected, setSelected] = useState<string[]>([]);
  const order = ORDERS.find((o) => o.no === selected[0]);
  return (
    <>
      <p>行を選ぶと下の区画へ移ります。閉じると元の行へ戻ります。</p>
      <DataTable
        caption="受注の一覧"
        subject="受注"
        columns={ORDER_COLUMNS}
        rows={ORDERS.slice(0, 5)}
        rowKey={(o) => o.no}
        selection="single"
        selectedKeys={selected}
        onSelectionChange={setSelected}
      />
      <DetailPane selectedNo={order?.no ?? null} title="受注の内容" onClose={() => setSelected([])}>
        {order && (
          <FieldList
            items={[
              { label: "医療機関", value: order.institution },
              { label: "受注日", value: <DateText value={order.date} /> },
              { label: "状態", value: <StatusMark kind="受注明細" status={order.status} /> },
              { label: "金額", value: <Money value={order.amount} />, kind: "number", total: true },
            ]}
          />
        )}
      </DetailPane>
    </>
  );
}
