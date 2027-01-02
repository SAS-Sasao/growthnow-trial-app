// 一覧を持つ型の見本（PT-01〜05・11・12）。値はすべて架空
import { useState } from "react";
import { message } from "../../messages";
import { DataTable, type Column } from "../../parts/DataTable";
import { DetailPane } from "../../parts/DetailPane";
import { FieldList } from "../../parts/FieldList";
import { DateField, MultiSelectField, NumberField, SelectField, TextField } from "../../parts/Fields";
import { DateText, DateTimeText, Money, Quantity } from "../../parts/Formats";
import { ExportButtons } from "../../parts/ExportButtons";
import { SearchPanel, useRetainedState, type DateRange } from "../../parts/SearchPanel";
import {
  ApprovalPage,
  BulkListPage,
  ReportPage,
  ReprocessPage,
  SearchDetailPage,
  SearchListPage,
  TabbedListPage,
} from "../../patterns/lists";
import { ORDER_LINE_STATUSES } from "../../statuses";
import { noop, OrderLineMark } from "./common";
import styles from "../Catalog.module.css";

type Row = Record<string, string> & { id: string };

const text = (key: string, header: string, width?: number, mono?: boolean): Column<Row> => ({
  key,
  header,
  width,
  mono,
  render: (row) => row[key],
});
const money = (key: string, header: string): Column<Row> => ({
  key,
  header,
  align: "end",
  width: 130,
  render: (row) => <Money value={row[key]} />,
});
const date = (key: string, header: string): Column<Row> => ({
  key,
  header,
  width: 110,
  render: (row) => <DateText value={row[key]} />,
});
const rowKey = (row: Row) => row.id;
/** 見本の出力。何も作らずに終わる */
const exportSample = async () => {};
const options = (values: readonly string[]) => values.map((value) => ({ value, label: value }));

/** 期間の条件。既定に戻せるようにする */
function useRange(from = "", to = "") {
  const [value, onChange] = useState<DateRange>({ from, to });
  return { value, onChange, reset: () => onChange({ from, to }) };
}

const INSTITUTIONS = ["架空中央病院", "架空駅前クリニック", "架空みなと病院", "架空調剤薬局 北店"];

const ORDERS: Row[] = Array.from({ length: 12 }, (_, i) => ({
  id: `0000000001${String(20 - i).padStart(2, "0")}`,
  date: `2026-12-${String(24 - (i % 7)).padStart(2, "0")}`,
  way: ["電話", "FAX", "メール"][i % 3] ?? "電話",
  institution: INSTITUTIONS[i % 4] ?? "",
  place: i % 3 === 2 ? "手術室" : "中央倉庫",
  due: "2026-12-28",
  total: String(1481400 - i * 72300),
  status: ORDER_LINE_STATUSES[i % 6]?.value ?? "確定",
  clerk: "営業事務 A",
}));

/** SC-16 の既定の条件（状態は取り消し・打ち切りのほか全部） */
const ORDER_CONDITIONS = {
  date: { from: "2026-12-17", to: "2026-12-24" },
  orderNo: "",
  institution: "",
  statuses: ORDER_LINE_STATUSES.map((s): string => s.value).filter((s) => s !== "取り消し" && s !== "打ち切り"),
};

export function OrderListSample() {
  const [conditions, setConditions, resetConditions] = useRetainedState("catalog/pt-01", ORDER_CONDITIONS);
  const change = (patch: Partial<typeof ORDER_CONDITIONS>) => setConditions({ ...conditions, ...patch });
  return (
    <SearchListPage
      title="受注検索・一覧"
      search={
        <SearchPanel
          primary
          onSearch={noop}
          onClear={resetConditions}
          dateRanges={[{ label: "受注日", value: conditions.date, onChange: (date) => change({ date }) }]}
        >
          <TextField
            label="受注番号"
            code
            value={conditions.orderNo}
            onChange={(orderNo) => change({ orderNo })}
            maxLength={12}
          />
          <TextField
            label="医療機関名"
            value={conditions.institution}
            onChange={(institution) => change({ institution })}
            hint="名前の一部で探せます"
          />
          <MultiSelectField
            label="状態"
            values={conditions.statuses}
            onChange={(statuses) => change({ statuses })}
            options={options(ORDER_LINE_STATUSES.map((s) => s.value))}
          />
        </SearchPanel>
      }
      list={
        <DataTable
          caption="受注の一覧"
          subject="受注"
          rows={ORDERS}
          rowKey={rowKey}
          onActivate={noop}
          columns={[
            text("id", "受注番号", 120, true),
            { ...date("date", "受注日"), width: 108 },
            text("way", "受け方", 76),
            text("institution", "医療機関名", 140),
            text("place", "納品先名", 120),
            { ...date("due", "希望納品日"), width: 106 },
            { ...money("total", "税抜合計金額"), width: 118 },
            { key: "status", header: "明細の状態", width: 148, render: (row) => <OrderLineMark value={row.status} /> },
            text("clerk", "受付者", 92),
          ]}
        />
      }
      tools={<ExportButtons subject="受注一覧" label="受注一覧" formats={["csv"]} onExport={exportSample} />}
      actions={[
        { id: "new", kind: "normal", label: "受注を登録", onClick: noop },
        { id: "back", kind: "back", label: "メニューに戻る", onClick: noop },
      ]}
    />
  );
}

