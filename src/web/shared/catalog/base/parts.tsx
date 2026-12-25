// 部品の見本（PA-01・07〜12・14〜17・19）。値はすべて架空
import { useState } from "react";
import { Link } from "react-router";
import { ActionBar, type Action } from "../../parts/ActionBar";
import { AppShell } from "../../parts/AppShell";
import { ShellProvider, type MenuGroup } from "../../parts/ShellProvider";
import { ConflictNotice, useSubmitOnce } from "../../parts/Concurrency";
import { CalendarTable, dayOfWeek } from "../../parts/CalendarTable";
import { TargetTabs } from "../../parts/TargetTabs";
import { FieldList } from "../../parts/FieldList";
import { CheckField, DateField, MultiSelectField, NumberField, PasswordField, SelectField, TextField } from "../../parts/Fields";
import { Code, DateText, DateTimeText, Flag, Money, Quantity } from "../../parts/Formats";
import { GuidePanel } from "../../parts/GuidePanel";
import { Progress, TableSkeleton } from "../../parts/Loading";
import { ConfirmDialog, Message, ToastRegion, useToasts } from "../../parts/Message";
import { NoticeCounts, type NoticeCount } from "../../parts/NoticeCounts";
import { Permitted } from "../../parts/Permitted";
import { StatusMark } from "../../parts/StatusMark";
import { message, messageForCode } from "../../messages";
import { APPROVAL_STATUSES, LICENSE_EXPIRIES, ORDER_LINE_STATUSES, SALES_STATUSES, TRADE_STATUSES } from "../../statuses";
import { postalCodeError } from "../../validation";
import styles from "../Catalog.module.css";

export function ActionBarSample() {
  const [last, setLast] = useState("");
  const actions: Action[] = [
    { id: "back", kind: "back", label: "一覧へ戻る", onClick: () => setLast("一覧へ戻る") },
    {
      id: "cancel",
      kind: "danger",
      label: "受注を取り消す",
      onClick: () => setLast("受注を取り消す"),
      confirm: {
        message: message("MSG-C11", { 対象: "受注", 番号: "000000000120" }).text,
        confirmLabel: "受注を取り消す",
        cancelLabel: "取り消さない",
      },
    },
    { id: "copy", kind: "normal", label: "内容を写して新しく入力", onClick: () => setLast("内容を写して新しく入力") },
    { id: "save", kind: "primary", label: "受注を登録", onClick: () => setLast("受注を登録") },
  ];
  return (
    <>
      <p>主な操作は Ctrl と Enter、戻るは Esc でも動きます。取り返せない操作は確認の窓を通ります。</p>
      <p>
        押した操作: <output data-testid="last-action">{last}</output>
      </p>
      <ActionBar actions={actions} />
    </>
  );
}

export function MessageSample() {
  const { toasts, show, dismiss } = useToasts();
  const [asking, setAsking] = useState(false);
  const [answer, setAnswer] = useState("");
  return (
    <>
      <section className={styles.section}>
        <h2>画面の右上に出す知らせ</h2>
        <p>完了は 5 秒で消えます。注意とエラーは閉じるまで残ります。</p>
        <div className={styles.row}>
          <button type="button" onClick={() => show(messageForCode("DUPLICATE_REQUEST"))}>
            注意を出す
          </button>
          <button type="button" onClick={() => show(message("MSG-C17"))}>
            エラーを出す
          </button>
          <button type="button" onClick={() => show(message("MSG-C13", { 対象: "受注" }))}>
            完了を出す
          </button>
        </div>
      </section>
      <section className={styles.section}>
        <h2>画面の中に出す知らせ</h2>
        <Message {...message("MSG-C24")} />
        <Message {...message("MSG-C09")} />
      </section>
      <section className={styles.section}>
        <h2>確認の窓</h2>
        <button type="button" onClick={() => setAsking(true)}>
          入力を捨てて戻る
        </button>
        <p role="status">{answer}</p>
      </section>
      <ConfirmDialog
        open={asking}
        message={message("MSG-C12").text}
        confirmLabel="入力を捨てて戻る"
        cancelLabel="入力を続ける"
        onCancel={() => {
          setAsking(false);
          setAnswer("入力を続けます。");
        }}
        onConfirm={() => {
          setAsking(false);
          setAnswer("入力を捨てました。");
        }}
      />
      <ToastRegion toasts={toasts} onDismiss={dismiss} />
    </>
  );
}

const wait = (ms: number) => new Promise<void>((resolve) => window.setTimeout(resolve, ms));

