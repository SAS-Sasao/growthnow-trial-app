// サーバーの返事を待つ上限。過ぎたら待つのをやめ、画面を使えるように戻す
export const WAIT_LIMIT_MS = 30_000;

/** 登録・変更・削除の返事が、上限までに来なかった。サーバーで済んだかは分からない */
export const NO_REPLY = "NO_REPLY";

const LATE = "サーバーの返事が 30 秒ありません。済んだか分かりません。";

export const NO_REPLY_TEXT = `${LATE}もう一度押す前に、一覧か、開き直した画面で、済んでいないことを確かめてください。`;

export const NO_REPLY_PASSWORD = `${LATE}もう一度押す前に、新しいパスワードでログインできるかを確かめてください。`;

/** 何度しても増えない操作。読み込みと同じに、いつもの失敗として知らせる */
const REPEATABLE = ["/api/auth/local/login", "/api/internal/auth/logout", "/api/portal/auth/logout"];

/** 上限までに返事が来なかったときの、エラーのコード */
export const lateCode = (method: string, path: string): string =>
  method === "GET" || REPEATABLE.includes(path) ? "INTERNAL_ERROR" : NO_REPLY;
