// SC-23 操作記録照会。条件で探し、行を開くと操作内容の全部を出す。条件に合う記録を CSV で出す
import { useState } from "react";
import { useNavigate } from "react-router";
import {
  CodeField,
  DataTable,
  ExportButtons,
  MultiSelectField,
  SearchListPage,
  SearchPanel,
  SelectField,
  OPERATION_RESULTS,
  StatusMark,
  TextField,
  ViewFacts,
  ViewPane,
  ViewText,
  USER_STATUSES,
  USER_TYPES,
  choicesOf,
  formatDate,
  formatDateTime,
  minuteEndJst,
  minuteStartJst,
  nowJst,
  todayJst,
  userPicker,
  yearsBefore,
  type CodeMatch,
  type CodePicker,
  type DateRange,
  type RemoteColumn,
} from "../../../shared";
import { request, send, type Query } from "../../../shared/app/api";
import { ErrorGuide } from "../../../shared/app/ErrorGuide";
import { useFailure } from "../../../shared/app/failure";
import { stopAtHalfDate, useListSearch } from "../../../shared/app/listSearch";
import { useNotify } from "../../../shared/app/notify";
import type { OperationLog, Page, UserRow } from "../../../shared/app/types";
import { FUNCTION_NAMES, TABLE_NAMES } from "./logNames";

interface Conditions {
  range: DateRange;
  /** 利用者を探す欄に入れたログイン ID と、引けた利用者 */
  login: string;
  user: { id: string; login: string; name: string } | null;
  types: string[];
  result: string;
  functionId: string;
  table: string;
  key: string;
  address: string;
}

const TYPES = ["登録", "変更", "取り消し", "出力", "参照", "ログイン", "ログアウト"];
const fiveYearsAgo = () => yearsBefore(todayJst(), 5);
const defaults = (): Conditions => ({
  range: { from: `${todayJst()}T00:00`, to: nowJst() },
  login: "",
  user: null,
  types: [],
  result: "",
  functionId: "",
  table: "",
  key: "",
  address: "",
});
/** 「ほかの条件」に入れる条件 */
const moreOf = ({ types, functionId, table, key, address }: Conditions) => ({ types, functionId, table, key, address });
const options = (names: Readonly<Record<string, string>>, withCode: boolean) =>
  Object.entries(names).map(([value, label]) => ({ value, label: withCode ? `${label}（${value}）` : label }));

interface UserMatch extends CodeMatch {
  userId: string;
}

const toMatch = (row: UserRow): UserMatch => ({ code: row.login_id, name: row.display_name, userId: row.user_id });

async function lookupUser(input: string): Promise<CodeMatch | readonly CodeMatch[] | null> {
  const found = await request<Page<UserRow>>("/api/internal/users", { query: { keyword: input, size: 20 } });
  const exact = found.items.find((row) => row.login_id === input);
  if (exact) return toMatch(exact);
  return found.items.length > 0 ? found.items.map(toMatch) : null;
}

type Picker = typeof userPicker;

const picker: CodePicker<Picker["conditions"][number]["key"], Picker["columns"][number]["key"]> = {
  definition: userPicker,
  codeOf: (row) => String(row.login_id),
  options: {
    user_type: choicesOf(USER_TYPES),
    user_status: choicesOf(USER_STATUSES.map((s) => s.value)),
  },
  search: async (conditions, page) => {
    const found = await request<Page<UserRow>>("/api/internal/users", { query: { ...conditions, page, size: 50 } });
    return {
      total: found.total,
      rows: found.items.map((row) => ({
        id: row.user_id,
        display_name: row.display_name,
        login_id: row.login_id,
        user_type: row.user_type,
        user_status: row.user_status,
      })),
    };
  },
};

function paramsOf(c: Conditions): Query {
  return {
    operated_at_from: minuteStartJst(c.range.from),
    operated_at_to: minuteEndJst(c.range.to),
    user_id: c.user?.id,
    operation_type: c.types,
    result: c.result,
    function_id: c.functionId,
    target_table: c.table,
    target_key: c.key,
    client_address: c.address,
  };
}

