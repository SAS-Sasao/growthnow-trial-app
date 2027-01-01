// SC-08 の登録の欄の状態（開いている 1 件と同じ組の履歴・入力の値）。読み込みと入れかけは他の登録の画面と同じ仕組み
import { useState } from "react";
import { contractFormOf, EMPTY_CONTRACT, readPair, rowKeyOf, type ContractKey, type ContractRow } from "./contractData";
import { useDraft } from "./masterDraft";
import { useRecord } from "./useRecord";

/** 開いている区画。"new" は新しい契約単価、null は何も選んでいない */
export type Opened = "new" | ContractKey | null;

interface Pair {
  history: readonly ContractRow[];
  row: ContractRow | undefined;
}

const idOf = (opened: Opened) =>
  opened && opened !== "new" ? `${opened.institution} ${opened.product} ${opened.validFrom}` : "";

async function readContract(key: ContractKey): Promise<Pair> {
  const history = await readPair(key);
  return { history, row: history.find((r) => r.valid_from === key.validFrom) };
}

export function useContractPane(initial: Opened) {
  const [opened, setOpened] = useState<Opened>(initial);
  const key = opened && opened !== "new" ? opened : null;
  const record = useRecord<Pair>(idOf(opened), () => readContract(key!));
  const row = key ? (record.data?.row ?? null) : null;
  const draft = useDraft(row ? contractFormOf(row) : EMPTY_CONTRACT, row?.version, row ? rowKeyOf(row) : "new");
  const isNew = opened === "new";

  return {
    record,
    draft,
    /** 新しい契約単価を入れている */
    isNew,
    /** 開こうとしている 1 件。まだ読めていないか、見つからなければ row が無い */
    key,
    row,
    history: row ? record.data!.history : [],
    dirty: (isNew || row !== null) && draft.dirty,
    /** 区画を替える。入れかけは捨てる。同じ 1 件をもう一度開いたときは読み直す */
    show(next: Opened) {
      if (next !== "new" && next !== null && idOf(next) === idOf(opened)) {
        draft.reset();
        record.reload();
      } else {
        // 登録の後に読み込めなかったときは、登録した値が保存済みとして残っている（DC-254）
        draft.restart();
        setOpened(next);
      }
    },
    /** 登録できた組を開く（入れた値は呼ぶ側が保存済みにしてある） */
    openSaved(next: ContractKey) {
      record.openCreated(idOf(next), () => readContract(next));
      setOpened(next);
    },
  };
}