export function ConflictSample() {
  const [count, setCount] = useState(0);
  const [reloaded, setReloaded] = useState(0);
  const { submit, busy } = useSubmitOnce(async () => {
    setCount((n) => n + 1);
    await wait(1500);
  });
  return (
    <>
      <section className={styles.section}>
        <h2>続けて押しても 1 回だけ受け付ける</h2>
        <button type="button" data-variant="primary" aria-disabled={busy || undefined} onClick={() => void submit()}>
          受注を登録
        </button>
        <p role="status">
          受け付けた回数: <span data-testid="submit-count">{count}</span>
        </p>
      </section>
      <section className={styles.section}>
        <h2>他の人が先に更新した</h2>
        <ConflictNotice onReload={() => setReloaded((n) => n + 1)} />
        <p role="status">{reloaded > 0 ? "読み直しました。" : ""}</p>
      </section>
      <section className={styles.section}>
        <h2>混み合っている</h2>
        <ConflictNotice code="LOCK_TIMEOUT" />
      </section>
    </>
  );
}

export function FormatPartSample() {
  return (
    <FieldList
      items={[
        { label: "受注番号", value: <Code value="000000000120" />, kind: "code" },
        { label: "受注日", value: <DateText value="2026-12-01" /> },
        { label: "受付日時", value: <DateTimeText value="2026-12-01T01:30:00Z" /> },
        { label: "数量", value: <Quantity value={1200} unit="箱" />, kind: "number" },
        { label: "単価", value: <Money value="1234.50" decimals={2} />, kind: "number" },
        { label: "金額", value: <Money value="1481400" />, kind: "number" },
        { label: "区分", value: <Flag value word="緊急" /> },
        { label: "打ち切り日", value: <DateText value={null} /> },
      ]}
    />
  );
}

export function StatusPartSample() {
  return (
    <div className={styles.frame}>
      <table className={styles.table}>
        <thead>
          <tr>
            <th scope="col">明細番号</th>
            <th scope="col">状態</th>
          </tr>
        </thead>
        <tbody>
          {ORDER_LINE_STATUSES.map((s, i) => (
            <tr key={s.value}>
              <td className={styles.number}>{i + 1}</td>
              <td>
                <StatusMark kind="受注明細" status={s.value} />
              </td>
            </tr>
          ))}
        </tbody>
      </table>
      <p>
        {TRADE_STATUSES.map((s) => (
          <StatusMark key={s.value} kind="取引状態" status={s.value} />
        ))}
        {SALES_STATUSES.map((s) => (
          <StatusMark key={s.value} kind="販売状態" status={s.value} />
        ))}
        {APPROVAL_STATUSES.map((s) => (
          <StatusMark key={s.value} kind="承認状態" status={s.value} />
        ))}
        {LICENSE_EXPIRIES.map((s) => (
          <StatusMark key={s.value} kind="販売許可の期限" status={s.value} />
        ))}
      </p>
    </div>
  );
}

export function LoadingSample() {
  const [stopped, setStopped] = useState(false);
  return (
    <>
      <section className={styles.section}>
        <h2>一覧を読み込んでいる</h2>
        <div className={styles.wide}>
          <TableSkeleton rows={4} />
        </div>
      </section>
      <section className={styles.section}>
        <h2>時間のかかる出力</h2>
        {stopped ? (
          <p role="status">出力を中止しました。</p>
        ) : (
          <Progress label="受注の一覧を出しています" value={40} onCancel={() => setStopped(true)} />
        )}
      </section>
    </>
  );
}

const ROLES = [
  { value: "sales", label: "営業事務" },
  { value: "manager", label: "経理の課長" },
];

export function CalendarSample() {
  const [month, setMonth] = useState(1);
  const [changed, setChanged] = useState<Readonly<Record<string, boolean>>>({});
  const business = (date: string) => changed[date] ?? (dayOfWeek(date) > 0 && dayOfWeek(date) < 6);
  return (
    <>
      <TargetTabs
        items={[1, 2, 3].map((m) => ({ value: String(m), label: `${m}月` }))}
        value={String(month)}
        onChange={(v) => setMonth(Number(v))}
      />
      <CalendarTable
        caption="営業日カレンダーの見本"
        year={2027}
        month={month}
        isOff={(date) => !business(date)}
        columns={[
          {
            key: "business",
            header: "営業日",
            render: (date) => (
              <CheckField
                label={business(date) ? "営業日" : "休み"}
                checked={business(date)}
                onChange={(next) => setChanged({ ...changed, [date]: next })}
              />
            ),
          },
        ]}
      />
    </>
  );
}

export function PermittedSample() {
  const [role, setRole] = useState("sales");
  const approver = role === "manager";
  return (
    <>
      <p>使えない操作は出しません。役割を切り替えると、出る操作が変わります。</p>
      <div className={styles.row}>
        <SelectField label="役割" value={role} onChange={setRole} options={ROLES} />
      </div>
      <div className={styles.row}>
        <button type="button">受注を照会</button>
        <Permitted allowed={approver}>
          <button type="button" data-variant="primary">
            承認
          </button>
        </Permitted>
      </div>
    </>
  );
}

const MENU: MenuGroup[] = [
  {
    label: "受注",
    items: [
      { to: "/catalog/pa-14", label: "受注登録" },
      { to: "/catalog/pt-07", label: "受注照会" },
    ],
  },
  {
    label: "在庫",
    items: [{ to: "/catalog/pt-01", label: "在庫照会" }],
  },
];

