// SC-08 の登録・変更・承認・差し戻し
import { useState } from "react";
import { formatDate, message } from "../../../../shared";
import type { ScreenText } from "../../../../shared/app/failure";
import { RETURN_KEYS, useReturnRow } from "../../../../shared/parts/returnRow";
import { contractActions } from "./contractActions";
import {
  CONTRACT_FIELDS,
  approveContract,
  contractValid,
  createContract,
  rejectContract,
  rowKeyOf,
  updateContract,
  type ContractForm,
  type ContractRow,
} from "./contractData";
import type { useContractPane } from "./useContractPane";

const TEXTS: Readonly<Record<string, ScreenText>> = {
  PRICE_NOT_EDITABLE: { kind: "エラー", text: "承認した契約単価は直せません。新しい適用開始日で登録してください" },
  NOT_PENDING_APPROVAL: {
    kind: "エラー",
    text: "この契約単価は承認待ちではありません。最新の内容を読み直してください",
  },
  DUPLICATE_KEY: {
    kind: "エラー",
    text: "同じ医療機関・商品・適用開始日の契約単価がもうあります。適用開始日を変えるか、もうある契約単価を開いて直してください",
    field: "valid_from",
  },
  PRICE_PERIOD_OVERLAP: {
    kind: "エラー",
    text: "同じ期間に始まる単価がもうあります。差し戻して、新しい適用開始日で登録し直すよう伝えてください",
    field: "reject_reason",
  },
  FORBIDDEN: message("MSG-C05"),
  MASTER_NOT_FOUND: message("MSG-C22", { 対象: "医療機関か商品" }),
};

/** 契約単価を変更のときに送る項目 */
const CHANGE_FIELDS = ["price", "validTo"] as const;

/** 入力の値と、API での欄の名前 */
const API_NAMES: Readonly<Record<keyof ContractForm, string>> = {
  institution: "institution_code",
  product: "product_code",
  validFrom: "valid_from",
  validTo: "valid_to",
  price: "contract_price",
  rejectReason: "reject_reason",
};

/** 確認と完了の窓に出す、何についてかの行 */
const targetOf = (row: ContractRow) =>
  `${row.institution_name ?? row.institution_code}・${row.product_name ?? row.product_code}・${formatDate(row.valid_from)} から`;

export interface ContractOperationInput {
  pane: ReturnType<typeof useContractPane>;
  roles: readonly string[];
  canEnter: boolean;
  canApprove: boolean;
  /** 保存できた後（一覧の読み直し）。読めなければ失敗を返す */
  onSaved: () => Promise<unknown> | void;
  onOpenNew: () => void;
  onBack: () => void;
  /** 変わった所が無いので送らなかったとき */
  onUnchanged: () => void;
}

export function useContractOperations({
  pane,
  roles,
  canEnter,
  canApprove,
  onSaved,
  onOpenNew,
  onBack,
  onUnchanged,
}: ContractOperationInput) {
  const { record, draft, row, isNew, dirty } = pane;
  const { form, saved } = draft;
  const [showErrors, setShowErrors] = useState(false);
  const [, setReturnRow] = useReturnRow(RETURN_KEYS.contracts);
  /** 理由が空のまま差し戻そうとした（ふだんは必須の印を付けない） */
  const [rejectTried, setRejectTried] = useState(false);

  const clearChecks = () => {
    setShowErrors(false);
    setRejectTried(false);
  };

  const run = (
    call: () => Promise<unknown>,
    done: string,
    sent: readonly (keyof ContractForm)[],
    target: string,
    after?: () => void,
  ) =>
    record.operate(
      "contract",
      async () => {
        await call();
        return { text: done, target };
      },
      TEXTS,
      () => {
        clearChecks();
        draft.settle(sent);
        after?.();
        return onSaved();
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
        `${form.institution}・${form.product}・${formatDate(form.validFrom)} から`,
        () => {
          pane.openSaved({ institution: form.institution, product: form.product, validFrom: form.validFrom });
          // マスタ一覧へ戻ったときに、登録した行を選ぶ（DC-258）
          setReturnRow(
            rowKeyOf({ institution_code: form.institution, product_code: form.product, valid_from: form.validFrom }),
          );
        },
      ),
    );

  const update = (target: ContractRow) =>
    checked(() => {
      // 差し戻された行は、値が同じでも送る。サーバーが承認状態を「入力」に戻し、もう一度承認を受けられる
      const same = form.validTo === saved.validTo && Number(form.price) === Number(saved.price);
      if (same && target.approval_status !== "差し戻し") return onUnchanged();
      run(
        () => updateContract(target, form, draft.versionOf(CHANGE_FIELDS)),
        message("MSG-C14", { 対象: "契約単価" }).text,
        CHANGE_FIELDS,
        targetOf(target),
      );
    });

  const approve = (target: ContractRow) =>
    run(
      () => approveContract(target),
      "承認しました。適用開始日から受注に当たります",
      [],
      targetOf(target),
      () =>
        // 承認した契約単価は差し戻せないので、途中まで入れた理由は捨てる
        draft.reset(["rejectReason"]),
    );

  const reject = (target: ContractRow) => {
    if (form.rejectReason.trim() === "") {
      setRejectTried(true);
      record.failure.invalid();
      return;
    }
    run(() => rejectContract(target, form.rejectReason), "差し戻しました", ["rejectReason"], targetOf(target));
  };

  const actions = contractActions({
    row,
    isNew,
    roles,
    canEnter,
    canApprove,
    dirty,
    unsaved: form.price !== saved.price || form.validTo !== saved.validTo,
    busy: record.busy,
    target: row ? targetOf(row) : undefined,
    onOpenNew,
    onCreate: create,
    onUpdate: update,
    onApprove: approve,
    onReject: reject,
    onBack,
  });

  /** 直した欄の、サーバーが返した誤りを消す */
  const change = (patch: Partial<ContractForm>) => {
    record.failure.fix((Object.keys(patch) as (keyof ContractForm)[]).map((name) => API_NAMES[name]));
    draft.set(patch);
  };

  return {
    actions,
    change,
    showErrors,
    rejectError: rejectTried && form.rejectReason.trim() === "" ? "差し戻し理由を入れてください。" : undefined,
    clearChecks,
  };
}
