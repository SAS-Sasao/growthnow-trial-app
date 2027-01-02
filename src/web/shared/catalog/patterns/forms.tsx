// 伝票・登録・入口の型の見本（PT-06〜10・13・14）。値はすべて架空
import { useState } from "react";
import { message } from "../../messages";
import { FieldGrid } from "../../parts/FieldGrid";
import { CodeField } from "../../parts/CodeField";
import { DataTable, type Column } from "../../parts/DataTable";
import { FieldList } from "../../parts/FieldList";
import { CheckField, DateField, NumberField, PasswordField, SelectField, TextField } from "../../parts/Fields";
import { DateText, Money, Quantity } from "../../parts/Formats";
import { GuidePanel } from "../../parts/GuidePanel";
import { LinesTable } from "../../parts/LinesTable";
import { Message } from "../../parts/Message";
import { NoticeCounts } from "../../parts/NoticeCounts";
import {
  GuidePage,
  LoginPage,
  MasterEntryPage,
  MenuPage,
  SelfEntryPage,
  SlipEntryPage,
  SlipViewPage,
} from "../../patterns/forms";
import { noop, OrderLineMark } from "./common";
import styles from "../Catalog.module.css";

const options = (values: readonly string[]) => values.map((value) => ({ value, label: value }));

const PRODUCTS: Record<string, { name: string; price: number; unit: string }> = {
  P0001: { name: "滅菌手袋 M（100 枚）", price: 1200, unit: "箱" },
  P0002: { name: "輸液セット 20 滴（50 本）", price: 4800, unit: "箱" },
  P0003: { name: "注射針 23G（100 本）", price: 980, unit: "箱" },
};

interface Line {
  id: number;
  code: string;
  quantity: string;
}

export function OrderEntrySample() {
  const [institution, setInstitution] = useState("H0001");
  const [place, setPlace] = useState("中央倉庫");
  const [way, setWay] = useState("電話");
  const [due, setDue] = useState("2026-12-28");
  const [urgent, setUrgent] = useState(false);
  const [note, setNote] = useState("");
  const [lines, setLines] = useState<Line[]>([
    { id: 1, code: "P0001", quantity: "20" },
    { id: 2, code: "P0002", quantity: "5" },
  ]);
  const amountOf = (line: Line) =>
    (PRODUCTS[line.code]?.price ?? 0) * (/^\d+$/.test(line.quantity) ? Number.parseInt(line.quantity, 10) : 0);
  const total = lines.reduce((sum, line) => sum + amountOf(line), 0);
  const change = (id: number, patch: Partial<Line>) =>
    setLines((list) => list.map((l) => (l.id === id ? { ...l, ...patch } : l)));
  return (
    <SlipEntryPage
      title="受注登録"
      number={{ label: "受注番号", value: "登録で採番" }}
      header={
        <FieldGrid>
          <CodeField
            label="医療機関"
            subject="医療機関"
            required
            value={institution}
            onChange={setInstitution}
            lookup={async (input) => (input === "H0001" ? { code: "H0001", name: "架空中央病院" } : null)}
          />
          <SelectField
            label="納品先"
            required
            value={place}
            onChange={setPlace}
            options={options(["中央倉庫", "手術室"])}
          />
          <SelectField
            label="受け方"
            required
            value={way}
            onChange={setWay}
            options={options(["電話", "FAX", "メール"])}
          />
          <DateField label="希望納品日" value={due} onChange={setDue} />
          <CheckField label="緊急受注" checked={urgent} onChange={setUrgent} />
          <TextField label="備考" value={note} onChange={setNote} maxLength={200} />
        </FieldGrid>
      }
      lines={
        <LinesTable
          caption="受注の明細"
          rows={lines}
          rowKey={(l) => String(l.id)}
          maxRows={99}
          onAddRow={() =>
            setLines((list) => [...list, { id: Math.max(0, ...list.map((l) => l.id)) + 1, code: "", quantity: "" }])
          }
          onRemoveRow={(index) => setLines((list) => list.filter((_, i) => i !== index))}
          columns={[
            {
              key: "code",
              header: "商品",
              render: (l, _, input) => (
                <TextField
                  label="商品"
                  hideLabel
                  inputProps={input}
                  code
                  size={8}
                  value={l.code}
                  onChange={(code) => change(l.id, { code })}
                />
              ),
            },
            { key: "name", header: "商品名", render: (l) => PRODUCTS[l.code]?.name ?? "" },
            {
              key: "quantity",
              header: "数量",
              align: "end",
              render: (l, _, input) => (
                <NumberField
                  label="数量"
                  hideLabel
                  inputProps={input}
                  size={5}
                  min={1}
                  max={9999}
                  value={l.quantity}
                  onChange={(quantity) => change(l.id, { quantity })}
                />
              ),
            },
            { key: "unit", header: "販売単位", render: (l) => PRODUCTS[l.code]?.unit ?? "" },
            {
              key: "price",
              header: "単価",
              align: "end",
              render: (l) => <Money value={PRODUCTS[l.code]?.price} decimals={2} />,
            },
            { key: "amount", header: "金額", align: "end", render: (l) => <Money value={amountOf(l)} /> },
          ]}
          totals={{ amount: <Money value={total} /> }}
        />
      }
      summary={
        <FieldList
          items={[
            { label: "与信判定", value: "限度の内" },
            { label: "当日出荷対象", value: "対象外" },
            { label: "税抜合計金額", value: <Money value={total} />, kind: "number", total: true },
          ]}
        />
      }
      actions={[
        { id: "save", kind: "primary", label: "受注を登録", onClick: noop },
        { id: "check", kind: "normal", label: "単価と販売許可を確認", onClick: noop },
        {
          id: "back",
          kind: "back",
          label: "入力を捨てて戻る",
          onClick: noop,
          confirm: { message: message("MSG-C12").text, confirmLabel: "入力を捨てて戻る", cancelLabel: "入力を続ける" },
        },
      ]}
    />
  );
}

