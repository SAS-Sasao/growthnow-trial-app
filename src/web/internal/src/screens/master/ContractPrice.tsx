// SC-08 契約単価登録。一覧は「探す」まで出さない（DC-156）。?institution=&product=&from= で開くとその 1 件を下の区画に出す
import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { ApprovalPage, DetailPane, useRetainedState } from "../../../../shared";
import { useDirty } from "../../../../shared/app/dirty";
import { useDiscardConfirm } from "../../../../shared/app/discard";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import { useListSearch } from "../../../../shared/app/listSearch";
import { screenPath } from "../../../../shared/app/paths";
import { useMe } from "../../../../shared/app/session";
import { useOffices } from "../institutions";
import { DEFAULT_CONDITIONS, keyOf, rowKeyOf, searchContracts, type ContractConditions, type ContractKey, type ContractRow } from "./contractData";
import { ContractPane } from "./ContractPane";
import { ContractList, ContractSearch } from "./ContractSearch";
import { useCodes, userNameOf } from "./masterCodes";
import { BRANCH_MANAGER, SALES_ADMIN, hasRole } from "./masterRoles";
import { useContractOperations } from "./useContractOperations";
import { useContractPane } from "./useContractPane";

const SORT = "valid_from,institution_code,product_code";
const fetchSorted = (cond: ContractConditions, page: number) => searchContracts(cond, page, SORT);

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
  const nameOf = (userId: string | null | undefined) => userNameOf(staff, userId) || "－";

  const pane = useContractPane(opened ?? (canEnter ? "new" : null));
  /** 画面を開いたときに空で出した区画には、焦点を移さない */
  const [atOpen, setAtOpen] = useState(!opened);
  const { record, draft, row, dirty } = pane;

  const [searched, setSearched] = useRetainedState("contract-prices-searched", false);
  const [searchedBefore] = useState(searched);
  const list = useListSearch<ContractConditions, ContractRow>({
    key: "contract-prices",
    defaults: () => DEFAULT_CONDITIONS,
    fetch: fetchSorted,
    onError: (error) => record.failure.report(error, { load: true }),
    enabled: searchedBefore,
  });
  const discard = useDiscardConfirm(dirty);
  useDirty(dirty);

  const operations = useContractOperations({
    pane,
    canEnter,
    canApprove,
    onSaved: () => {
      if (searched) void list.reload();
    },
    onOpenNew: () => {
      setAtOpen(false);
      pane.show("new");
    },
    onBack: () => navigate(screenPath("SC-21")),
  });

  const search = () => {
    record.failure.clear();
    setSearched(true);
    list.search(list.cond);
  };

  const openRow = (target: ContractRow) =>
    discard.guard({ confirmLabel: "捨てて開く", cancelLabel: "開かない" }, () => {
      record.failure.clear();
      operations.clearChecks();
      setAtOpen(false);
      pane.show(keyOf(target));
    });

  const close = () => discard.guard({ confirmLabel: "捨てて閉じる", cancelLabel: "閉じない" }, () => pane.show(null));

  if (record.failure.guide) return <ErrorGuide kind={record.failure.guide} />;

  return (
    <>
      <ApprovalPage
        title="契約単価登録"
        alerts={record.failure.notice(() => void record.reload())}
        actions={operations.actions}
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
          pane.shown ? (
            <DetailPane selectedNo={row ? row.product_code : "新規"} title="契約単価" keepFocus={atOpen} onClose={close}>
              <ContractPane
                row={row}
                history={pane.history}
                form={draft.form}
                onChange={draft.set}
                editable={canEnter && row?.approval_status !== "承認"}
                rejectable={canApprove && row?.approval_status === "入力"}
                offices={offices}
                nameOf={nameOf}
                showErrors={operations.showErrors}
                rejectError={operations.rejectError}
                errors={record.errorsOf("contract")}
              />
            </DetailPane>
          ) : undefined
        }
      />
      {discard.dialog}
    </>
  );
}
