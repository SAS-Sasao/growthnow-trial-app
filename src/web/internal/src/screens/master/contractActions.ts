// SC-08 の操作の帯。役割と選んだ契約単価の状態で出し分ける（営業事務は登録と変更、営業所長は承認と差し戻し。営業は見るだけ）
import type { Action } from "../../../../shared";
import type { ContractRow } from "./contractData";

export interface ContractActionInput {
  /** 開いている区画。null は閉じている */
  pane: { row: ContractRow | null } | null;
  canEnter: boolean;
  canApprove: boolean;
  dirty: boolean;
  /** 金額か期間を直して、まだ保存していない */
  unsaved: boolean;
  busy: boolean;
  onOpenNew: () => void;
  onCreate: () => void;
  onUpdate: (row: ContractRow) => void;
  onApprove: (row: ContractRow) => void;
  onReject: (row: ContractRow) => void;
  onBack: () => void;
  backConfirm: string;
}

export function contractActions(input: ContractActionInput): Action[] {
  const { pane, canEnter, canApprove, busy } = input;
  const row = pane?.row ?? null;
  const editable = canEnter && row !== null && row.approval_status !== "承認";
  const pending = canApprove && row !== null && row.approval_status === "入力";
  const actions: Action[] = [];

  if (canEnter && row === null) {
    actions.push({ id: "create", kind: "primary", label: "契約単価を登録", busy, onClick: pane ? input.onCreate : input.onOpenNew });
  }
  if (row && editable) {
    actions.push({ id: "change", kind: "primary", label: "契約単価を変更", busy, onClick: () => input.onUpdate(row) });
  }
  if (row && pending) {
    actions.push(
      {
        id: "approve",
        kind: editable ? "normal" : "primary",
        label: "承認して当てる",
        busy,
        disabledReason: input.unsaved ? "直した内容を保存してから承認してください。" : undefined,
        onClick: () => input.onApprove(row),
        confirm: {
          message: "この契約単価を承認します。承認した契約単価は直せません。承認しますか",
          confirmLabel: "承認して当てる",
          cancelLabel: "承認しない",
        },
      },
      { id: "reject", kind: "normal", label: "差し戻す", busy, onClick: () => input.onReject(row) },
    );
  }
  actions.push({
    id: "list",
    kind: "back",
    label: "一覧へ戻る",
    onClick: input.onBack,
    confirm: input.dirty ? { message: input.backConfirm, confirmLabel: "捨てて戻る", cancelLabel: "戻らない" } : undefined,
  });
  return actions;
}
