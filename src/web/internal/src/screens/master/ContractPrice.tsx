// SC-08 契約単価登録。一覧は「探す」まで出さない（DC-156）。?institution=&product=&from= で開くとその 1 件を下の区画に出す
import { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { ApprovalPage, DetailPane, message, useRetainedState, useSubmitOnce } from "../../../../shared";
import { useDirty } from "../../../../shared/app/dirty";
import { useDiscardConfirm } from "../../../../shared/app/discard";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import { useFailure, type ScreenText } from "../../../../shared/app/failure";
import { useListSearch } from "../../../../shared/app/listSearch";
import { useNotify } from "../../../../shared/app/notify";
import { useMe } from "../../../../shared/app/session";
import { useOffices } from "../institutions";
import { useCodes, userNameOf } from "./masterCodes";
import { contractActions } from "./contractActions";
import {
  DEFAULT_CONDITIONS,
  EMPTY_CONTRACT,
  approveContract,
  contractFormOf,
  contractValid,
  createContract,
  readPair,
  rejectContract,
  rowKeyOf,
  searchContracts,
  updateContract,
  type ContractConditions,
  type ContractForm,
  type ContractKey,
  type ContractRow,
} from "./contractData";
import { ContractPane } from "./ContractPane";
import { ContractList, ContractSearch } from "./ContractSearch";
import { changed, keepEdits } from "./edits";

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

/** 開いている区画。row が null は新しい契約単価 */
type Opened = { row: ContractRow | null; history: readonly ContractRow[]; atOpen?: boolean } | null;

/** 下の区画の状態（開いている 1 件と入力の値） */
function useContractPane(initial: Opened, onError: (error: unknown) => void) {
  const [pane, setPane] = useState<Opened>(initial);
  const [{ form, saved }, setValues] = useState({ form: EMPTY_CONTRACT, saved: EMPTY_CONTRACT });
  /** 区画を替えた回数。遅れて届いた応答で、別の区画を書き換えない */
  const turn = useRef(0);

  const show = (next: Opened) => {
    turn.current += 1;
    const values = next?.row ? contractFormOf(next.row) : EMPTY_CONTRACT;
    setPane(next);
    setValues({ form: values, saved: values });
  };

  const read = async (key: ContractKey) => {
    const history = await readPair(key);
    return { history, row: history.find((r) => r.valid_from === key.validFrom) };
  };

  const open = async (key: ContractKey) => {
    const asked = ++turn.current;
    try {
      const found = await read(key);
      if (asked !== turn.current) return;
      if (found.row) show({ row: found.row, history: found.history });
      else show(null);
    } catch (error) {
      onError(error);
    }
  };

  /** 開いている 1 件を読み直す。sent のほかの入れかけは残す */
  const reload = async (key: ContractKey, sent: readonly (keyof ContractForm)[] = []) => {
    const asked = turn.current;
    try {
      const { history, row } = await read(key);
      if (asked !== turn.current || !row) return;
      const loaded = contractFormOf(row);
      setPane({ row, history });
      setValues((now) => ({ form: keepEdits(now.form, now.saved, loaded, sent), saved: loaded }));
    } catch (error) {
      onError(error);
    }
  };

  return {
    pane,
    form,
    saved,
    dirty: pane !== null && changed(form, saved),
    change: (patch: Partial<ContractForm>) => setValues((now) => ({ ...now, form: { ...now.form, ...patch } })),
    show,
    open,
    reload,
  };
}

const keyOf = (r: ContractRow): ContractKey => ({ institution: r.institution_code, product: r.product_code, validFrom: r.valid_from });

export function ContractPriceScreen() {
  const [params] = useSearchParams();
  const [institution, product, validFrom] = ["institution", "product", "from"].map((name) => params.get(name) ?? "");
  const opened = institution && product && validFrom ? { institution, product, validFrom } : null;
  return <ContractEntry key={params.toString()} opened={opened} />;
}

function ContractEntry({ opened }: { opened: ContractKey | null }) {
  const navigate = useNavigate();
  const notify = useNotify();
  const failure = useFailure();
  const load = (error: unknown) => failure.report(error, { load: true });
  const me = useMe();
  const canEnter = me.roles.includes("SALES_ADMIN");
  const canApprove = me.roles.includes("BRANCH_MANAGER");
  const offices = useOffices() ?? [];
  const staff = useCodes("employees");
  const nameOf = (userId: string | null | undefined) => userNameOf(staff, userId) || "－";

  const [searched, setSearched] = useRetainedState("contract-prices-searched", false);
  const [searchedBefore] = useState(searched);
  const list = useListSearch<ContractConditions, ContractRow>({
    key: "contract-prices",
    defaults: () => DEFAULT_CONDITIONS,
    fetch: searchContracts,
    onError: load,
    enabled: searchedBefore,
  });
  const panel = useContractPane(!opened && canEnter ? { row: null, history: [], atOpen: true } : null, load);
  const { pane, form, saved, dirty } = panel;
  const [showErrors, setShowErrors] = useState(false);
  const act = useSubmitOnce((run: () => Promise<void>) => run());
  const discard = useDiscardConfirm(dirty);
  useDirty(dirty);

  const started = useRef(false);
  useEffect(() => {
    if (!opened || started.current) return;
    started.current = true;
    void panel.open(opened);
    // 画面を開いたときの 1 回だけ
  }, []);

  const search = () => {
    failure.clear();
    setSearched(true);
    list.search(list.cond);
  };

  const openRow = (row: ContractRow) =>
    discard.guard({ confirmLabel: "捨てて開く", cancelLabel: "開かない" }, () => {
      failure.clear();
      setShowErrors(false);
      void panel.open(keyOf(row));
    });

  /** 画面の確認で誤りがあれば送らない。できたら知らせて区画と一覧を読み直す */
  const operate = (valid: boolean, call: () => Promise<unknown>, done: string, key: ContractKey, sent: (keyof ContractForm)[]) => {
    if (!valid) {
      setShowErrors(true);
      failure.invalid();
      return;
    }
    void act.submit(async () => {
      failure.clear();
      try {
        await call();
        setShowErrors(false);
        notify({ kind: "完了", text: done });
        await (pane?.row ? panel.reload(key, sent) : panel.open(key));
        if (searched) await list.reload();
      } catch (error) {
        failure.report(error, { texts: TEXTS });
        const code = (error as { code?: string }).code;
        // 状態が変わっていた 1 件は、知らせを残して最新の内容にする
        if (code === "NOT_PENDING_APPROVAL" || code === "PRICE_NOT_EDITABLE") await panel.reload(key);
      }
    });
  };

  const actions = contractActions({
    pane,
    canEnter,
    canApprove,
    dirty,
    unsaved: form.price !== saved.price || form.validTo !== saved.validTo,
    busy: act.busy,
    onOpenNew: () => panel.show({ row: null, history: [] }),
    onCreate: () =>
      operate(
        contractValid(form),
        () => createContract(form),
        "契約単価を登録しました。営業所長の承認の後に受注に当たります",
        { institution: form.institution, product: form.product, validFrom: form.validFrom },
        [],
      ),
    onUpdate: (row) =>
      operate(contractValid(form), () => updateContract(row, form), message("MSG-C14", { 対象: "契約単価" }).text, keyOf(row), [
        "price",
        "validTo",
      ]),
    onApprove: (row) => operate(true, () => approveContract(row), "承認しました。適用開始日から受注に当たります", keyOf(row), []),
    onReject: (row) =>
      operate(form.rejectReason !== "", () => rejectContract(row, form.rejectReason), "差し戻しました", keyOf(row), ["rejectReason"]),
    onBack: () => navigate("/sc-21"),
    backConfirm: message("MSG-C12").text,
  });

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  const row = pane?.row ?? null;
  return (
    <>
      <ApprovalPage
        title="契約単価登録"
        alerts={failure.notice(() => {
          if (row) void panel.reload(keyOf(row));
        })}
        actions={actions}
        search={
          <ContractSearch
            cond={list.cond}
            onChange={list.setCond}
            onSearch={search}
            onClear={list.clear}
            searching={list.searching}
            offices={offices}
            employees={staff.flatMap((s) => (s.user_id ? [{ value: s.user_id, label: s.name }] : []))}
          />
        }
        list={
          searched ? (
            <ContractList
              rows={list.rows}
              total={list.total}
              page={list.query.page}
              onPageChange={list.goPage}
              loading={list.loading}
              overLimit={list.over}
              selectedKey={row ? rowKeyOf(row) : null}
              onOpen={openRow}
              nameOf={nameOf}
            />
          ) : undefined
        }
        detail={
          pane ? (
            <DetailPane
              selectedNo={row ? row.product_code : "新規"}
              title="契約単価"
              keepFocus={pane.atOpen}
              onClose={() => discard.guard({ confirmLabel: "捨てて閉じる", cancelLabel: "閉じない" }, () => panel.show(null))}
            >
              <ContractPane
                row={row}
                history={pane.history}
                form={form}
                onChange={panel.change}
                editable={canEnter && row?.approval_status !== "承認"}
                rejectable={canApprove && row?.approval_status === "入力"}
                offices={offices}
                nameOf={nameOf}
                showErrors={showErrors}
                errors={failure.fields}
              />
            </DetailPane>
          ) : undefined
        }
      />
      {discard.dialog}
    </>
  );
}
