// SC-22 利用者・権限管理。一覧で探して選び、下の区画で直す。開いた直後の区画は空で、そのまま登録できる
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";
import {
  CodeField,
  DataTable,
  DetailPane,
  SearchDetailPage,
  SearchPanel,
  SelectField,
  StatusMark,
  TextField,
  formatDateTime,
  message,
  useRetainedState,
  useSubmitOnce,
  type Action,
  type DateRange,
  type RemoteColumn,
} from "../../../shared";
import { ApiError, request, type Query } from "../../../shared/app/api";
import { useDirty } from "../../../shared/app/dirty";
import { ErrorGuide } from "../../../shared/app/ErrorGuide";
import { useFailure, type ScreenText } from "../../../shared/app/failure";
import { useNotify } from "../../../shared/app/notify";
import type { CreatedUser, Page, RoleRow, UserDetail, UserRow } from "../../../shared/app/types";
import { institutionCodePicker, lookupInstitution, useOffices } from "./institutions";
import { EMPTY_FORM, changeCautions, createBody, formOf, isDirtyForm, missingFields, updateBody, type UserForm } from "./userForm";
import { UserPane } from "./UserPane";

interface Conditions {
  userType: string;
  keyword: string;
  role: string;
  status: string;
  institution: string;
  office: string;
  login: DateRange;
}

const DEFAULTS: Conditions = {
  userType: "",
  keyword: "",
  role: "",
  status: "利用中",
  institution: "",
  office: "",
  login: { from: "", to: "" },
};

const PAGE_SIZE = 50;
const CHOICES = (values: readonly string[]) => values.map((v) => ({ value: v, label: v }));
const todayJst = () => new Intl.DateTimeFormat("en-CA", { timeZone: "Asia/Tokyo" }).format(new Date());

const NOT_ALLOWED: ScreenText = { kind: "エラー", text: "この利用者には付けられない役割です。利用者区分に合う役割を選び直してください" };
const DUPLICATE = message("MSG-C16", { 対象: "ログイン ID か社員番号" });
const NO_MASTER = message("MSG-C22", { 対象: "所属営業所か医療機関" });
const NO_MAIL_CREATE: ScreenText = {
  kind: "エラー",
  text: "メールアドレスが登録されていないため、利用者を登録できません。メールアドレスを入れてください",
};
const NO_MAIL_ISSUE: ScreenText = {
  kind: "エラー",
  text: "メールアドレスが登録されていないため、発行できません。メールアドレスを入れて利用者を変更してから、もう一度発行してください",
};
const CANNOT_RESUME: ScreenText = {
  kind: "エラー",
  text: "退職か担当外の利用者は再開できません。在籍状態か担当状態を直して利用者を変更してから、もう一度再開してください",
};

type Selected = { isNew: true; atOpen?: boolean } | { isNew: false; detail: UserDetail } | null;