const DEPOSITS: Row[] = [
  {
    id: "NY0000000031",
    date: "2026-12-18",
    payer: "カクウチユウオウビョウイン",
    amount: "1629540",
    rest: "1629540",
    state: "未消込",
  },
  {
    id: "NY0000000034",
    date: "2026-12-21",
    payer: "カクウエキマエクリニック",
    amount: "220000",
    rest: "55000",
    state: "一部消込",
  },
  {
    id: "NY0000000037",
    date: "2026-12-22",
    payer: "カクウミナトビョウイン",
    amount: "88000",
    rest: "88000",
    state: "未消込",
  },
];

export function PaymentSample() {
  const range = useRange();
  const [payer, setPayer] = useState("");
  const [selected, setSelected] = useState<string | null>(null);
  const [amount, setAmount] = useState("");
  return (
    <SearchDetailPage
      title="入金消込"
      search={
        <SearchPanel
          onSearch={noop}
          onClear={() => {
            range.reset();
            setPayer("");
          }}
          dateRanges={[{ label: "入金日", value: range.value, onChange: range.onChange }]}
        >
          <TextField label="振込依頼人名" value={payer} onChange={setPayer} />
        </SearchPanel>
      }
      list={
        <DataTable
          caption="入金の一覧"
          subject="入金"
          rows={DEPOSITS}
          rowKey={rowKey}
          selection="single"
          selectedKeys={selected ? [selected] : []}
          onSelectionChange={(keys) => setSelected(keys[0] ?? null)}
          columns={[
            text("id", "入金番号", 140, true),
            date("date", "入金日"),
            text("payer", "振込依頼人名", 240),
            money("amount", "入金額"),
            money("rest", "残り"),
            text("state", "消込状態", 100),
          ]}
        />
      }
      detail={
        selected === null ? (
          <p className={styles.note}>入金の行を選ぶと、割り当てがここに出ます。</p>
        ) : (
          <DetailPane selectedNo={selected} title="の割り当て" onClose={() => setSelected(null)}>
            <FieldList
              items={[
                { label: "請求書番号", value: "SK0000000210", kind: "code" },
                { label: "請求金額", value: <Money value="1629540" />, kind: "number" },
                { label: "請求の残り", value: <Money value="1629540" />, kind: "number" },
              ]}
            />
            <NumberField label="消込額" value={amount} onChange={setAmount} min={1} unit="円" />
          </DetailPane>
        )
      }
      actions={[
        {
          id: "apply",
          kind: "primary",
          label: "消し込む",
          onClick: noop,
          disabledReason: selected ? undefined : "入金の行を選んでください。",
        },
        { id: "import", kind: "normal", label: "明細を取り込む", onClick: noop },
        { id: "find", kind: "normal", label: "請求書を探す", onClick: noop },
        { id: "invoices", kind: "normal", label: "請求書の一覧へ", onClick: noop },
        {
          id: "undo",
          kind: "danger",
          label: "消込を取り消す",
          disabledReason: selected ? undefined : "入金の行を選んでください。",
          onClick: noop,
          confirm: {
            message: message("MSG-C11", { 対象: "消込", 番号: "KS0000000012" }).text,
            confirmLabel: "消込を取り消す",
            cancelLabel: "取り消さない",
          },
        },
        { id: "back", kind: "back", label: "メニューに戻る", onClick: noop },
      ]}
    />
  );
}

