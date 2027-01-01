// 登録の画面が開いている 1 件の読み込みと、1 回ずつの操作（SC-06・07・08・29・36）
import { useEffect, useRef, useState } from "react";
import { useSubmitOnce } from "../../../../shared";
import { ApiError, request } from "../../../../shared/app/api";
import { useFailure, type ScreenText } from "../../../../shared/app/failure";
import { useNotify } from "../../../../shared/app/notify";

export type OperationTexts = Readonly<Record<string, ScreenText>> | ((error: ApiError) => Readonly<Record<string, ScreenText>>);

/** 完了の窓の文と、何についてかの行 */
export interface Done {
  text: string;
  target?: string;
  /** 窓を閉じた後（登録した 1 件を開き直すなど） */
  onClose?: () => void;
}

/**
 * id は開いている 1 件の名前（API の道筋など）。空なら新しい登録で、何も読まない。
 * read は id の道筋を 1 回読むのと違う読み方のときだけ渡す。id が変わったら読み直し、遅れて届いた前の 1 件は捨てる
 */
export function useRecord<T>(id: string, read: () => Promise<T> = () => request<T>(id)) {
  const failure = useFailure();
  const notify = useNotify();
  const [data, setData] = useState<T | null>(null);
  const [failedBlock, setFailedBlock] = useState("");
  /** 操作が失敗した回数（画面の確認も数える）。誤りのあるタブを開く合図 */
  const [failures, setFailures] = useState(0);
  const current = useRef(id);
  current.current = id;
  const asked = useRef("");
  const act = useSubmitOnce((run: () => Promise<void>) => run());

  const reload = async () => {
    if (!id) return;
    try {
      const found = await read();
      if (current.current === id) setData(() => found);
    } catch (error) {
      if (current.current === id) failure.report(error, { load: true });
    }
  };

  useEffect(() => {
    if (asked.current === id) return;
    asked.current = id;
    if (id) void reload();
    else setData(null);
    // id が変わったときだけ
  }, [id]);

  const operate = (block: string, run: () => Promise<string | Done>, texts: OperationTexts = {}, after?: () => void) =>
    void act.submit(async () => {
      failure.clear();
      setFailedBlock("");
      try {
        const done = await run();
        after?.();
        await reload();
        notify({ kind: "完了", ...(typeof done === "string" ? { text: done } : done) });
      } catch (error) {
        setFailedBlock(block);
        setFailures((count) => count + 1);
        const found = typeof texts !== "function" ? texts : error instanceof ApiError ? texts(error) : {};
        failure.report(error, { texts: found });
      }
    });

  const errorsOf = (block: string): Readonly<Record<string, string>> => (block === failedBlock ? failure.fields : {});

  const invalid = (block: string) => {
    failure.clear();
    setFailedBlock(block);
    setFailures((count) => count + 1);
    failure.invalid();
  };

  return {
    data: id ? data : null,
    loading: id !== "" && data === null,
    failure,
    busy: act.busy,
    operate,
    errorsOf,
    invalid,
    failedBlock,
    failures,
    reload,
  };
}