export function UsersScreen() {
  const navigate = useNavigate();
  const notify = useNotify();
  const failure = useFailure();
  const offices = useOffices();
  const [cond, setCond] = useRetainedState<Conditions>("users-conditions", DEFAULTS);
  const [query, setQuery] = useRetainedState("users-query", { cond: DEFAULTS, page: 1 });
  const [list, setList] = useState<{ rows: UserRow[]; total: number; over: boolean } | null>(null);
  const [loading, setLoading] = useState(false);
  const [roles, setRoles] = useState<readonly RoleRow[]>([]);
  const [selected, setSelected] = useState<Selected>({ isNew: true, atOpen: true });
  const [form, setForm] = useState<UserForm>(EMPTY_FORM);
  const [saved, setSaved] = useState<UserForm>(EMPTY_FORM);
  const [showErrors, setShowErrors] = useState(false);
  const [suspendedOn, setSuspendedOn] = useState(todayJst);
  const turn = useRef(0);
  const started = useRef(false);
  const act = useSubmitOnce((run: () => Promise<void>) => run());

  const detail = selected && !selected.isNew ? selected.detail : null;
  const dirty = selected !== null && isDirtyForm(form, saved);
  useDirty(dirty);

  const search = async (next: { cond: Conditions; page: number }) => {
    const current = ++turn.current;
    setQuery(next);
    setLoading(true);
    const c = next.cond;
    const params: Query = {
      user_type: c.userType,
      keyword: c.keyword,
      role_code: c.role,
      user_status: c.status,
      institution_code: c.institution,
      office_code: c.office,
      last_login_at_from: c.login.from && `${c.login.from}T00:00:00+09:00`,
      last_login_at_to: c.login.to && `${c.login.to}T23:59:59+09:00`,
      page: next.page,
      size: PAGE_SIZE,
      sort: "user_type,login_id",
    };
    try {
      const found = await request<Page<UserRow>>("/api/internal/users", { query: params });
      if (current === turn.current) setList({ rows: found.items, total: found.total, over: false });
    } catch (error) {
      if (current !== turn.current) return;
      if (error instanceof ApiError && error.code === "RESULT_LIMIT_OVER") setList({ rows: [], total: 0, over: true });
      else {
        setList(null);
        failure.report(error, { load: true });
      }
    } finally {
      if (current === turn.current) setLoading(false);
    }
  };

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    request<{ items: RoleRow[] }>("/api/internal/roles").then(
      (found) => setRoles(found.items),
      (error: unknown) => failure.report(error, { load: true }),
    );
    void search(query);
    // 画面を開いたときの 1 回だけ
  }, []);

  const show = (next: Selected, values: UserForm) => {
    setSelected(next);
    setForm(values);
    setSaved(values);
    setShowErrors(false);
    setSuspendedOn(todayJst());
  };

  const open = async (userId: string) => {
    failure.clear();
    try {
      const found = await request<UserDetail>(`/api/internal/users/${encodeURIComponent(userId)}`);
      show({ isNew: false, detail: found }, formOf(found));
    } catch (error) {
      failure.report(error, { load: true });
    }
  };

  const openNew = () => {
    failure.clear();
    show({ isNew: true }, EMPTY_FORM);
  };

  /** 操作を 1 回呼び、できたら知らせて、区画と一覧を読み直す */
  const operate = (
    call: () => Promise<string>,
    done: string,
    texts: Readonly<Record<string, ScreenText>> = {},
  ) =>
    void act.submit(async () => {
      failure.clear();
      try {
        const userId = await call();
        notify({ kind: "完了", text: done });
        await open(userId);
        await search(query);
      } catch (error) {
        failure.report(error, { texts });
      }
    });

  const post = async (userId: string, path: string, body: object, method: "POST" | "PUT" = "POST") => {
    await request(`/api/internal/users/${encodeURIComponent(userId)}${path}`, { method, body });
    return userId;
  };

  /** 画面の確認で欠けがあれば送らない */
  const complete = (isNew: boolean) => {
    if (!missingFields(form, isNew)) return true;
    setShowErrors(true);
    failure.invalid();
    return false;
  };

  const create = () => {
    if (!complete(true)) return;
    operate(
      async () => (await request<CreatedUser>("/api/internal/users", { method: "POST", body: createBody(form) })).user_id,
      message("MSG-C13", { 対象: "利用者" }).text,
      { ROLE_NOT_ALLOWED: NOT_ALLOWED, DUPLICATE_KEY: DUPLICATE, MASTER_NOT_FOUND: NO_MASTER, MAIL_NOT_REGISTERED: NO_MAIL_CREATE },
    );
  };

  const change = (user: UserDetail) => {
    if (!complete(false)) return;
    operate(
      () => post(user.user_id, "", updateBody(form, user.version), "PUT"),
      message("MSG-C14", { 対象: "利用者" }).text,
      { DUPLICATE_KEY: DUPLICATE, MASTER_NOT_FOUND: NO_MASTER },
    );
  };

  const cautions = detail ? changeCautions(form, saved) : [];
  const actions: Action[] = [];
  const busy = act.busy;

  if (selected?.isNew) {
    actions.push({ id: "create", kind: "primary", label: "利用者を登録", onClick: create, busy });
  }
  actions.push({ id: "new", kind: "normal", label: "新しい利用者を入れる", onClick: openNew });
  if (detail) {
    const { user_id: id, version } = detail;
    const active = detail.user_status === "利用中";
    actions.push({
      id: "change",
      kind: "normal",
      label: "利用者を変更",
      busy,
      onClick: () => change(detail),
      confirm:
        cautions.length > 0
          ? {
              message: `この利用者を変更します。${cautions.join("")} 変更しますか`,
              confirmLabel: "利用者を変更",
              cancelLabel: "変更しない",
            }
          : undefined,
    });
    actions.push({
      id: "roles",
      kind: "normal",
      label: "役割を割り当てる",
      busy,
      confirm: {
        message: "役割を全部入れ替えます。この人の今のログインはすべて切れます。割り当てますか",
        confirmLabel: "役割を割り当てる",
        cancelLabel: "割り当てない",
      },
      onClick: () =>
        operate(
          () => post(id, "/roles", { version, role_codes: form.roles }, "PUT"),
          "役割を割り当てました。本人がログインし直すと、新しい役割で使えます",
          { ROLE_NOT_ALLOWED: NOT_ALLOWED },
        ),
    });
    if (active && detail.password_managed) {
      actions.push({
        id: "temporary",
        kind: "normal",
        label: "仮のパスワードを発行",
        busy,
        confirm: {
          message: "仮のパスワードを発行して本人へメールで送ります。使えるのは 7 日間です。今のログインは切れます。発行しますか",
          confirmLabel: "仮のパスワードを発行",
          cancelLabel: "発行しない",
        },
        onClick: () =>
          operate(
            () => post(id, "/temporary-password", { version }),
            "仮のパスワードを発行して本人へメールで送りました。本人は次のログインでパスワードを変えます",
            { MAIL_NOT_REGISTERED: NO_MAIL_ISSUE },
          ),
      });
    }
    if (detail.locked) {
      actions.push({
        id: "unlock",
        kind: "normal",
        label: "ロックを解除",
        busy,
        confirm: { message: "この利用者のロックを解除します。解除しますか", confirmLabel: "ロックを解除", cancelLabel: "解除しない" },
        onClick: () => operate(() => post(id, "/unlock", { version }), "ロックを解除しました。すぐにログインできます"),
      });
    }
    if (!active) {
      actions.push({
        id: "resume",
        kind: "normal",
        label: "利用者を再開",
        busy,
        onClick: () =>
          operate(() => post(id, "/resume", { version }), "利用者を再開しました", { VALIDATION_ERROR: CANNOT_RESUME }),
      });
    } else {
      actions.push({
        id: "suspend",
        kind: "danger",
        label: "利用者を止める",
        busy,
        disabledReason: suspendedOn === "" || suspendedOn > todayJst() ? "停止日に今日以前の日を入れてください。" : undefined,
        confirm: {
          message: "この利用者を止めます。今のログインはすべて切れます。止めますか",
          confirmLabel: "利用者を止める",
          cancelLabel: "止めない",
        },
        onClick: () => operate(() => post(id, "/suspend", { version, suspended_on: suspendedOn }), "利用者を止めました"),
      });
    }
  }
  actions.push({
    id: "menu",
    kind: "back",
    label: "メニューに戻る",
    onClick: () => navigate("/menu"),
    confirm: dirty ? { message: message("MSG-C12").text, confirmLabel: "捨てて戻る", cancelLabel: "戻らない" } : undefined,
  });

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  const roleNames = new Map(roles.map((r) => [r.role_code, r.role_name]));
  const columns: (RemoteColumn<UserRow> & { sortable?: false })[] = [
    { key: "user_type", header: "利用者区分", width: 120, render: (r) => r.user_type },
    { key: "display_name", header: "氏名", width: 140, pinned: true, render: (r) => r.display_name },
    { key: "login_id", header: "ログイン ID", width: 180, mono: true, render: (r) => r.login_id },
    { key: "roles", header: "役割", width: 200, render: (r) => r.roles.map((c) => roleNames.get(c) ?? c).join("・") },
    { key: "user_status", header: "利用状態", width: 100, render: (r) => <StatusMark kind="利用状態" status={r.user_status} /> },
    { key: "locked", header: "ロック中", width: 90, render: (r) => (r.locked ? "ロック中" : "") },
    { key: "last_login_at", header: "最終ログイン日時", width: 150, render: (r) => formatDateTime(r.last_login_at) },
  ];

  return (
    <SearchDetailPage
      title="利用者・権限管理"
      alerts={failure.notice(() => {
        if (detail) void open(detail.user_id);
      })}
      actions={actions}
      search={
        <SearchPanel
          searching={loading}
          onSearch={() => {
            failure.clear();
            void search({ cond, page: 1 });
          }}
          onClear={() => setCond(DEFAULTS)}
          dateRanges={[{ label: "最終ログイン日時", value: cond.login, onChange: (login) => setCond({ ...cond, login }) }]}
        >
          <SelectField
            label="利用者区分"
            placeholder="指定なし"
            options={CHOICES(["社員", "医療機関担当者"])}
            value={cond.userType}
            onChange={(userType) => setCond({ ...cond, userType })}
          />
          <TextField label="氏名" hint="氏名かログイン ID の一部" value={cond.keyword} onChange={(keyword) => setCond({ ...cond, keyword })} />
          <SelectField
            label="役割"
            placeholder="指定なし"
            options={roles.map((r) => ({ value: r.role_code, label: r.role_name }))}
            value={cond.role}
            onChange={(role) => setCond({ ...cond, role })}
          />
          <SelectField
            label="利用状態"
            placeholder="指定なし"
            options={CHOICES(["利用中", "停止"])}
            value={cond.status}
            onChange={(status) => setCond({ ...cond, status })}
          />
          <CodeField
            label="所属の医療機関"
            subject="医療機関"
            value={cond.institution}
            onChange={(institution) => setCond({ ...cond, institution })}
            lookup={lookupInstitution}
            picker={institutionCodePicker(offices ?? [])}
          />
          {offices ? (
            <SelectField
              label="所属営業所"
              placeholder="指定なし"
              options={offices}
              value={cond.office}
              onChange={(office) => setCond({ ...cond, office })}
            />
          ) : (
            <TextField label="所属営業所" code hint="営業所コード" maxLength={4} value={cond.office} onChange={(office) => setCond({ ...cond, office })} />
          )}
        </SearchPanel>
      }
      list={
        <DataTable
          caption="利用者の一覧"
          subject="利用者"
          columns={columns}
          rows={list?.rows ?? []}
          total={list?.total ?? 0}
          page={query.page}
          pageSize={PAGE_SIZE}
          onPageChange={(page) => void search({ cond: query.cond, page })}
          loading={loading || list === null}
          overLimit={list?.over}
          rowKey={(r) => r.user_id}
          selection="single"
          selectedKeys={detail ? [detail.user_id] : []}
          onSelectionChange={() => {}}
          onActivate={(r) => void open(r.user_id)}
        />
      }
      detail={
        selected ? (
          <DetailPane
            selectedNo={selected.isNew ? "新規" : selected.detail.login_id}
            title="利用者"
            keepFocus={selected.isNew && selected.atOpen}
            onClose={() => setSelected(null)}
          >
            <UserPane
              detail={detail}
              form={form}
              onChange={(patch) => setForm((f) => ({ ...f, ...patch }))}
              roles={roles}
              offices={offices}
              showErrors={showErrors}
              errors={failure.fields}
              suspendedOn={suspendedOn}
              onSuspendedOn={setSuspendedOn}
              today={todayJst()}
            />
          </DetailPane>
        ) : undefined
      }
    />
  );
}