type Row = Record<string, string> & { id: string };
const cell = (key: string, header: string, width?: number, mono?: boolean): Column<Row> => ({
  key,
  header,
  width,
  mono,
  render: (r) => r[key],
});

const ORDER_LINES: Row[] = [
  {
    id: "1",
    product: "滅菌手袋 M（100 枚）",
    quantity: "20",
    price: "1200",
    amount: "24000",
    shipped: "20",
    state: "出荷確定",
  },
  {
    id: "2",
    product: "輸液セット 20 滴（50 本）",
    quantity: "5",
    price: "4800",
    amount: "24000",
    shipped: "0",
    state: "出荷指示済",
  },
];

export function OrderViewSample() {
  return (
    <SlipViewPage
      title="受注照会"
      number={{ label: "受注番号", value: "000000000120" }}
      header={
        <FieldList
          items={[
            { label: "受注日", value: <DateText value="2026-12-21" /> },
            { label: "受け方", value: "電話" },
            { label: "医療機関", value: "H0001 架空中央病院" },
            { label: "納品先", value: "中央倉庫" },
            { label: "希望納品日", value: <DateText value="2026-12-28" /> },
            { label: "受付者", value: "営業事務 A" },
            { label: "与信判定", value: "限度の内" },
            { label: "税抜合計金額", value: <Money value="48000" />, kind: "number", total: true },
          ]}
        />
      }
      lines={
        <>
          <h2>明細</h2>
          <DataTable
            caption="受注の明細"
            subject="受注明細"
            rows={ORDER_LINES}
            rowKey={(r) => r.id}
            columns={[
              cell("id", "明細番号", 90, true),
              cell("product", "商品", 240),
              {
                key: "quantity",
                header: "数量",
                align: "end",
                width: 80,
                render: (r) => <Quantity value={r.quantity} />,
              },
              {
                key: "price",
                header: "単価",
                align: "end",
                width: 110,
                render: (r) => <Money value={r.price} decimals={2} />,
              },
              { key: "amount", header: "金額", align: "end", width: 110, render: (r) => <Money value={r.amount} /> },
              {
                key: "shipped",
                header: "出荷済数量",
                align: "end",
                width: 110,
                render: (r) => <Quantity value={r.shipped} />,
              },
              { key: "state", header: "状態", width: 140, render: (r) => <OrderLineMark value={r.state} /> },
            ]}
          />
          <h2>出荷実績</h2>
          <DataTable
            caption="出荷実績"
            subject="出荷実績"
            rows={[{ id: "SH000000000045", day: "2026-12-22", lot: "LOT-2611A", quantity: "20" }]}
            rowKey={(r) => r.id}
            columns={[
              cell("id", "出荷実績番号", 180, true),
              { key: "day", header: "出荷日", width: 120, render: (r) => <DateText value={r.day} /> },
              cell("lot", "ロット番号", 140, true),
              {
                key: "quantity",
                header: "出荷数量",
                align: "end",
                width: 100,
                render: (r) => <Quantity value={r.quantity} />,
              },
            ]}
          />
        </>
      }
      actions={[
        { id: "edit", kind: "primary", label: "受注を直す", onClick: noop },
        { id: "return", kind: "normal", label: "返品を登録", onClick: noop },
        { id: "approval", kind: "normal", label: "保留の承認へ進む", onClick: noop },
        {
          id: "cancel",
          kind: "danger",
          label: "受注を取り消す",
          onClick: noop,
          confirm: {
            message: message("MSG-C21", { 対象: "受注明細", 明細番号: "2" }).text,
            confirmLabel: "受注を取り消す",
            cancelLabel: "取り消さない",
          },
        },
        {
          id: "cutoff",
          kind: "danger",
          label: "残りを打ち切る",
          onClick: noop,
          confirm: {
            message: "出荷していない残りの数量を打ち切ります。打ち切ると戻せません。打ち切りますか。",
            confirmLabel: "残りを打ち切る",
            cancelLabel: "打ち切らない",
          },
        },
        { id: "back", kind: "back", label: "一覧へ戻る", onClick: noop },
      ]}
    />
  );
}

