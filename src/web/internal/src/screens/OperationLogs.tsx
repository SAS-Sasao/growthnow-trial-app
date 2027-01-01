// SC-23 操作記録照会。条件で探し、行を開くと操作内容の全部を出す。条件に合う記録を CSV で出す
import { useState } from "react";
import { useNavigate } from "react-router";
import {
  CodeField,
  DataTable,
  DetailPane,
  ExportButtons,
  FieldList,
  MultiSelectField,
  SearchListPage,
  SearchPanel,
  SelectField,
  OPERATION_RESULTS,
  StatusMark,
  TextField,
  USER_STATUSES,
  USER_TYPES,
  choicesOf,
  dayEndJst,
  dayStartJst,
  formatDate,
  formatDateTime,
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
import { useListSearch } from "../../../shared/app/listSearch";
import { useMe } from "../../../shared/app/session";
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

const PAGE_SIZE = 50;
const TYPES = ["登録", "変更", "取り消し", "出力", "参照", "ログイン", "ログアウト"];
const fiveYearsAgo = () => yearsBefore(todayJst(), 5);
const defaults = (): Conditions => ({
  range: { from: todayJst(), to: todayJst() },
  login: "",
  user: null,
  types: [],
  result: "",
  functionId: "",
  table: "",
  key: "",
  address: "",
});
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
    operated_at_from: dayStartJst(c.range.from),
    operated_at_to: dayEndJst(c.range.to),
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
  if (from > to) return "「まで」は「から」以後の日を入れてください。";
  if (from <= fiveYearsAgo()) return `${formatDate(fiveYearsAgo())} より後の日を入れてください。`;
  return undefined;
}

