// 土台の見本: 色・字・余白、書式、共通メッセージ、状態の印
import { DateText, DateTimeText, Code, Flag, Money, Quantity } from "../../parts/Formats";
import { Message } from "../../parts/Message";
import { StatusMark, ToneMark } from "../../parts/StatusMark";
import { message } from "../../messages";
import table from "../../messages.json";
import { ORDER_LINE_STATUSES } from "../../statuses";
import styles from "../Catalog.module.css";

const COLORS = [
  "文字",
  "補足の文字",
  "地",
  "面",
  "見出しの面",
  "縞の面",
  "操作",
  "操作の文字",
  "罫線",
  "細い罫線",
  "焦点の枠",
  "エラー",
  "注意",
  "完了",
  "取り消し",
];
const FONTS = [
  ["大", "画面の名前"],
  ["中", "区画の見出し"],
  ["小", "社内の画面の本文と表"],
  ["携帯", "医療機関向けの本文と入力の欄"],
];
const SPACES = ["狭い", "標準", "広い", "区画の間"];

export function Tokens() {
  return (
    <>
      <section className={styles.section}>
        <h2>色</h2>
        <div className={`${styles.frame} ${styles.wide}`}>
          <table className={styles.table}>
            <thead>
              <tr>
                <th scope="col">使いどころ</th>
                <th scope="col">色</th>
              </tr>
            </thead>
            <tbody>
              {COLORS.map((name) => (
                <tr key={name}>
                  <th scope="row">{name}</th>
                  <td>
                    <span className={styles.swatch} style={{ background: `var(--color-${name})` }} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>
      <section className={styles.section}>
        <h2>字の大きさ</h2>
        {FONTS.map(([name, use]) => (
          <p key={name} style={{ fontSize: `var(--font-${name})` }}>
            {name}: {use}
          </p>
        ))}
        <p style={{ fontFamily: "var(--family-番号の書体)" }}>番号の書体: 000000000120 / 1,234,567円</p>
      </section>
      <section className={`${styles.section} ${styles.frame}`}>
        <h2>余白</h2>
        {SPACES.map((name) => (
          <div key={name}>
            {name}
            <span className={styles.bar} style={{ width: `var(--space-${name})` }} />
          </div>
        ))}
      </section>
    </>
  );
}

const FORMAT_ROWS = [
  { name: "money", label: "金額", input: "1234567", shown: <Money value={1234567} /> },
  {
    name: "money-decimal",
    label: "単価（小数 2 桁）",
    input: '"1234.5"',
    shown: <Money value="1234.5" decimals={2} />,
  },
  { name: "money-negative", label: "金額（値引き・返品）", input: "-1200", shown: <Money value={-1200} /> },
  { name: "money-zero", label: "金額が 0", input: "0", shown: <Money value={0} /> },
  { name: "money-empty", label: "値が無い", input: "null", shown: <Money value={null} /> },
  { name: "quantity", label: "数量", input: "1200・箱", shown: <Quantity value={1200} unit="箱" /> },
  { name: "quantity-zero", label: "数量が 0", input: "0・箱", shown: <Quantity value={0} unit="箱" /> },
  { name: "date", label: "日付", input: "2026-01-05", shown: <DateText value="2026-01-05" /> },
  {
    name: "datetime",
    label: "日時（日本時間）",
    input: "2026-12-24T15:05:00Z",
    shown: <DateTimeText value="2026-12-24T15:05:00Z" />,
  },
  { name: "code", label: "番号とコード", input: "000120", shown: <Code value="000120" /> },
  { name: "flag-on", label: "緊急の受注", input: "true・緊急", shown: <Flag value={true} word="緊急" /> },
  { name: "flag-off", label: "緊急でない受注", input: "false", shown: <Flag value={false} word="緊急" /> },
];

export function Formats() {
  return (
    <div className={styles.frame}>
      <table className={`${styles.table} ${styles.keep}`}>
        <thead>
          <tr>
            <th scope="col">項目</th>
            <th scope="col">持っている値</th>
            <th scope="col">画面の表し方</th>
          </tr>
        </thead>
        <tbody>
          {FORMAT_ROWS.map((row) => (
            <tr key={row.name} data-testid={`format-${row.name}`}>
              <th scope="row">{row.label}</th>
              <td>{row.input}</td>
              <td data-testid="value">{row.shown}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const INSERTS = { 対象: "受注", 番号: "000000000120", 上限: "1,000", 明細番号: "3" };

export function Messages() {
  return (
    <div className={styles.frame}>
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">画面に出る知らせ</th>
            <th scope="col">番号</th>
          </tr>
        </thead>
        <tbody>
          {table.map(({ id }) => {
            const { kind, text } = message(id, INSERTS);
            return (
              <tr key={id} data-testid={`msg-${id}`}>
                <td>
                  <Message kind={kind} text={text} />
                </td>
                <td className={styles.number}>{id}</td>
              </tr>
            );
          })}
        </tbody>
      </table>
    </div>
  );
}

export function Statuses() {
  return (
    <>
      <section className={styles.section}>
        <h2>印の 5 種類</h2>
        <div className={styles.row}>
          <StatusMark kind="受注明細" status="確定" data-testid="status-完了" />
          <StatusMark kind="受注明細" status="保留" data-testid="status-注意" />
          <ToneMark label="拒否" tone="エラー" data-testid="status-エラー" />
          <StatusMark kind="受注明細" status="取り消し" data-testid="status-取り消し" />
          <ToneMark label="処理の途中" tone="操作" data-testid="status-操作" />
        </div>
      </section>
      <section className={styles.section}>
        <h2>受注明細の状態（画面に出す順）</h2>
        <div className={styles.row}>
          {ORDER_LINE_STATUSES.map((s) => (
            <StatusMark key={s.value} kind="受注明細" status={s.value} />
          ))}
        </div>
      </section>
    </>
  );
}