const ERRORS: Row[] = [
  {
    id: "SJ0000000081",
    kind: "出荷指示",
    state: "送信エラー",
    times: "3",
    detail: "相手の受け口につながらない",
    at: "2026-12-23T00:00:00Z",
  },
  {
    id: "SJ0000000082",
    kind: "出荷指示",
    state: "送信エラー",
    times: "3",
    detail: "相手の受け口につながらない",
    at: "2026-12-23T00:00:00Z",
  },
  {
    id: "UR0000000014",
    kind: "売上仕訳",
    state: "送信中止",
    times: "1",
    detail: "ファイルの形式の誤り",
    at: "2026-12-23T09:10:00Z",
  },
];

export function SendErrorSample() {
  const range = useRange("2026-11-24", "2026-12-24");
  const [number, setNumber] = useState("");
  const [reason, setReason] = useState("");
  const [keys, setKeys] = useState<string[]>([]);
  return (
    <BulkListPage
      title="送信エラー一覧"
      search={
        <SearchPanel
          onSearch={noop}
          onClear={() => {
            range.reset();
            setNumber("");
          }}
          dateRanges={[{ label: "エラーになった日", value: range.value, onChange: range.onChange }]}
        >
          <TextField label="番号" code value={number} onChange={setNumber} />
        </SearchPanel>
      }
      list={
        <DataTable
          caption="送信エラーの一覧"
          subject="送信エラー"
          rows={ERRORS}
          rowKey={rowKey}
          selection="multiple"
          selectedKeys={keys}
          onSelectionChange={setKeys}
          columns={[
            text("kind", "種類", 110),
            text("id", "番号", 140, true),
            text("state", "送信状態", 110),
            { key: "times", header: "送信回数", align: "end", width: 90, render: (row) => row.times },
            text("detail", "直近エラー内容", 260),
            { key: "at", header: "エラーになった日時", width: 160, render: (row) => <DateTimeText value={row.at} /> },
          ]}
        />
      }
      bulk={
        <TextField
          label="送信中止理由"
          value={reason}
          onChange={setReason}
          hint="送信を中止するときに入れます"
          maxLength={200}
        />
      }
      actions={[
        {
          id: "resend",
          kind: "primary",
          label: "送り直す",
          onClick: noop,
          disabledReason: keys.length === 0 ? "一覧で行を選んでください。" : undefined,
        },
        {
          id: "stop",
          kind: "danger",
          label: "送信中止",
          onClick: noop,
          disabledReason: keys.length === 0 ? "一覧で行を選んでください。" : undefined,
          confirm: {
            message: "選んだ行の送信を中止します。中止しますか。",
            confirmLabel: "送信中止",
            cancelLabel: "中止しない",
          },
        },
        { id: "back", kind: "back", label: "メニューに戻る", onClick: noop },
      ]}
    />
  );
}

const TABS = [
  { name: "医療機関", code: "H", names: INSTITUTIONS },
  { name: "請求先", code: "B", names: ["架空中央病院 経理課", "架空駅前クリニック"] },
  { name: "商品", code: "P", names: ["滅菌手袋 M", "輸液セット 20 滴", "注射針 23G"] },
  { name: "契約単価", code: "T", names: ["架空中央病院・滅菌手袋 M"] },
];

export function MasterListSample() {
  const [tabName, setTabName] = useState("医療機関");
  const tab = TABS.find((t) => t.name === tabName) ?? TABS[0]!;
  const [code, setCode] = useState("");
  const [name, setName] = useState("");
  const rows: Row[] = tab.names.map((value, i) => ({
    id: `${tab.code}${String(i + 1).padStart(4, "0")}`,
    name: value,
  }));
  return (
    <TabbedListPage
      title="マスタ一覧"
      tabs={{ items: TABS.map((t) => ({ value: t.name, label: t.name })), value: tab.name, onChange: setTabName }}
      search={
        <SearchPanel
          primary
          onSearch={noop}
          onClear={() => {
            setCode("");
            setName("");
          }}
        >
          <TextField label={`${tab.name}コード`} code value={code} onChange={setCode} />
          <TextField label={`${tab.name}名`} value={name} onChange={setName} />
        </SearchPanel>
      }
      list={
        <DataTable
          caption={`${tab.name}の一覧`}
          subject={tab.name}
          rows={rows}
          rowKey={rowKey}
          onActivate={noop}
          columns={[text("id", `${tab.name}コード`, 160, true), text("name", `${tab.name}名`, 280)]}
        />
      }
      actions={[
        { id: "new", kind: "normal", label: "新しく登録", onClick: noop },
        { id: "back", kind: "back", label: "メニューに戻る", onClick: noop },
      ]}
    />
  );
}