export function OperationLogsScreen() {
  const navigate = useNavigate();
  const failure = useFailure();
  const me = useMe();
  const [invalid, setInvalid] = useState<string | undefined>(undefined);
  const [opened, setOpened] = useState<OperationLog | null>(null);
  const logs = useListSearch<Conditions, OperationLog>({
    key: "logs",
    defaults,
    fetch: (c, page) =>
      request<Page<OperationLog>>("/api/internal/operation-logs", {
        query: { ...paramsOf(c), page, size: PAGE_SIZE, sort: "-operated_at,-log_no" },
      }),
    onError: (error) => failure.report(error, { load: true }),
    onStart: () => setOpened(null),
  });
  const { cond, setCond, query } = logs;

  const submit = () => {
    if (logs.searching) return;
    const error = rangeError(cond.range);
    setInvalid(error);
    failure.clear();
    if (error) return;
    // 利用者の欄に入れた文字が利用者に結び付かないまま探すと、全員の記録が出てしまう
    if (cond.login && cond.user?.login !== cond.login) {
      failure.show({ kind: "エラー", text: "利用者が決まっていません。候補から選ぶか、欄を空にしてください。" });
      return;
    }
    logs.search(cond);
  };

  const clear = () => {
    logs.clear();
    setInvalid(undefined);
  };

  const exportCsv = async (_format: string, signal: AbortSignal) => {
    const response = await send("/api/internal/operation-logs", { query: { ...paramsOf(query.cond), format: "csv" }, signal });
    const url = URL.createObjectURL(await response.blob());
    const link = document.createElement("a");
    link.href = url;
    link.download = `操作記録_${query.cond.range.from}_${query.cond.range.to}.csv`;
    link.click();
    URL.revokeObjectURL(url);
  };

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  const userOf = (row: OperationLog) => {
    if (!row.user_id) return "";
    // 記録の応答は利用者 ID だけなので、名前は自分と条件で選んだ利用者の分だけ出せる
    if (row.user_id === me.user_id) return `${me.display_name}`;
    const chosen = query.cond.user;
    return chosen?.id === row.user_id ? `${chosen.name}（${chosen.login}）` : row.user_id;
  };
  const functionOf = (id?: string) => (id ? `${FUNCTION_NAMES[id] ?? ""} ${id}`.trim() : "");
  const tableOf = (name?: string) => (name ? (TABLE_NAMES[name] ?? name) : "");

  const columns: (RemoteColumn<OperationLog> & { sortable?: false })[] = [
    { key: "operated_at", header: "操作日時", width: 150, pinned: true, mono: true, render: (r) => formatDateTime(r.operated_at) },
    { key: "user", header: "利用者", width: 200, render: userOf },
    { key: "login_id_input", header: "入力ログイン ID", width: 140, mono: true, render: (r) => (r.user_id ? "" : r.login_id_input) },
    { key: "operation_type", header: "操作種別", width: 90, render: (r) => r.operation_type },
    { key: "result", header: "結果", width: 90, render: (r) => <StatusMark kind="操作結果" status={r.result} /> },
    { key: "function_id", header: "機能 ID", width: 200, render: (r) => functionOf(r.function_id) },
    { key: "target_table", header: "対象データ", width: 130, render: (r) => tableOf(r.target_table) },
    { key: "target_key", header: "対象キー", width: 140, mono: true, render: (r) => r.target_key },
    { key: "operation_detail", header: "操作内容", width: 260, render: (r) => r.operation_detail },
    { key: "client_address", header: "接続元", width: 130, mono: true, render: (r) => r.client_address },
  ];

  return (
    <SearchListPage
      title="操作記録照会"
      alerts={failure.notice(() => void logs.reload())}
      actions={[{ id: "menu", kind: "back", label: "メニューに戻る", onClick: () => navigate("/menu") }]}
      keys={{
        search: submit,
        clear,
        primary: true,
        closeView: opened ? () => setOpened(null) : undefined,
      }}
      tip="Ctrl+Enter でも探す・一覧は矢印で選び Enter で開く"
      tools={
        <ExportButtons
          subject="操作記録"
          doneSubject="操作記録の CSV"
          formats={["csv"]}
          labels={{ csv: "操作記録の CSV を出す" }}
          total={logs.found && !logs.over ? logs.total : undefined}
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
          dateRanges={[{ label: "操作日時", value: cond.range, onChange: (range) => setCond({ ...cond, range }), error: invalid }]}
        >
          <CodeField
            label="利用者"
            subject="利用者"
            hint="氏名かログイン ID"
            value={cond.login}
            onChange={(login) => setCond({ ...cond, login, user: cond.user?.login === login ? cond.user : null })}
            lookup={lookupUser}
            onResolved={(match) => {
              if (!match) return;
              const { code, name, userId } = match as UserMatch;
              setCond({ ...cond, login: code, user: { id: userId, login: code, name } });
            }}
            picker={picker}
          />
          <MultiSelectField
            label="操作種別"
            options={TYPES.map((v) => ({ value: v, label: v }))}
            values={cond.types}
            onChange={(types) => setCond({ ...cond, types })}
          />
          <SelectField
            label="結果"
            placeholder="指定なし"
            options={choicesOf(OPERATION_RESULTS.map((r) => r.value))}
            value={cond.result}
            onChange={(result) => setCond({ ...cond, result })}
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
          <TextField label="対象キー" code maxLength={100} hint="受注番号・医療機関コードなど" value={cond.key} onChange={(key) => setCond({ ...cond, key })} />
          <TextField label="接続元" code maxLength={45} value={cond.address} onChange={(address) => setCond({ ...cond, address })} />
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
          pageSize={PAGE_SIZE}
          onPageChange={logs.goPage}
          loading={logs.loading}
          overLimit={logs.over}
          rowKey={(r) => String(r.log_no)}
          onActivate={setOpened}
        />
      }
      extra={
        opened ? (
          <DetailPane selectedNo={String(opened.log_no)} title="操作記録" onClose={() => setOpened(null)}>
            <FieldList
              items={[
                { label: "操作日時", value: formatDateTime(opened.operated_at), kind: "code" },
                { label: "利用者", value: userOf(opened) },
                { label: "入力ログイン ID", value: opened.user_id ? "" : opened.login_id_input, kind: "code" },
                { label: "操作種別", value: opened.operation_type },
                { label: "結果", value: <StatusMark kind="操作結果" status={opened.result} /> },
                { label: "機能 ID", value: functionOf(opened.function_id) },
                { label: "対象データ", value: tableOf(opened.target_table) },
                { label: "対象キー", value: opened.target_key, kind: "code" },
                { label: "接続元", value: opened.client_address, kind: "code" },
                { label: "操作内容", value: opened.operation_detail },
              ]}
            />
          </DetailPane>
        ) : undefined
      }
    />
  );
}