const NOTICES: NoticeCount[] = [
  { label: "承認を待つ受注", count: 3, to: "/catalog/pt-12", kind: "注意" },
  { label: "取り込めなかった注文", count: 1, to: "/catalog/pt-11", kind: "エラー" },
];

export function AppShellSample() {
  const [expired, setExpired] = useState(false);
  return (
    <ShellProvider
      user={{ id: "sample", name: "営業事務 A",role: "営業事務", mustChangePassword: false }}
      passwordChangeTo="/catalog/pt-13"
      loginTo="/catalog/pt-10"
      sessionExpired={expired}
      notices={<NoticeCounts items={NOTICES} />}
      menu={MENU}
    >
    <AppShell title="見出しとメニュー" number={{ label: "受注番号", value: "000000000120" }}>
      <p>
        <Link to="/catalog">見本の目次へ</Link>
      </p>
      <p>見出しには画面の名前・ログインした人・役割・知らせ・問合せ窓口を置きます。左のメニューは畳めます。</p>
      <div className={styles.row}>
        <button type="button" onClick={() => setExpired(true)}>
          ログインの期限切れを受けたとき
        </button>
      </div>
    </AppShell>
    </ShellProvider>
  );
}

export function FieldSample() {
  const [quantity, setQuantity] = useState("1");
  const [note, setNote] = useState("");
  const [date, setDate] = useState("");
  const [center, setCenter] = useState("");
  const [urgent, setUrgent] = useState(false);
  const [statuses, setStatuses] = useState<string[]>([]);
  const [password, setPassword] = useState("");
  const [postal, setPostal] = useState("1000");
  const [submitted, setSubmitted] = useState(false);
  return (
    <div className={styles.section}>
      <NumberField label="数量" required showErrors={submitted} value={quantity} onChange={setQuantity} min={1} max={9999} unit="箱" hint="1〜9,999" />
      <TextField label="備考" value={note} onChange={setNote} maxLength={200} hint="例: 午後の便で届ける" />
      <TextField label="郵便番号" code maxLength={8} check={postalCodeError} showErrors={submitted} value={postal} onChange={setPostal} />
      <DateField label="納品希望日" required showErrors={submitted} min="2026-12-01" value={date} onChange={setDate} hint="2026/12/1 以降" />
      <SelectField
        label="物流センター"
        required
        showErrors={submitted}
        value={center}
        onChange={setCenter}
        placeholder="選んでください"
        options={[
          { value: "east", label: "東の物流センター" },
          { value: "west", label: "西の物流センター" },
        ]}
      />
      <CheckField label="緊急の受注" checked={urgent} onChange={setUrgent} />
      <MultiSelectField
        label="状態"
        values={statuses}
        onChange={setStatuses}
        options={ORDER_LINE_STATUSES.map((s) => ({ value: s.value, label: s.value }))}
      />
      <PasswordField label="パスワード" required showErrors={submitted} autoComplete="current-password" value={password} onChange={setPassword} />
      <button type="button" onClick={() => setSubmitted(true)}>
        登録を押したとき
      </button>
    </div>
  );
}

export function FieldListSample() {
  return (
    <FieldList
      items={[
        { label: "受注番号", value: "000000000120", kind: "code" },
        { label: "医療機関", value: "架空中央病院" },
        { label: "納品先", value: "架空中央病院 中央倉庫" },
        { label: "受注日", value: <DateText value="2026-12-01" /> },
        { label: "明細の数", value: <Quantity value={3} unit="行" />, kind: "number" },
        { label: "備考", value: "" },
        { label: "合計金額", value: <Money value="1481400" />, kind: "number", total: true },
      ]}
    />
  );
}

export function NoticeCountSample() {
  return (
    <>
      <p>件数の無い知らせは出しません。件数を押すと一覧へ進みます。</p>
      <NoticeCounts
        items={[
          ...NOTICES,
          { label: "出荷できない明細", count: 12, to: "/catalog/pt-01" },
          { label: "消し込んでいない入金", count: 0, to: "/catalog/pt-03" },
        ]}
      />
    </>
  );
}

export function GuideSample() {
  return (
    <>
      <GuidePanel
        title="ログインできませんでした"
        what="ログイン ID かパスワードが違います。"
        steps={["入力を確かめて、もう一度ログインしてください。", "パスワードを忘れたときは、問合せ窓口へご連絡ください。"]}
        actions={[{ label: "ログインに戻る", to: "/catalog/pt-10" }]}
        contact="問合せ窓口: 営業日の 9 時から 17 時まで"
      />
      <GuidePanel
        title="パスワードを変更しました"
        what="次のログインから新しいパスワードを使います。"
        actions={[{ label: "メニューに戻る", to: "/catalog/pt-09" }]}
        announce
      />
    </>
  );
}