export function ReportSample() {
  const [report, setReport] = useState("受注一覧");
  const [from, setFrom] = useState("2026-12-01");
  const [to, setTo] = useState("2026-12-24");
  return (
    <ReportPage
      title="帳票出力"
      report={
        <div className={styles.row}>
          <SelectField
            label="帳票"
            required
            value={report}
            onChange={setReport}
            options={options(["受注一覧", "出荷一覧", "預託在庫消費一覧"])}
          />
        </div>
      }
      search={
        <div className={styles.row}>
          <DateField label="受注日（から）" required value={from} onChange={setFrom} />
          <DateField label="受注日（まで）" required value={to} onChange={setTo} />
        </div>
      }
      preview={
        <>
          <h2>{report}の見本（先頭の 50 行）</h2>
          <DataTable
            caption={`${report}の見本`}
            subject={report}
            rows={ORDERS}
            rowKey={rowKey}
            columns={[
              text("id", "受注番号", 130, true),
              date("date", "受注日"),
              text("institution", "医療機関名", 200),
              money("total", "税抜合計金額"),
            ]}
          />
        </>
      }
      tools={
        // 文言と、PDF が預託在庫消費一覧だけであることは SC-10 のとおり
        <ExportButtons
          subject={report}
          formats={report === "預託在庫消費一覧" ? ["csv", "pdf"] : ["csv"]}
          labels={{ csv: "CSV で出す", pdf: "PDF で出す" }}
          onExport={exportSample}
        />
      }
      actions={[
        { id: "show", kind: "primary", label: "画面に出す", onClick: noop },
        { id: "back", kind: "back", label: "メニューに戻る", onClick: noop },
      ]}
    />
  );
}

const REQUESTS: Row[] = [
  {
    id: "CH000000000000000051",
    at: "2026-12-22T23:30:00Z",
    slip: "A-20261223-01",
    institution: "架空みなと病院",
    reason: "商品がマスタに無い",
  },
  {
    id: "CH000000000000000052",
    at: "2026-12-23T01:00:00Z",
    slip: "B-7781",
    institution: "架空中央病院",
    reason: "納品先がマスタに無い",
  },
];

export function ImportErrorSample() {
  const range = useRange("2026-12-17", "2026-12-24");
  const [institution, setInstitution] = useState("");
  const [selected, setSelected] = useState<string | null>(null);
  const [reason, setReason] = useState("");
  return (
    <ReprocessPage
      title="取込エラー注文一覧"
      search={
        <SearchPanel
          primary
          onSearch={noop}
          onClear={() => {
            range.reset();
            setInstitution("");
          }}
          dateRanges={[{ label: "受信日", value: range.value, onChange: range.onChange }]}
        >
          <SelectField
            label="医療機関"
            value={institution}
            onChange={setInstitution}
            placeholder="すべて"
            options={options(INSTITUTIONS)}
          />
        </SearchPanel>
      }
      list={
        <DataTable
          caption="取込エラーの注文の一覧"
          subject="注文"
          rows={REQUESTS}
          rowKey={rowKey}
          selection="single"
          selectedKeys={selected ? [selected] : []}
          onSelectionChange={(keys) => setSelected(keys[0] ?? null)}
          columns={[
            text("id", "注文番号", 210, true),
            { key: "at", header: "受信日時", width: 160, render: (row) => <DateTimeText value={row.at} /> },
            text("slip", "相手伝票番号", 140, true),
            text("institution", "医療機関", 180),
            text("reason", "取込エラー理由", 220),
          ]}
        />
      }
      detail={
        selected === null ? (
          <p className={styles.note}>注文の行を選ぶと、明細ごとの理由がここに出ます。</p>
        ) : (
          <DetailPane selectedNo={selected} title="の注文の明細" onClose={() => setSelected(null)}>
            <DataTable
              caption="注文の明細"
              subject="注文の明細"
              rows={[{ id: "1", code: "X-4471", quantity: "20", reason: "受信商品コードがマスタに無い" }]}
              rowKey={rowKey}
              columns={[
                text("id", "明細番号", 90, true),
                text("code", "受信商品コード", 160, true),
                {
                  key: "quantity",
                  header: "数量",
                  align: "end",
                  width: 80,
                  render: (row) => <Quantity value={row.quantity} />,
                },
                text("reason", "明細の取込エラー理由", 260),
              ]}
            />
          </DetailPane>
        )
      }
      reason={
        <TextField
          label="取り消しの理由"
          value={reason}
          onChange={setReason}
          hint="注文を取り消すときに入れます"
          maxLength={200}
        />
      }
      actions={[
        {
          id: "fix",
          kind: "normal",
          label: "受注登録で直す",
          onClick: noop,
          disabledReason: selected ? undefined : "注文の行を選んでください。",
        },
        {
          id: "cancel",
          kind: "danger",
          label: "注文を取り消す",
          disabledReason: selected ? undefined : "注文の行を選んでください。",
          onClick: noop,
          confirm: {
            message: message("MSG-C11", { 対象: "注文", 番号: selected ?? "CH000000000000000051" }).text,
            confirmLabel: "注文を取り消す",
            cancelLabel: "取り消さない",
          },
        },
        { id: "back", kind: "back", label: "メニューに戻る", onClick: noop },
      ]}
    />
  );
}