interface Price {
  id: number;
  from: string;
  price: string;
}

export function ProductEntrySample() {
  const [name, setName] = useState("滅菌手袋 M");
  const [code, setCode] = useState("P0001");
  const [category, setCategory] = useState("一般");
  const [unit, setUnit] = useState("箱");
  const [count, setCount] = useState("100");
  const [lot, setLot] = useState(true);
  const [expiry, setExpiry] = useState(true);
  const [prices, setPrices] = useState<Price[]>([{ id: 1, from: "2026-04-01", price: "1200.00" }]);
  const change = (id: number, patch: Partial<Price>) =>
    setPrices((list) => list.map((p) => (p.id === id ? { ...p, ...patch } : p)));
  return (
    <MasterEntryPage
      title="商品マスタ登録"
      number={{ label: "商品コード", value: code || "未入力" }}
      sections={
        <>
          <h2>商品</h2>
          <FieldGrid>
            <TextField label="商品コード" code required value={code} onChange={setCode} maxLength={20} />
            <TextField label="商品名" required value={name} onChange={setName} maxLength={200} />
            <SelectField
              label="医療機器分類"
              required
              value={category}
              onChange={setCategory}
              options={options(["一般", "管理", "高度管理", "医療機器でない"])}
            />
          </FieldGrid>
          <h2>単位</h2>
          <FieldGrid>
            <TextField label="販売単位" required value={unit} onChange={setUnit} />
            <NumberField label="入数" required value={count} onChange={setCount} min={1} />
          </FieldGrid>
          <h2>管理の要否</h2>
          <div className={styles.row}>
            <CheckField label="ロット番号を管理する" checked={lot} onChange={setLot} />
            <CheckField label="使用期限を管理する" checked={expiry} onChange={setExpiry} />
          </div>
          <h2>標準単価の履歴</h2>
          <LinesTable
            caption="標準単価の履歴"
            rows={prices}
            rowKey={(p) => String(p.id)}
            maxRows={20}
            onAddRow={() =>
              setPrices((list) => [...list, { id: Math.max(0, ...list.map((p) => p.id)) + 1, from: "", price: "" }])
            }
            onRemoveRow={(index) => setPrices((list) => list.filter((_, i) => i !== index))}
            columns={[
              {
                key: "from",
                header: "適用開始日",
                render: (p, _, input) => (
                  <DateField
                    label="適用開始日"
                    hideLabel
                    inputProps={input}
                    value={p.from}
                    onChange={(from) => change(p.id, { from })}
                  />
                ),
              },
              {
                key: "price",
                header: "標準単価",
                align: "end",
                render: (p, _, input) => (
                  <NumberField
                    label="標準単価"
                    hideLabel
                    inputProps={input}
                    size={10}
                    decimals={2}
                    min={0}
                    value={p.price}
                    onChange={(price) => change(p.id, { price })}
                  />
                ),
              },
            ]}
          />
        </>
      }
      actions={[
        { id: "save", kind: "primary", label: "商品を登録", onClick: noop },
        { id: "update", kind: "normal", label: "商品を変更", onClick: noop },
        { id: "price", kind: "normal", label: "標準単価を足す", onClick: noop },
        { id: "back", kind: "back", label: "一覧へ戻る", onClick: noop },
      ]}
    />
  );
}

