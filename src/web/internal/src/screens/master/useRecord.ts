// 登録の画面が開いている 1 件の読み込みと、1 回ずつの操作（SC-06・07・08・29・36）
import { useEffect, useRef, useState } from "react";
import { useSubmitOnce } from "../../../../shared";
import { ApiError, request } from "../../../../shared/app/api";
import { useFailure, type ScreenText } from "../../../../shared/app/failure";
import { useNotify } from "../../../../shared/app/notify";
import { errors as savedBy } from "../../../../shared/screen/SectionTabs";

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
  /** data を読んだときの id */
  const [readId, setReadId] = useState("");
  /** 失敗した操作。タブのある画面では操作の名前（SectionTabs.ts の表と同じ）、無い画面では区画の名前 */
  const [failed, setFailed] = useState("");
  /** 操作が失敗した回数（画面の確認も数える）。誤りのあるタブを開く合図 */
  const [failures, setFailures] = useState(0);
  const current = useRef(id);
  current.current = id;
  const asked = useRef("");
  const act = useSubmitOnce((run: () => Promise<void>) => run());

  /** 1 回読む。読めなければ、その失敗を返す */
  const load = async (): Promise<unknown> => {
    if (!id) return null;
    try {
      const found = await read();
      if (current.current !== id) return null;
      setData(() => found);
      setReadId(id);
      return null;
    } catch (error) {
      return current.current === id ? error : null;
    }
  };

  useEffect(() => {
    if (asked.current === id) return;
    asked.current = id;
    if (id) void load().then((error) => error !== null && failure.report(error, { load: true }));
    else setData(null);
    // id が変わったときだけ
  }, [id]);

  const operate = (action: string, run: () => Promise<string | Done>, texts: OperationTexts = {}, after?: () => Promise<unknown> | void) =>
    void act.submit(async () => {
      failure.clear();
      setFailed("");
      try {
        const result = await run();
        const done: Done = typeof result === "string" ? { text: result } : result;
        const others = after?.();
        const error = (await load()) ?? (await others) ?? null;
        if (error === null) notify({ kind: "完了", ...done });
        else failure.unread(error, done);
      } catch (error) {
        setFailed(action);
        setFailures((count) => count + 1);
        const found = typeof texts !== "function" ? texts : error instanceof ApiError ? texts(error) : {};
        failure.report(error, { texts: found });
      }
    });

  /** 失敗した操作が name（操作の名前か、保存するタブ）の欄に当たるか */
  const failedOn = (name: string) => name === failed || name in savedBy({ errors: { [name]: 1 }, action: failed });

  /** API が返した項目ごとの誤り。name は operate に渡した名前か、その操作が保存するタブ */
  const errorsOf = (name: string): Readonly<Record<string, string>> => (failedOn(name) ? failure.fields : {});

  /** 直した欄の、API が返した誤りを消す。ほかのタブに同じ名前の欄があっても、そちらの誤りは残す */
  const fix = (name: string, fields: readonly string[]) => {
    if (failedOn(name)) failure.fix(fields);
  };

  /** 「読み直す」を押したとき。読む間は、操作の途中と同じに欄を直せなくする。読めたら after で入れかけを捨てる */
  const reload = (after?: () => void) =>
    void act.submit(async () => {
      const error = await load();
      if (error !== null) {
        failure.report(error);
        return;
      }
      failure.clear();
      after?.();
    });

  const invalid = (action: string) => {
    failure.clear();
    setFailed(action);
    setFailures((count) => count + 1);
    failure.invalid();
  };

  return {
    data: id ? data : null,
    loading: id !== "" && data === null,
    /** 別の 1 件を読んでいて、出している 1 件がまもなく替わる */
    reading: id !== "" && readId !== id,
    failure,
    busy: act.busy,
    operate,
    errorsOf,
    fix,
    invalid,
    failed,
    failures,
    reload,
  };
}