const HOLDS: Row[] = [
  {
    id: "000000000108",
    date: "2026-12-21",
    institution: "架空中央病院",
    total: "2480000",
    limit: "5000000",
    over: "380000",
    days: "3",
  },
  {
    id: "000000000117",
    date: "2026-12-23",
    institution: "架空駅前クリニック",
    total: "640000",
    limit: "1000000",
    over: "90000",
    days: "1",
  },
];

export function ApprovalSample() {
  const range = useRange();
  const [institution, setInstitution] = useState("");
  const [selected, setSelected] = useState<string | null>(null);
  const [comment, setComment] = useState("");
  return (
    <ApprovalPage
      title="保留受注承認"
      search={
        <SearchPanel
          onSearch={noop}
          onClear={() => {
            range.reset();
            setInstitution("");
          }}
          dateRanges={[{ label: "受注日", value: range.value, onChange: range.onChange }]}
        >
          <TextField label="医療機関" value={institution} onChange={setInstitution} />
        </SearchPanel>
      }
      list={
        <DataTable
          caption="保留の受注の一覧"
          subject="受注"
          rows={HOLDS}
          rowKey={rowKey}
          selection="single"
          selectedKeys={selected ? [selected] : []}
          onSelectionChange={(keys) => setSelected(keys[0] ?? null)}
          columns={[
            text("id", "受注番号", 130, true),
            date("date", "受注日"),
            text("institution", "医療機関名", 180),
            money("total", "税抜合計金額"),
            money("limit", "与信限度額"),
            money("over", "超える額"),
            { key: "days", header: "保留からの営業日", align: "end", width: 140, render: (row) => row.days },
          ]}
        />
      }
      detail={
        selected === null ? (
          <p className={styles.note}>受注の行を選ぶと、内容と承認のコメントの欄がここに出ます。</p>
        ) : (
          <DetailPane selectedNo={selected} title="の受注" onClose={() => setSelected(null)}>
            <FieldList
              items={[
                { label: "保留理由", value: "与信超過" },
                {
                  label: "超える額",
                  value: <Money value={HOLDS.find((h) => h.id === selected)?.over} />,
                  kind: "number",
                },
              ]}
            />
            <TextField label="承認のコメント" value={comment} onChange={setComment} maxLength={200} />
          </DetailPane>
        )
      }
      actions={[
        {
          id: "approve",
          kind: "primary",
          label: "承認して確定",
          onClick: noop,
          disabledReason: selected ? undefined : "受注の行を選んでください。",
        },
        {
          id: "open",
          kind: "normal",
          label: "受注照会を開く",
          onClick: noop,
          disabledReason: selected ? undefined : "受注の行を選んでください。",
        },
        {
          id: "stop",
          kind: "danger",
          label: "承認しないで止める",
          disabledReason: selected ? undefined : "受注の行を選んでください。",
          onClick: noop,
          confirm: {
            message: "この受注を承認しないで止めます。取り消した受注は戻せません。止めますか。",
            confirmLabel: "承認しないで止める",
            cancelLabel: "戻って確認する",
          },
        },
        { id: "back", kind: "back", label: "メニューに戻る", onClick: noop },
      ]}
    />
  );
}
