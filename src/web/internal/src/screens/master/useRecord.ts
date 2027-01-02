// 登録の画面が開いている 1 件の読み込みと、1 回ずつの操作（SC-06・07・08・29・36）
import { useEffect, useRef, useState } from "react";
import { useLocation, useSearchParams } from "react-router";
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

/** 登録した 1 件へ移るときの、移り方と印。戻るボタンで新しい登録の欄へ戻さない */
export const REGISTERED = { replace: true, state: { registered: true } } as const;

/**
 * ?code= で開く登録の画面の、開いている 1 件と、画面を作り直す合図（key）。
 * 登録した 1 件へ移るときだけは作り直さない（読み込めなかったときに、入れた値を残す）
 */
export function useOpenedCode(): { code: string; key: number } {
  const [params] = useSearchParams();
  const { state } = useLocation();
  const code = params.get("code") ?? "";
  const [entry, setEntry] = useState({ code, key: 0 });
  if (entry.code !== code) {
    const registered = entry.code === "" && (state as { registered?: boolean } | null)?.registered === true;
    setEntry({ code, key: entry.key + (registered ? 0 : 1) });
  }
  return { code, key: entry.key };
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
  /** 登録できて、これから移る先の id。道筋が替わるまでの描き直しで、前の id（空）に戻さない */
  const coming = useRef("");
  if (id !== "") coming.current = "";
  current.current = coming.current || id;
  const asked = useRef("");
  /** 登録できて、これから開く 1 件 */
  const created = useRef<{ id: string; read: () => Promise<T> } | null>(null);
  const act = useSubmitOnce((run: () => Promise<void>) => run());

  /** 1 回読む。読めなければ、その失敗を返す */
  const load = async (target = { id, read }): Promise<unknown> => {
    if (!target.id) return null;
    try {
      const found = await target.read();
      if (current.current !== target.id) return null;
      setData(() => found);
      setReadId(target.id);
      return null;
    } catch (error) {
      return current.current === target.id ? error : null;
    }
  };

  /** 操作の after で、登録できた 1 件へ移る。読むのは操作の後の読み直しなので、失敗しても画面を替えない（DC-250・DC-254） */
  const openCreated = (next: string, readNext: () => Promise<T> = () => request<T>(next)) => {
    created.current = { id: next, read: readNext };
    asked.current = next;
    coming.current = next;
  };

  useEffect(() => {
    if (asked.current === id) return;
    asked.current = id;
    if (id) void load().then((error) => error !== null && failure.report(error, { load: true }));
    else {
      setData(null);
      setReadId("");
    }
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
        const opening = created.current;
        created.current = null;
        if (opening) current.current = opening.id;
        const unread = await load(opening ?? undefined);
        // 読めなくても、読んでいる途中のままにしない
        if (opening && unread !== null) setReadId(opening.id);
        const error = unread ?? (await others) ?? null;
        if (failure.left()) return;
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

  /** 「読み直す」を押したとき。読む間は、操作の途中と同じに欄を直せなくする。others は一緒に読む一覧。全部読めたら after で入れかけを捨てる */
  const reload = (after?: () => void, others?: () => Promise<unknown> | undefined) =>
    void act.submit(async () => {
      const rest = others?.();
      const error = (await load()) ?? (await rest) ?? null;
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
    /** 登録できたが、まだ読み込めていない。入れた値を残して「読み直す」を出す */
    unread: id !== "" && data === null && readId === id,
    /** 別の 1 件を読んでいて、出している 1 件がまもなく替わる */
    reading: id !== "" && readId !== id,
    failure,
    busy: act.busy,
    operate,
    errorsOf,
    fix,
    invalid,
    openCreated,
    failed,
    failures,
    reload,
  };
}