function rangeError({ from, to }: DateRange): string | undefined {
  if (!from || !to) return "操作日時の「から」と「まで」を入れてください。";
  if (from > to) return "「まで」は「から」以後の日時を入れてください。";
  if (from.slice(0, 10) <= fiveYearsAgo()) return `${formatDate(fiveYearsAgo())} より後の日を入れてください。`;
  return undefined;
}

export function OperationLogsScreen() {
  const navigate = useNavigate();
  const failure = useFailure();
  const notify = useNotify();
  const [invalid, setInvalid] = useState<string | undefined>(undefined);
  // 選んだ行は、見るだけの欄を閉じた後も選んだままにする
  const [chosen, setChosen] = useState<OperationLog | null>(null);
  const [viewing, setViewing] = useState(false);
  const close = () => setViewing(false);
  const logs = useListSearch<Conditions, OperationLog>({
    key: "logs",
    defaults,
    fetch: (c, page, size) =>
      request<Page<OperationLog>>("/api/internal/operation-logs", {
        query: { ...paramsOf(c), page, size, sort: "-operated_at,-log_no" },
      }),
    fitted: true,
    onError: (error, on) => failure.report(error, { on }),
    onStart: () => {
      setChosen(null);
      close();
    },
  });
  const { cond, setCond, query } = logs;

  const submit = () => {
    if (logs.searching || stopAtHalfDate(cond)) return;
    const error = rangeError(cond.range);
    setInvalid(error);
    failure.clear();
    if (error) return;
    // 利用者の欄に入れた文字が利用者に結び付かないまま探すと、全員の記録が出てしまう
    if (cond.login && cond.user?.login !== cond.login) {
      notify({
        kind: "エラー",
        text: "利用者が決まっていません。候補から選ぶか、欄を空にしてください",
        returnTo: "利用者",
      });
      return;
    }
    logs.search(cond);
  };

  const clear = () => {
    logs.clear();
    setInvalid(undefined);
  };

  const exportCsv = async (_format: string, signal: AbortSignal) => {
    const response = await send("/api/internal/operation-logs", {
      query: { ...paramsOf(query.cond), format: "csv" },
      signal,
    });
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = url;
    // ファイルの名前に使えない「:」を除く
    const { from, to } = query.cond.range;
    link.download = `操作記録_${from}_${to}.csv`.replaceAll(":", "");
    link.click();
    URL.revokeObjectURL(url);
  };

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  const userOf = (row: OperationLog) => {
    if (!row.user_id) return "";
    return row.display_name ? `${row.display_name}（${row.login_id ?? ""}）` : (row.login_id ?? row.user_id);
  };
  const functionOf = (id?: string) => (id ? `${FUNCTION_NAMES[id] ?? ""} ${id}`.trim() : "");
  const tableOf = (name?: string) => (name ? (TABLE_NAMES[name] ?? name) : "");

  const columns: (RemoteColumn<OperationLog> & { sortable?: false })[] = [
    {
      key: "operated_at",
      header: "操作日時",
      width: 150,
      pinned: true,
      mono: true,
      render: (r) => formatDateTime(r.operated_at),
    },
    { key: "user", header: "利用者", width: 190, render: userOf },
    { key: "operation_type", header: "操作種別", width: 80, render: (r) => r.operation_type },
    { key: "result", header: "結果", width: 92, render: (r) => <StatusMark kind="操作結果" status={r.result} /> },
    { key: "function_id", header: "機能 ID", width: 196, render: (r) => functionOf(r.function_id) },
    { key: "target_table", header: "対象データ", width: 112, render: (r) => tableOf(r.target_table) },
    { key: "target_key", header: "対象キー", width: 132, mono: true, render: (r) => r.target_key },
    { key: "operation_detail", header: "操作内容", width: 200, stretch: true, render: (r) => r.operation_detail },
  ];

  return (
    <SearchListPage
      title="操作記録照会"
      actions={[{ id: "menu", kind: "back", label: "メニューに戻る", onClick: () => navigate("/menu") }]}
      keys={{
        search: submit,
        clear,
        primary: true,
        closeView: viewing ? close : undefined,
      }}
      tools={
        <ExportButtons
          subject="操作記録"
          doneSubject="操作記録の CSV"
          formats={["csv"]}
          labels={{ csv: "操作記録の CSV を出す" }}
          total={logs.found && !logs.over && !logs.unread ? logs.total : undefined}
          csvMax={100000}
          limitText="操作記録の CSV は 100,000 行までです。条件を絞ってください"
          onExport={exportCsv}
        />
      }
      search={
        <SearchPanel
          primary
          searching={logs.searching}
          onSearch={submit}
          onClear={clear}
          dateRanges={[
            {
              label: "操作日時",
              time: true,
              value: cond.range,
              onChange: (range) => setCond({ ...cond, range }),
              error: invalid,
            },
          ]}
          more={{
            values: moreOf(cond),
            defaults: moreOf(defaults()),
            children: (
              <>
                <MultiSelectField
                  label="操作種別"
                  options={TYPES.map((v) => ({ value: v, label: v }))}
                  values={cond.types}
                  onChange={(types) => setCond({ ...cond, types })}
                />
                <SelectField
                  label="機能"
                  placeholder="指定なし"
                  options={options(FUNCTION_NAMES, true)}
                  value={cond.functionId}
                  onChange={(functionId) => setCond({ ...cond, functionId })}
                />
                <SelectField
                  label="対象データ"
                  placeholder="指定なし"
                  options={options(TABLE_NAMES, false)}
                  value={cond.table}
                  onChange={(table) => setCond({ ...cond, table })}
                />
                <TextField
                  label="対象キー"
                  code
                  maxLength={100}
                  hint="受注番号・医療機関コードなど"
                  value={cond.key}
                  onChange={(key) => setCond({ ...cond, key })}
                />
                <TextField
                  label="接続元"
                  code
                  maxLength={45}
                  value={cond.address}
                  onChange={(address) => setCond({ ...cond, address })}
                />
              </>
            ),
          }}
        >
          <CodeField
            label="利用者"
            subject="利用者"
            value={cond.login}
            onChange={(login) => setCond({ ...cond, login, user: cond.user?.login === login ? cond.user : null })}
            lookup={lookupUser}
            onResolved={(match) => {
              if (!match) return;
              const { code, name, userId } = match as UserMatch;
              setCond({ ...cond, login: code, user: { id: userId, login: code, name } });
            }}
            picker={picker}
            shortPicker
          />
          <SelectField
            label="結果"
            placeholder="指定なし"
            options={choicesOf(OPERATION_RESULTS.map((r) => r.value))}
            value={cond.result}
            onChange={(result) => setCond({ ...cond, result })}
          />
        </SearchPanel>
      }
      list={
        <DataTable
          caption="操作記録の一覧"
          subject="操作記録"
          columns={columns}
          rows={logs.rows}
          total={logs.total}
          page={query.page}
          pageSize={query.size}
          fit
          onSizeChange={logs.fit}
          onPageChange={logs.goPage}
          loading={logs.loading}
          overLimit={logs.over}
          unread={logs.unread}
          rowKey={(r) => String(r.log_no)}
          selection="single"
          selectedKeys={chosen ? [String(chosen.log_no)] : []}
          onSelectionChange={() => {}}
          onActivate={(row) => {
            setChosen(row);
            setViewing(true);
          }}
        />
      }
      view={
        viewing && chosen ? (
          <ViewPane rowKey={String(chosen.log_no)} title="操作記録" wide onClose={close}>
            <ViewFacts
              items={[
                { label: "操作日時", value: formatDateTime(chosen.operated_at), code: true },
                { label: "利用者", value: userOf(chosen) },
                { label: "入力ログイン ID", value: chosen.user_id ? "" : chosen.login_id_input, code: true },
                { label: "操作種別", value: chosen.operation_type },
                { label: "結果", value: <StatusMark kind="操作結果" status={chosen.result} /> },
                { label: "機能 ID", value: functionOf(chosen.function_id) },
                { label: "対象データ", value: tableOf(chosen.target_table) },
                { label: "対象キー", value: chosen.target_key, code: true },
                { label: "接続元", value: chosen.client_address, code: true },
              ]}
            />
            <ViewText label="操作内容" text={chosen.operation_detail} />
          </ViewPane>
        ) : undefined
      }
    />
  );
}
