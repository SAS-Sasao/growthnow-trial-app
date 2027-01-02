// PA-21 処理の状況
import { useCallback, useEffect, useRef, useState, type ReactNode } from "react";
import { formatDateTime } from "../format";
import { messageFromError, type CommonMessage } from "../messages";
import styles from "./JobStatus.module.css";
import { Message } from "./Message";

export interface JobStatusProps {
  receiptNo: string;
  /** 受け付けた時刻（ISO 8601） */
  receivedAt: string;
  /** 状況の言葉や状態の印 */
  status: ReactNode;
  /** 処理が終わったら true（自動の確認をやめる） */
  finished: boolean;
  /** 今の状況を取り直す。結果は呼び出し側が status と finished に反映する */
  onCheck: () => Promise<void>;
  intervalMs?: number;
}

export function JobStatus({ receiptNo, receivedAt, status, finished, onCheck, intervalMs = 5000 }: JobStatusProps) {
  const [auto, setAuto] = useState(true);
  const [failed, setFailed] = useState<CommonMessage | null>(null);
  const busy = useRef(false);
  const latest = useRef(onCheck);
  latest.current = onCheck;

  const check = useCallback(async () => {
    if (busy.current) return;
    busy.current = true;
    try {
      await latest.current();
      setFailed(null);
    } catch (failure) {
      setFailed(messageFromError(failure));
    } finally {
      busy.current = false;
    }
  }, []);

  useEffect(() => {
    if (!auto || finished) return;
    const timer = window.setInterval(() => void check(), intervalMs);
    return () => window.clearInterval(timer);
  }, [auto, finished, intervalMs, check]);

  return (
    <div className={styles.root}>
      <dl className={styles.items}>
        <div>
          <dt>受け付けた番号</dt>
          <dd className={styles.number}>{receiptNo}</dd>
        </div>
        <div>
          <dt>受け付けた時刻</dt>
          <dd className={styles.number}>{formatDateTime(receivedAt)}</dd>
        </div>
        <div>
          <dt>状況</dt>
          <dd role="status">{status}</dd>
        </div>
      </dl>
      {failed && <Message kind={failed.kind} text={failed.text} />}
      {!finished && (
        <div className={styles.actions}>
          <span>{auto ? "状況を自動で確認しています。" : "自動の確認を止めています。"}</span>
          <button type="button" onClick={() => setAuto(!auto)}>
            {auto ? "自動の確認を止める" : "自動の確認を始める"}
          </button>
          <button type="button" onClick={() => void check()}>
            今の状況を確認
          </button>
        </div>
      )}
    </div>
  );
}