export function MenuSample() {
  return (
    <MenuPage
      title="メニュー"
      notices={
        <NoticeCounts
          items={[
            { label: "取込エラーの注文", count: 2, to: "/catalog/pt-11", kind: "エラー" },
            { label: "販売許可の期限が近い医療機関", count: 4, to: "/catalog/pt-04", kind: "注意" },
          ]}
        />
      }
    />
  );
}

export function LoginSample() {
  const [loginId, setLoginId] = useState("");
  const [password, setPassword] = useState("");
  const [failed, setFailed] = useState(false);
  return (
    <LoginPage
      title="ログイン"
      entry={
        <form
          className={styles.section}
          noValidate
          onSubmit={(e) => {
            e.preventDefault();
            setFailed(true);
          }}
        >
          <h1>ログイン</h1>
          <p>販売管理（{document.documentElement.dataset.side === "portal" ? "医療機関向け" : "社内向け"}）</p>
          <TextField label="ログイン ID" required autoComplete="username" value={loginId} onChange={setLoginId} />
          <PasswordField
            label="パスワード"
            required
            autoComplete="current-password"
            value={password}
            onChange={setPassword}
          />
          <div className={styles.row}>
            <button type="submit" data-variant="primary">
              ログイン
            </button>
            <button type="button" data-variant="link">
              パスワードを忘れた方
            </button>
          </div>
          <p className={styles.note}>利用できる時間: 平日 7 時〜22 時・土曜 8 時〜17 時</p>
        </form>
      }
      result={
        failed && (
          <Message
            kind="エラー"
            text="ログイン ID かパスワードが違います。入力を確認して、もう一度ログインしてください。"
          />
        )
      }
    />
  );
}

export function PasswordChangeSample() {
  const [current, setCurrent] = useState("");
  const [next, setNext] = useState("");
  const [again, setAgain] = useState("");
  return (
    <SelfEntryPage
      title="パスワード変更"
      sections={
        <div className={styles.section}>
          <PasswordField
            label="今のパスワード"
            required
            autoComplete="current-password"
            value={current}
            onChange={setCurrent}
          />
          <PasswordField
            label="新しいパスワード"
            required
            hint="12〜64 文字"
            autoComplete="new-password"
            value={next}
            onChange={setNext}
          />
          <PasswordField
            label="新しいパスワード（確認用）"
            required
            autoComplete="new-password"
            value={again}
            onChange={setAgain}
            error={again !== "" && again !== next ? "新しいパスワードと同じ内容を入れてください。" : undefined}
          />
        </div>
      }
      result={<p className={styles.note}>仮のパスワードを使っている間は、変更するまでほかの画面を使えません。</p>}
      actions={[
        { id: "change", kind: "primary", label: "パスワードを変更", onClick: noop },
        { id: "back", kind: "back", label: "メニューに戻る", onClick: noop },
      ]}
    />
  );
}

export function GuideErrorSample() {
  return (
    <GuidePage
      title="エラー案内"
      guide={
        <GuidePanel
          title="この画面を使う権限がありません"
          what={message("MSG-C05").text}
          steps={["メニューに戻って、使える業務を選んでください。", "権限が必要なときは、問合せ窓口へご連絡ください。"]}
          actions={[{ label: "ヘルプ・問合せ窓口", to: "/catalog/pt-14" }]}
          contact="問合せ窓口: 営業日の 9 時から 17 時まで"
        />
      }
      actions={[{ id: "back", kind: "back", label: "メニューに戻る", onClick: noop }]}
    />
  );
}
