// PA-23 窓を閉じた後に戻る所を、画面の中から探す。どこへ戻るかの決まりは screen/ReturnTarget.ts
const FIELDS = "input:not([type=hidden]), select, textarea";
// 登録の欄の区画（PA-22）と、登録・伝票・本人の入力の型の区画
const ENTRY = [
  "[data-entry]",
  ...["選んだ 1 件", "登録の内容", "伝票の見出し", "入力"].map((name) => `main section[aria-label="${name}"]`),
].join(", ");

/** 窓を開く前の欄かボタン。「元の所」へ戻るときの名前 */
export const ORIGIN = "元の欄かボタン";

let last: HTMLElement | null = null;
if (typeof document !== "undefined") {
  // 押せなくなったボタンからは焦点が外れるので、窓の外で最後に選んでいた物を覚えておく
  document.addEventListener("focusin", ({ target }) => {
    if (target instanceof HTMLElement && !target.closest("dialog")) last = target;
  });
}

const shows = (e: Element) => e.isConnected && e.checkVisibility({ visibilityProperty: true });
// 返事を待つ間だけ直せない欄（data-working）は、戻り先に数える
const usable = (e: Element | null | undefined): e is HTMLElement =>
  e instanceof HTMLElement && shows(e) && !e.matches(":disabled, [aria-disabled=true], [readonly]:not([data-working])");
const firstIn = (scope: ParentNode, selector: string) => [...scope.querySelectorAll(selector)].find(usable) ?? null;
const entry = () => [...document.querySelectorAll(ENTRY)].find(shows) ?? null;

/** 読み上げに出さない飾り（記号と「必須」）を除いた文字 */
function textOf(element: Element | null | undefined): string {
  if (!element) return "";
  const copy = element.cloneNode(true) as Element;
  for (const mark of copy.querySelectorAll("[aria-hidden=true], input, select, textarea")) mark.remove();
  return (copy.textContent ?? "").trim();
}

/** 欄の名前とボタンの文字で探す。同じ名前の欄は、登録の欄にある方を先にする */
function named(name: string): HTMLElement | null {
  const wanted = name.replace(/^「(.+)」(のボタン)?$/, "$1");
  for (const scope of [entry(), document.querySelector("main"), document.body]) {
    if (!scope) continue;
    const label = [...scope.querySelectorAll("label")].find((e) => textOf(e) === wanted && usable(e.control));
    if (label) return label.control;
    const group = [...scope.querySelectorAll("legend")].find((e) => textOf(e) === wanted && shows(e));
    const inGroup = group?.parentElement && firstIn(group.parentElement, FIELDS);
    if (inGroup) return inGroup;
    const press = [...scope.querySelectorAll<HTMLElement>("button, a[href]")].find(
      (e) => textOf(e) === wanted && usable(e),
    );
    if (press) return press;
  }
  return null;
}

function errorOf(field: Element): Element | null {
  const ids = (field.closest("fieldset[aria-describedby]") ?? field).getAttribute("aria-describedby") ?? "";
  const shown = ids.split(/\s+/).map((id) => document.getElementById(id));
  return shown.find((e) => e?.matches("[data-field-error]")) ?? null;
}

function goTo(target: HTMLElement | null | undefined): boolean {
  if (!usable(target)) return false;
  // 欄の下の誤りの文まで見えるように送ってから、欄を選ぶ
  errorOf(target)?.scrollIntoView({ block: "nearest" });
  target.scrollIntoView({ block: "nearest" });
  // 窓のボタンをマウスで押すと、文字の位置が閉じた窓に残り、欄に戻っても打った字が入らない
  getSelection()?.removeAllRanges();
  target.focus({ preventScroll: true });
  return document.activeElement === target;
}

/** 名前の所へ戻る。無いか押せないときは、元の所 → 登録の欄の最初の欄 → 一覧の選んだ行 */
export function returnTo(name: string = ORIGIN): void {
  if (name !== ORIGIN && goTo(named(name))) return;
  if (goTo(last)) return;
  const pane = entry();
  if (pane && goTo(firstIn(pane, FIELDS))) return;
  goTo(document.querySelector<HTMLElement>("main tr[aria-selected=true]"));
}

/** 画面を移った後。名前が無ければ、移った先の最初の欄（欄の無い画面では最初のボタン） */
export function arrive(name: string | null): void {
  const main = document.querySelector("main") ?? document.body;
  if (name !== null && goTo(named(name))) return;
  goTo(firstIn(main, FIELDS) ?? firstIn(main, "button, a[href]"));
}

/** 検索条件の、途中まで入れた日付の欄へ移る。一度離れて、欄の下に誤りを出させる */
export function toHalfDate(): void {
  const field = firstIn(document, "main [role=search] [data-half]");
  if (!goTo(field)) return;
  field?.blur();
  goTo(field);
}

export interface WrongShown {
  name: string;
  text: string;
}

/** 誤りの出ている欄を、画面の並びの順に返す。開いていないタブの中の欄も数える。文は欄の下に出ている物と同じ */
export function wrongFields(): WrongShown[] {
  const scope = entry() ?? document.querySelector("main");
  const seen = new Set<Element>();
  const found: WrongShown[] = [];
  for (const field of scope?.querySelectorAll<HTMLInputElement>("[aria-invalid=true]") ?? []) {
    const group = field.closest("fieldset[aria-describedby]");
    const place = group ?? field;
    if (seen.has(place) || !(shows(field) || field.closest("[role=tabpanel][hidden]"))) continue;
    seen.add(place);
    const name = group
      ? textOf(group.querySelector("legend"))
      : (field.getAttribute("aria-label") ?? textOf(field.labels?.[0]));
    const text = textOf(errorOf(field));
    found.push({ name, text: text.includes(name) ? text : `${name}: ${text}` });
  }
  return found;
}

/** 窓を閉じた Enter を離すまで、押したままの Enter を画面に渡さない（元のボタンをもう一度押さない） */
export function holdEnter(): void {
  const release = () => {
    window.removeEventListener("keydown", stop, true);
    window.removeEventListener("keyup", up, true);
    window.removeEventListener("blur", release);
  };
  const stop = (e: KeyboardEvent) => {
    if (e.key !== "Enter") return;
    if (!e.repeat) return release();
    e.preventDefault();
    e.stopImmediatePropagation();
  };
  const up = (e: KeyboardEvent) => {
    if (e.key === "Enter") release();
  };
  window.addEventListener("keydown", stop, true);
  window.addEventListener("keyup", up, true);
  window.addEventListener("blur", release);
}
