// PA-18 バーコードの読み取り。カメラは持たず、読み取りの口（scanner）を業務の画面が差し込む
import { useId, useRef, useState, type ReactNode } from "react";
import { EMPTY, formatQuantity } from "../format";
import { messageFromError } from "../messages";
import { CAPTURE_METHODS, type CaptureMethod } from "../statuses";
import styles from "./BarcodeReader.module.css";
import { isComposing } from "./ime";
import { Message } from "./Message";

/** 読取方法の区分の値（statuses.ts の並び） */
export type ReadMethod = CaptureMethod;

const [SCANNED, TYPED] = CAPTURE_METHODS;

export interface BarcodeRead {
  id: string;
  code: string;
  method: ReadMethod;
  /** 商品名などの引いた結果（columns を渡さないときの「内容」の列） */
  detail?: ReactNode;
}

export interface BarcodeColumn<Item> {
  key: string;
  header: string;
  render: (item: Item) => ReactNode;
}

export interface ScannerHandlers {
  onRead: (code: string) => void;
  /** 読めなかったとき。手で入れる欄へ移る */
  onFail: () => void;
}

export interface BarcodeReaderProps<Item extends BarcodeRead = BarcodeRead> {
  /** 何を読むかの説明 */
  description: string;
  items: readonly Item[];
  /** 追加できたら true。false や失敗のときは「追加しました」と伝えず、手で入れた字を残す */
  onAdd: (code: string, method: ReadMethod) => Promise<boolean>;
  onRemove?: (id: string) => void;
  /** 読み取りの枠の中身（カメラの映像や開始のボタン） */
  scanner?: (handlers: ScannerHandlers) => ReactNode;
  /** 手で入れるときに番号と一緒に入れる欄（数量・使用日など）。値は呼び出し側が持つ */
  manualFields?: ReactNode;
  /** 結果の行の中身の列 */
  columns?: readonly BarcodeColumn<Item>[];
}

export function BarcodeReader<Item extends BarcodeRead = BarcodeRead>({
  description, items, onAdd, onRemove, scanner, manualFields, columns,
}: BarcodeReaderProps<Item>) {
  const id = useId();
  const input = useRef<HTMLInputElement>(null);
  const adding = useRef(false);
  const [manual, setManual] = useState("");
  const [notice, setNotice] = useState("");
  // 追加できなかったときの誤りの文（役割 alert）
  const [failure, setFailure] = useState("");
  const shownColumns: readonly BarcodeColumn<Item>[] = columns ?? [
    { key: "detail", header: "内容", render: (item) => item.detail ?? EMPTY },
  ];

  const add = async (code: string, method: ReadMethod): Promise<boolean> => {
    setNotice("");
    setFailure("");
    try {
      const added = await onAdd(code, method);
      if (added) setNotice(`番号 ${code} を追加しました（${method}）。`);
      else setFailure(`番号 ${code} は追加できませんでした。`);
      return added;
    } catch (error) {
      setFailure(messageFromError(error).text);
      return false;
    }
  };
  const addManual = async () => {
    const code = manual.trim();
    if (!code || adding.current) return;
    adding.current = true;
    try {
      if (await add(code, TYPED)) {
        setManual("");
        input.current?.focus();
      }
    } finally {
      adding.current = false;
    }
  };

  return (
    <div className={styles.root}>
      <div className={styles.frame} role="group" aria-labelledby={`${id}-description`}>
        <p id={`${id}-description`} className={styles.description}>{description}</p>
        {scanner?.({
          onRead: (code) => void add(code, SCANNED),
          onFail: () => {
            setNotice("読み取れませんでした。番号を手で入れてください。");
            input.current?.focus();
          },
        })}
      </div>
      <div
        className={styles.manual}
        onKeyDown={(e) => {
          if (e.key !== "Enter" || e.ctrlKey || e.metaKey || !(e.target instanceof HTMLInputElement)) return;
          e.preventDefault();
          if (!isComposing(e)) void addManual();
        }}
      >
        <label htmlFor={`${id}-code`}>番号を手で入れる</label>
        <input
          ref={input}
          id={`${id}-code`}
          type="text"
          inputMode="numeric"
          autoComplete="off"
          value={manual}
          onChange={(e) => setManual(e.target.value)}
        />
        {manualFields}
        <button type="button" onClick={() => void addManual()}>番号を追加</button>
      </div>
      <p role="status" className={styles.notice}>{notice}</p>
      {failure && <Message kind="エラー" text={failure} />}
      <div className={styles.result}>
        <table className={styles.table}>
          <caption>読み取りの結果 {formatQuantity(items.length, "件")}</caption>
          <thead>
            <tr>
              <th scope="col">番号</th>
              <th scope="col">読取方法</th>
              {shownColumns.map((column) => (
                <th key={column.key} scope="col">{column.header}</th>
              ))}
              {onRemove && <th scope="col">操作</th>}
            </tr>
          </thead>
          <tbody>
            {items.map((item) => (
              <tr key={item.id}>
                <td className={styles.code}>{item.code}</td>
                <td>{item.method}</td>
                {shownColumns.map((column) => (
                  <td key={column.key}>{column.render(item)}</td>
                ))}
                {onRemove && (
                  <td>
                    <button type="button" aria-label={`番号 ${item.code} の行を消す`} onClick={() => onRemove(item.id)}>
                      行を消す
                    </button>
                  </td>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
