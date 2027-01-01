// 画面の状態の見本（0 件・上限超え・読み込み中・失敗・確認・版の食い違い・押せない操作）
import { useState } from "react";
import { ActionBar } from "../../parts/ActionBar";
import { ConflictNotice } from "../../parts/Concurrency";
import { DataTable, LIST_LIMIT, type Column } from "../../parts/DataTable";
import { DateField, TextField } from "../../parts/Fields";
import { TableSkeleton } from "../../parts/Loading";
import { ConfirmDialog, Message } from "../../parts/Message";
import { message } from "../../messages";
import styles from "../Catalog.module.css";

interface OrderRow {
  orderNo: string;
  institution: string;
}

const ORDER_COLUMNS: Column<OrderRow>[] = [
  { key: "orderNo", header: "受注番号", render: (row) => row.orderNo, mono: true },
  { key: "institution", header: "医療機関", render: (row) => row.institution },
];

function OrderTable({ overLimit }: { overLimit?: boolean }) {
  return (
    <div>
      <DataTable
        caption="受注の一覧"
        subject="受注"
        columns={ORDER_COLUMNS}
        rows={[]}
        rowKey={(row) => row.orderNo}
        max={LIST_LIMIT}
        overLimit={overLimit}
      />
    </div>
  );
}

export function EmptyState() {
  return <OrderTable />;
}

export function LimitState() {
  return <OrderTable overLimit />;
}

const MANY: OrderRow[] = [
  { orderNo: "000000000120", institution: "架空中央病院" },
  { orderNo: "000000000119", institution: "架空駅前クリニック" },
  { orderNo: "000000000118", institution: "架空みなと病院" },
];

/** 上限を超えても、上限までの行は出す一覧 */
export function LimitRowsState() {
  return (
    <div>
      <DataTable
        caption="回収の対象の一覧"
        subject="回収の対象"
        columns={ORDER_COLUMNS}
        rows={MANY}
        rowKey={(row) => row.orderNo}
        overLimit
        overLimitMode="rows"
      />
    </div>
  );
}

export function LoadingState() {
  return <TableSkeleton />;
}

export function ErrorState() {
  const [date, setDate] = useState("2026-11-30");
  return (
    <>
      <Message {...message("MSG-C17")} />
      <div className={styles.section}>
        <DateField
          label="納品希望日"
          value={date}
          onChange={setDate}
          error={date < "2026-12-01" ? "納品希望日は、受注日の 2026/12/1 より後の日を入れてください。" : undefined}
        />
      </div>
    </>
  );
}

export function ConfirmState() {
  const [asking, setAsking] = useState(false);
  const [done, setDone] = useState(false);
  return (
    <>
      <div className={styles.section}>
        <p>受注番号 000000000120 の受注</p>
        <button type="button" data-variant="danger" onClick={() => setAsking(true)}>
          受注を取り消す
        </button>
        <p role="status">{done ? message("MSG-C20", { 対象: "受注" }).text : ""}</p>
      </div>
      <ConfirmDialog
        open={asking}
        danger
        message={message("MSG-C11", { 対象: "受注", 番号: "000000000120" }).text}
        confirmLabel="はい（取り消す）"
        cancelLabel="いいえ（取り消さない）"
        onCancel={() => setAsking(false)}
        onConfirm={() => {
          setAsking(false);
          setDone(true);
        }}
      />
    </>
  );
}

export function ConflictState() {
  const [note, setNote] = useState("");
  const [reloaded, setReloaded] = useState(false);
  return (
    <>
      <ConflictNotice onReload={() => setReloaded(true)} />
      <div className={styles.section}>
        <TextField label="備考" value={note} onChange={setNote} />
        <p role="status">{reloaded ? "新しい内容を読み直しました。入力は残しています。" : ""}</p>
      </div>
    </>
  );
}

export function DisabledState() {
  const [count, setCount] = useState(0);
  return (
    <>
      <p>
        登録した回数: <span data-testid="submit-count">{count}</span>
      </p>
      <ActionBar
        actions={[
          {
            id: "save",
            kind: "primary",
            label: "受注を登録",
            disabledReason: "明細が 1 行も無いため、登録できません。",
            onClick: () => setCount((n) => n + 1),
          },
          { id: "back", kind: "back", label: "一覧へ戻る", onClick: () => window.history.back() },
        ]}
      />
    </>
  );
}
