// API を呼ぶ口はここ 1 つ。同じ送り元の /api を呼ぶ（開発のサーバが API へ渡す）。
// UNAUTHENTICATED と PASSWORD_CHANGE_REQUIRED は、ここで土台（session）に知らせてから呼んだ側にも投げる
import { incomplete } from "../screen/DateEntry";
import { lateCode, WAIT_LIMIT_MS } from "../screen/WaitLimit";
import type { Problem } from "./types";

export type Side = "internal" | "portal";

export class ApiError extends Error {
  constructor(
    readonly code: string,
    readonly status: number,
    /** 項目の名前（要求の本文の末尾の名前）ごとの誤り */
    readonly fields: Readonly<Record<string, string>> = {},
  ) {
    super(code);
  }
}

interface Handlers {
  onUnauthenticated: () => void;
  onPasswordChangeRequired: () => void;
}

let handlers: Handlers | null = null;

export function setApiHandlers(next: Handlers | null): void {
  handlers = next;
}

export type Query = Readonly<Record<string, string | number | readonly string[] | undefined>>;

export interface RequestOptions {
  method?: "GET" | "POST" | "PUT";
  body?: unknown;
  query?: Query;
  signal?: AbortSignal;
  /** ログインしているかを確かめる呼び出し。401 を土台に知らせない */
  quiet?: boolean;
}

function queryString(query: Query = {}): string {
  const params = new URLSearchParams();
  for (const [name, value] of Object.entries(query)) {
    if (value === undefined || value === "") continue;
    if (typeof value === "object") {
      if (value.length > 0) params.set(name, value.join(","));
    } else params.set(name, String(value));
  }
  const text = params.toString();
  return text ? `?${text}` : "";
}

const CODE_BY_STATUS: Readonly<Record<number, string>> = {
  400: "VALIDATION_ERROR",
  401: "UNAUTHENTICATED",
  403: "FORBIDDEN",
  404: "NOT_FOUND",
};

async function failure(response: Response): Promise<ApiError> {
  let problem: Problem = {};
  try {
    problem = (await response.json()) as Problem;
  } catch {
    // 本文が読めない（代理の誤りなど）ときは状態のコードから決める
  }
  const fields: Record<string, string> = {};
  for (const error of problem.errors ?? []) {
    const name = error.field?.split(".").pop();
    if (name) fields[name] = error.message ?? "";
  }
  return new ApiError(problem.code ?? CODE_BY_STATUS[response.status] ?? "INTERNAL_ERROR", response.status, fields);
}

/** 返事を待つ。本文を読み終える（read）までを 1 つの上限で数え、過ぎたら待つのをやめる */
async function exchange<T>(
  path: string,
  options: RequestOptions,
  read: (response: Response) => Promise<T>,
): Promise<T> {
  const waiting = new AbortController();
  const stop = () => waiting.abort();
  let late = false;
  const timer = setTimeout(() => {
    late = true;
    stop();
  }, WAIT_LIMIT_MS);
  if (options.signal?.aborted) stop();
  options.signal?.addEventListener("abort", stop);
  try {
    return await read(await open(path, options, waiting.signal));
  } catch (error) {
    if (late) throw new ApiError(lateCode(options.method ?? "GET", path), 0);
    throw error;
  } finally {
    clearTimeout(timer);
    options.signal?.removeEventListener("abort", stop);
  }
}

/**
 * 本文を自分で読む呼び出し（CSV の出力）。作るのに時間がかかるので、待つ上限は付けない。
 * 中止の合図（signal）は、本文を読み終えるまで効く
 */
export const send = (path: string, options: RequestOptions = {}): Promise<Response> =>
  open(path, options, options.signal);

async function open(
  path: string,
  { method = "GET", body, query, quiet }: RequestOptions,
  signal?: AbortSignal,
): Promise<Response> {
  // 画面の確認から漏れても、途中まで入れた日付を空や別の値として送らない
  if (incomplete(body) || incomplete(query)) throw new ApiError("VALIDATION_ERROR", 0);
  let response: Response;
  try {
    response = await fetch(`${path}${queryString(query)}`, {
      method,
      signal,
      credentials: "same-origin",
      headers: body === undefined ? undefined : { "Content-Type": "application/json" },
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new ApiError("INTERNAL_ERROR", 0);
  }
  if (response.ok) return response;
  const error = await failure(response);
  if (error.code === "UNAUTHENTICATED" && !quiet) handlers?.onUnauthenticated();
  if (error.code === "PASSWORD_CHANGE_REQUIRED") handlers?.onPasswordChangeRequired();
  throw error;
}

/** 1 回の呼び出しで読める件数の上限（openapi.yaml の size の maximum） */
export const MAX_PAGE_SIZE = 100;

/** 一覧の全部の行を、total に届くまで上限ずつ読む */
export async function readAll<T>(path: string, query: Query): Promise<T[]> {
  const items: T[] = [];
  for (let page = 1; ; page += 1) {
    const found = await request<{ items: T[]; total: number }>(path, {
      query: { ...query, page, size: MAX_PAGE_SIZE },
    });
    items.push(...found.items);
    if (found.items.length === 0 || items.length >= found.total) return items;
  }
}

export function request<T = void>(path: string, options: RequestOptions = {}): Promise<T> {
  return exchange(path, options, async (response) => {
    if (response.status === 204) return undefined as T;
    try {
      return (await response.json()) as T;
    } catch {
      throw new ApiError("INTERNAL_ERROR", response.status);
    }
  });
}
