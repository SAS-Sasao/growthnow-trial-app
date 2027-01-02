// SC-08 の操作。役割と選んだ契約単価の状態で出し分ける（営業事務は登録と変更、営業所長は承認と差し戻し。営業は見るだけ）
import type { Action } from "../../../../shared";
import { backAction } from "../../../../shared/app/discard";
import { primaryOf } from "../../../../shared/screen/KeyBar";
import type { ContractRow } from "./contractData";

export interface ContractActionInput {
  /** 選んでいる契約単価。新しく入れているときは null */
  row: ContractRow | null;
  isNew: boolean;
  roles: readonly string[];
  canEnter: boolean;
  canApprove: boolean;
  dirty: boolean;
  /** 金額か期間を直して、まだ保存していない */
  unsaved: boolean;
  busy: boolean;
  target?: string;
  onOpenNew: () => void;
  onCreate: () => void;
  onUpdate: (row: ContractRow) => void;
  onApprove: (row: ContractRow) => void;
  onReject: (row: ContractRow) => void;
  onBack: () => void;
}

export interface ContractActions {
  /** 上下の帯に出す操作 */
  bar: Action[];
  /** 登録の欄の中に出す操作 */
  pane: Action[];
}

export function contractActions(input: ContractActionInput): ContractActions {
  const { row, canEnter, canApprove, busy } = input;
  const primary =
    row || input.isNew
      ? primaryOf({ screen: "SC-08", selected: row?.approval_status ?? null, roles: input.roles })
      : null;
  const bar: Action[] = [];
  const pane: Action[] = [];

  if (primary === "契約単価を登録") {
    bar.push({ id: "create", kind: "primary", label: primary, short: "登録", busy, onClick: input.onCreate });
  }
  if (row && primary === "契約単価を変更") {
    bar.push({
      id: "change",
      kind: "primary",
      label: primary,
      short: "変更",
      busy,
      onClick: () => input.onUpdate(row),
    });
  }
  if (canEnter) {
    bar.push({
      id: "new",
      kind: "normal",
      label: "新しい契約単価を入れる",
      short: "新規",
      fkey: "F2",
      onClick: input.onOpenNew,
    });
  }
  if (row && canApprove && row.approval_status === "入力") {
    pane.push({ id: "reject", kind: "normal", label: "差し戻す", busy, onClick: () => input.onReject(row) });
    // 営業事務を兼ねる人には、キーを当てずに登録の欄の中に出す（押し間違いで承認しない）
    const keyed = primary === "承認して当てる";
    (keyed ? bar : pane).push({
      id: "approve",
      kind: keyed ? "primary" : "normal",
      label: "承認して当てる",
      short: "承認",
      busy,
      disabledReason: input.unsaved ? "変更を保存してから承認してください" : undefined,
      onClick: () => input.onApprove(row),
      confirm: {
        message: "この契約単価を承認します。承認した契約単価は直せません。承認しますか",
        target: input.target,
        confirmLabel: "はい（承認する）",
        cancelLabel: "いいえ（承認しない）",
      },
    });
  }
  bar.push(backAction("一覧へ戻る", input.dirty, input.onBack));
  return { bar, pane };
}
