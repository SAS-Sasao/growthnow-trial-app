// SC-08 契約単価登録。?institution=&product=&from= で開くと、その 1 件を右の登録の欄に、はじめの条件で探した一覧を左に出す。
// 新しく入れるために開いたときは、一覧を「探す」まで出さない（DC-156）
import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { ApprovalPage, DetailPane, FieldRound, message, useRetainedState } from "../../../../shared";
import { useDirty } from "../../../../shared/app/dirty";
import { useDiscardConfirm } from "../../../../shared/app/discard";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import { stopAtHalfDate, useListSearch } from "../../../../shared/app/listSearch";
import { useUnchanged } from "../../../../shared/app/unchanged";
import { screenPath } from "../../../../shared/app/paths";
import { useMe } from "../../../../shared/app/session";
import { useOffices } from "../institutions";
import {
  DEFAULT_CONDITIONS,
  keyOf,
  rowKeyOf,
  searchContracts,
  type ContractConditions,
  type ContractKey,
  type ContractRow,
} from "./contractData";
import { ContractPane } from "./ContractPane";
import { ContractList, ContractSearch } from "./ContractSearch";
import { useCodes, userNameOf } from "./masterCodes";
import { BRANCH_MANAGER, SALES_ADMIN, hasRole } from "./masterRoles";
import { useContractOperations } from "./useContractOperations";
import { useContractPane } from "./useContractPane";

const SORT = "valid_from,institution_code,product_code";
const fetchSorted = (cond: ContractConditions, page: number, size: number) => searchContracts(cond, page, size, SORT);

export function ContractPriceScreen() {
  const [params] = useSearchParams();
  const [institution, product, validFrom] = ["institution", "product", "from"].map((name) => params.get(name) ?? "");
  const opened = institution && product && validFrom ? { institution, product, validFrom } : null;
  return <ContractEntry key={params.toString()} opened={opened} />;
}

function ContractEntry({ opened }: { opened: ContractKey | null }) {
  const navigate = useNavigate();
  const me = useMe();
  const canEnter = hasRole(me.roles, SALES_ADMIN);
  const canApprove = hasRole(me.roles, BRANCH_MANAGER);
  const offices = useOffices() ?? [];
  const staff = useCodes("employees");
  const nameOf = (userId: string | null | undefined) => (userId ? userNameOf(staff, userId) : "－");

  const pane = useContractPane(opened ?? (canEnter ? "new" : null));
  const { record, draft, row, dirty, isNew } = pane;
  const { failure } = record;
  /** 欄の中身を替えても焦点を移さない（画面を開いたとき・登録した後） */
  const [still, setStill] = useState(true);
  /** 新しく入れる操作をした回数。登録の欄の最初の欄へ移る合図 */
  const [newCount, setNewCount] = useState(0);

  const [searched, setSearched] = useRetainedState("contract-prices-searched", false);
  const listed = searched || opened !== null;
  const list = useListSearch<ContractConditions, ContractRow>({
    key: "contract-prices",
    defaults: () => DEFAULT_CONDITIONS,
    fetch: fetchSorted,
    onError: (error, on) => failure.report(error, { on }),
    fitted: true,
  });
  const discard = useDiscardConfirm(dirty);
  useDirty(dirty);
  const unchanged = useUnchanged(dirty, draft.round, record.busy);

  /** 登録の欄を、選んだ 1 件か新しい契約単価に替える */
  const show = (next: "new" | ContractKey) =>
    discard.guard(() => {
      failure.clear();
      operations.clearChecks();
      setStill(false);
      pane.show(next);
      if (next === "new") setNewCount((count) => count + 1);
    });

  const operations = useContractOperations({
    pane,
    roles: me.roles,
    canEnter,
    canApprove,
    onSaved: () => {
      setStill(true);
      return listed ? list.reload() : undefined;
    },
    onOpenNew: () => show("new"),
    onBack: () => navigate(screenPath("SC-21")),
    onUnchanged: unchanged.tell,
  });

  const search = () => {
    if (list.searching || stopAtHalfDate(list.cond)) return;
    failure.clear();
    setSearched(true);
    list.search(list.cond);
  };

  const reload = () => {
    record.reload(
      () => {
        operations.clearChecks();
        draft.reset();
      },
      () => (listed ? list.reload() : undefined),
    );
  };

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  const main = operations.actions.bar.find((a) => a.kind === "primary");
  const unread = pane.key
    ? !record.loading && message("MSG-C10", { 対象: "契約単価" }).text
    : "一覧の行を選ぶと、ここに中身を出します";

  return (
    <>
      <ApprovalPage
        title="契約単価登録"
        actions={operations.actions.bar}
        reading={record.reading}
        notice={unchanged.notice}
        keys={{ search, clear: list.clear }}
        tip={`${main ? `Ctrl+Enter でも${main.short}・` : ""}一覧は矢印で選び Enter で開く`}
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
          listed ? (
            <ContractList
              rows={list.rows}
              total={list.total}
              page={list.query.page}
              pageSize={list.query.size}
              onSizeChange={list.fit}
              onPageChange={list.goPage}
              loading={list.loading}
              overLimit={list.over}
              unread={list.unread}
              selectedKey={row ? rowKeyOf(row) : null}
              onOpen={(target) => show(keyOf(target))}
              nameOf={nameOf}
            />
          ) : undefined
        }
        detail={
          <DetailPane
            // 見出しの番号は医療機関なので、同じ医療機関の別の行でも見出しへ移るように、1 件ごとに作り直す
            key={pane.key ? Object.values(pane.key).join(" ") : "new"}
            selectedNo={isNew ? "新規" : (pane.key?.institution ?? "－")}
            title="契約単価"
            keepFocus={still}
            newCount={isNew ? newCount : 0}
            onReload={failure.stale ? reload : undefined}
          >
            {row || isNew ? (
              <FieldRound value={draft.round}>
                <ContractPane
                  row={row}
                  history={pane.history}
                  form={draft.form}
                  onChange={operations.change}
                  editable={canEnter && row?.approval_status !== "承認"}
                  rejectable={canApprove && row?.approval_status === "入力"}
                  actions={operations.actions.pane}
                  offices={offices}
                  nameOf={nameOf}
                  showErrors={operations.showErrors}
                  rejectError={operations.rejectError}
                  errors={record.errorsOf("contract")}
                />
              </FieldRound>
            ) : (
              unread && <p>{unread}</p>
            )}
          </DetailPane>
        }
      />
      {discard.dialog}
    </>
  );
}
