// SC-08 の登録・変更・承認・差し戻しと、操作の帯
import { useState } from "react";
import { message } from "../../../../shared";
import { ApiError } from "../../../../shared/app/api";
import type { ScreenText } from "../../../../shared/app/failure";
import { contractActions } from "./contractActions";
import {
  CONTRACT_FIELDS,
  approveContract,
  contractValid,
  createContract,
  rejectContract,
  updateContract,
  type ContractForm,
  type ContractRow,
} from "./contractData";
import type { useContractPane } from "./useContractPane";

const TEXTS: Readonly<Record<string, ScreenText>> = {
  PRICE_NOT_EDITABLE: { kind: "エラー", text: "承認した契約単価は直せません。新しい適用開始日で登録してください" },
  NOT_PENDING_APPROVAL: { kind: "エラー", text: "この契約単価は承認待ちではありません。最新の内容を読み直してください" },
  DUPLICATE_KEY: {
    kind: "エラー",
    text: "同じ医療機関・商品・適用開始日の契約単価がもうあります。適用開始日を変えるか、もうある契約単価を開いて直してください",
  },
  PRICE_PERIOD_OVERLAP: {
    kind: "エラー",
    text: "同じ期間に始まる単価がもうあります。差し戻して、新しい適用開始日で登録し直すよう伝えてください",
  },
  FORBIDDEN: message("MSG-C05"),
  MASTER_NOT_FOUND: message("MSG-C22", { 対象: "医療機関か商品" }),
};

/** 状態が変わっていた 1 件は、知らせを残して最新の内容にする */
const STALE = ["NOT_PENDING_APPROVAL", "PRICE_NOT_EDITABLE"];

export interface ContractOperationInput {
  pane: ReturnType<typeof useContractPane>;
  canEnter: boolean;
  canApprove: boolean;
  /** 保存できた後（一覧の読み直し） */
  onSaved: () => void;
  onOpenNew: () => void;
  onBack: () => void;
}

export function useContractOperations({ pane, canEnter, canApprove, onSaved, onOpenNew, onBack }: ContractOperationInput) {
  const { record, draft, row, shown, dirty } = pane;
  const { form, saved } = draft;
  const [showErrors, setShowErrors] = useState(false);
  /** 理由が空のまま差し戻そうとした（ふだんは必須の印を付けない） */
  const [rejectTried, setRejectTried] = useState(false);

  const clearChecks = () => {
    setShowErrors(false);
    setRejectTried(false);
  };

  const run = (call: () => Promise<unknown>, done: string, sent: readonly (keyof ContractForm)[], after?: () => void) =>
    record.operate(
      "contract",
      async () => {
        try {
          await call();
        } catch (error) {
          if (error instanceof ApiError && STALE.includes(error.code)) await record.reload();
          throw error;
        }
        return done;
      },
      TEXTS,
      () => {
        clearChecks();
        draft.settle(sent);
        after?.();
        onSaved();
      },
    );

  /** 画面の確認で誤りがあれば送らない */
  const checked = (send: () => void) => {
    if (contractValid(form)) return send();
    setShowErrors(true);
    record.failure.invalid();
  };

  const create = () =>
    checked(() =>
      run(
        () => createContract(form),
        "契約単価を登録しました。営業所長の承認の後に受注に当たります",
        CONTRACT_FIELDS,
        () => pane.openSaved({ institution: form.institution, product: form.product, validFrom: form.validFrom }),
      ),
    );

  const update = (target: ContractRow) =>
    checked(() => run(() => updateContract(target, form), message("MSG-C14", { 対象: "契約単価" }).text, ["price", "validTo"]));

  const approve = (target: ContractRow) => run(() => approveContract(target), "承認しました。適用開始日から受注に当たります", []);

  const reject = (target: ContractRow) => {
    if (form.rejectReason.trim() === "") {
      setRejectTried(true);
      record.failure.invalid();
      return;
    }
    run(() => rejectContract(target, form.rejectReason), "差し戻しました", ["rejectReason"]);
  };

  const actions = contractActions({
    pane: shown ? { row } : null,
    canEnter,
    canApprove,
    dirty,
    unsaved: form.price !== saved.price || form.validTo !== saved.validTo,
    busy: record.busy,
    onOpenNew,
    onCreate: create,
    onUpdate: update,
    onApprove: approve,
    onReject: reject,
    onBack,
  });

  return {
    actions,
    showErrors,
    rejectError: rejectTried && form.rejectReason.trim() === "" ? "差し戻し理由を入れてください。" : undefined,
    clearChecks,
  };
}
