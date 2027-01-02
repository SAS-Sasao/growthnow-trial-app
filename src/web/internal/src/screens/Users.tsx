// SC-22 利用者・権限管理。一覧で探して選び、右の登録の欄で直す。開いた直後の欄は空で、そのまま登録できる
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";
import {
  CodeField,
  DataTable,
  DetailPane,
  FieldRound,
  SearchDetailPage,
  SearchPanel,
  SelectField,
  StatusMark,
  TextField,
  USER_STATUSES,
  USER_TYPES,
  choicesOf,
  dayEndJst,
  dayStartJst,
  formatDateTime,
  message,
  todayJst,
  useSubmitOnce,
  type Action,
  type DateRange,
  type RemoteColumn,
  type StatusValue,
} from "../../../shared";
import { request, type Query } from "../../../shared/app/api";
import { useDirty } from "../../../shared/app/dirty";
import { useUnchanged } from "../../../shared/app/unchanged";
import { DISCARD_BACK, useDiscardConfirm } from "../../../shared/app/discard";
import { ErrorGuide } from "../../../shared/app/ErrorGuide";
import { useFieldLeft } from "../../../shared/app/fieldLeft";
import { useFailure, type ScreenText } from "../../../shared/app/failure";
import { useListSearch } from "../../../shared/app/listSearch";
import { incomplete } from "../../../shared/screen/DateEntry";
import { hold, release, versionOf, type Held } from "../../../shared/screen/DraftVersion";
import { useNotify } from "../../../shared/app/notify";
import type { CreatedUser, Page, RoleRow, UserDetail, UserRow } from "../../../shared/app/types";
import { primaryOf } from "../../../shared/screen/KeyBar";
import { institutionCodePicker, lookupInstitution, useOffices } from "./institutions";
import {
  API_NAMES,
  CHANGE_FIELDS,
  EMPTY_FORM,
  changeCautions,
  createBody,
  fieldsChanged,
  formOf,
  isDirtyForm,
  keepEdits,
  missingFields,
  stopsOnSave,
  updateBody,
  type UserForm,
} from "./userForm";
import { UserPane, type UserOperations } from "./UserPane";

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
  status: "利用中" satisfies StatusValue<"利用状態">,
  institution: "",
  office: "",
  login: { from: "", to: "" },
};

/** 「ほかの条件」に入れる条件 */
const moreOf = ({ institution, office, login }: Conditions) => ({ institution, office, login });

function fetchUsers(c: Conditions, page: number, size: number) {
  const params: Query = {
    user_type: c.userType,
    keyword: c.keyword,
    role_code: c.role,
    user_status: c.status,
    institution_code: c.institution,
    office_code: c.office,
    last_login_at_from: c.login.from && dayStartJst(c.login.from),
    last_login_at_to: c.login.to && dayEndJst(c.login.to),
    page,
    size,
    sort: "user_type,login_id",
  };
  return request<Page<UserRow>>("/api/internal/users", { query: params });
}

const readUser = (userId: string) => request<UserDetail>(`/api/internal/users/${encodeURIComponent(userId)}`);

const NOT_ALLOWED: ScreenText = {
  kind: "エラー",
  text: "この利用者には付けられない役割です。利用者区分に合う役割を選び直してください",
  field: "role_codes",
};
const DUPLICATE = message("MSG-C16", { 対象: "ログイン ID か社員番号" });
const NO_MASTER = message("MSG-C22", { 対象: "所属営業所か医療機関" });
const NO_MAIL_CREATE: ScreenText = {
  kind: "エラー",
  text: "メールアドレスが登録されていないため、利用者を登録できません。メールアドレスを入れてください",
  field: "email",
};
const NO_MAIL_ISSUE: ScreenText = {
  kind: "エラー",
  text: "メールアドレスが登録されていないため、発行できません。メールアドレスを入れて利用者を変更してから、もう一度発行してください",
  field: "email",
};
const CANNOT_RESUME: ScreenText = {
  kind: "エラー",
  text: "退職か担当外の利用者は再開できません。在籍状態か担当状態を直して利用者を変更してから、もう一度再開してください",
};

const nameOf = (form: UserForm) => (form.userType === "社員" ? form.employeeName : form.contactName);

/** 窓に出す、だれについてか。内部の識別子（利用者 ID）は出さない */
const aboutOf = (form: UserForm) => `${nameOf(form)}（${form.loginId}）`;

/** still は、欄の中身を替えても焦点を見出しへ移さない（画面を開いたとき・登録した後） */
type Selected = { isNew: true; still?: boolean } | { isNew: false; detail: UserDetail; still?: boolean };

export function UsersScreen() {
  const navigate = useNavigate();
  const notify = useNotify();
  const failure = useFailure();
  const offices = useOffices();
  const users = useListSearch<Conditions, UserRow>({
    key: "users",
    defaults: () => DEFAULTS,
    fetch: fetchUsers,
    fitted: true,
    onError: (error, on) => failure.report(error, { on }),
  });
  const { cond, setCond } = users;
  const [roles, setRoles] = useState<readonly RoleRow[]>([]);
  const [selected, setSelected] = useState<Selected>({ isNew: true, still: true });
  // form は区画に入れている値、saved は読んだ値
  const [{ form, saved, held }, setValues] = useState({ form: EMPTY_FORM, saved: EMPTY_FORM, held: {} as Held });
  const [showErrors, setShowErrors] = useState(false);
  const [suspendedOn, setSuspendedOn] = useState(todayJst);
  /** 登録できたが、まだ読み込めていない利用者 */
  const [created, setCreated] = useState<string | null>(null);
  /** 新しく入れる操作をした回数。登録の欄の最初の欄へ移る合図 */
  const [newCount, setNewCount] = useState(0);
  /** 欄の中身を入れ替えた回数（FieldRound に渡す） */
  const [round, setRound] = useState(0);
  /** 区画を替えた回数。遅れて届いた応答で、別の利用者の区画を書き換えない */
  const pane = useRef(0);
  const started = useRef(false);
  /** 一覧で選んだ利用者を読んでいる */
  const [reading, setReading] = useState(false);
  const act = useSubmitOnce((run: () => Promise<void>) => run());

  useFieldLeft(() => {
    if (Object.keys(held).length > 0) setValues((now) => ({ ...now, held: release(now) }));
  });

  const detail = selected.isNew ? null : selected.detail;
  const dirty = isDirtyForm(form, saved);
  useDirty(dirty);
  const unchanged = useUnchanged(dirty, fieldsChanged(form, saved), round, act.busy);
  const discard = useDiscardConfirm(dirty);

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    request<{ items: RoleRow[] }>("/api/internal/roles").then(
      (found) => setRoles(found.items),
      (error: unknown) => failure.report(error, { load: true }),
    );
    // 画面を開いたときの 1 回だけ
  }, []);

  const show = (next: Selected, values: UserForm) => {
    pane.current += 1;
    setReading(false);
    setSelected(next);
    setRound((count) => count + 1);
    setValues({ form: values, saved: values, held: {} });
    setShowErrors(false);
    setCreated(null);
    setSuspendedOn(todayJst());
  };

  /** 1 件を読んで開く。読めなければ、その失敗を返す */
  const open = async (userId: string, still = false): Promise<unknown> => {
    const asked = ++pane.current;
    setReading(true);
    try {
      const found = await readUser(userId);
      if (asked !== pane.current) return null;
      failure.clear();
      show({ isNew: false, detail: found, still }, formOf(found));
      return null;
    } catch (error) {
      if (asked !== pane.current) return null;
      setReading(false);
      return error;
    }
  };

  /** 一覧で選んだときと「読み直す」を押したとき。読めなければ、今の欄のまま窓で知らせる */
  const pick = async (userId: string, still = false) => {
    const error = await open(userId, still);
    if (error !== null) failure.report(error);
  };

  /** 「読み直す」を押したとき。一覧も読む。どちらかが読めなければ、今の欄とボタンのまま窓で知らせる */
  const refresh = (userId: string) =>
    void act.submit(async () => {
      const error = (await users.reload()) ?? (await open(userId, true));
      if (error !== null) failure.report(error);
    });

  /** 登録した利用者を開く。読めなければ、入れた値は登録済みとして残し、「読み直す」で開けるようにする */
  const openCreated = async (userId: string): Promise<unknown> => {
    const error = await open(userId, true);
    if (error !== null) {
      setCreated(userId);
      setValues((now) => ({ ...now, saved: now.form }));
    }
    return error;
  };

  /** 開いている利用者を読み直す。sent のほかの入れかけは残す。読めなければ、その失敗を返す */
  const reload = async (userId: string, sent: readonly (keyof UserForm)[]): Promise<unknown> => {
    const asked = pane.current;
    try {
      const found = await readUser(userId);
      if (asked !== pane.current) return null;
      const loaded = formOf(found);
      setSelected({ isNew: false, detail: found, still: true });
      setValues((now) => {
        const kept = keepEdits(now.form, now.saved, loaded, sent);
        return { form: kept, saved: loaded, held: hold({ ...now, form: kept, loaded, version: detail?.version }) };
      });
      setShowErrors(false);
      return null;
    } catch (error) {
      return error;
    }
  };

  const openNew = () => {
    failure.clear();
    show({ isNew: true }, EMPTY_FORM);
    setNewCount((count) => count + 1);
  };

  /** 操作を 1 回呼び、できたら区画と一覧を読み直してから、結果の窓を 1 つ出す。sent は区画の値のうち送った項目 */
  const operate = (
    call: () => Promise<string>,
    done: string,
    texts: Readonly<Record<string, ScreenText>> = {},
    sent: readonly (keyof UserForm)[] = [],
  ) =>
    void act.submit(async () => {
      failure.clear();
      const asked = pane.current;
      // 送っていない直しかけの値は、窓に出さない
      const target = aboutOf(detail && sent !== CHANGE_FIELDS ? saved : form);
      try {
        const userId = await call();
        // 操作の間に別の利用者へ移っていたら、区画は触らない。登録の後は登録した利用者を開く
        const unread = asked === pane.current ? await (detail ? reload(userId, sent) : openCreated(userId)) : null;
        const error = (await users.reload()) ?? unread;
        if (error === null) notify({ kind: "完了", text: done, target });
        else failure.unread(error, { text: done, target });
      } catch (error) {
        failure.report(error, { texts, userType: form.userType });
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
      async () =>
        (await request<CreatedUser>("/api/internal/users", { method: "POST", body: createBody(form) })).user_id,
      message("MSG-C13", { 対象: "利用者" }).text,
      {
        ROLE_NOT_ALLOWED: NOT_ALLOWED,
        DUPLICATE_KEY: DUPLICATE,
        MASTER_NOT_FOUND: NO_MASTER,
        MAIL_NOT_REGISTERED: NO_MAIL_CREATE,
      },
    );
  };

  /** 区画の値を送る操作の版。ほかの人の直しと重なった欄は、直し始めたときの版（DC-253） */
  const versionFor = (keys: readonly (keyof UserForm)[]) =>
    versionOf({ form, saved, held, version: detail?.version, keys });

  const change = (user: UserDetail) => {
    if (!complete(false)) return;
    if (!fieldsChanged(form, saved) && !stopsOnSave(saved, user.user_status === "利用中")) return unchanged.tell();
    operate(
      () => post(user.user_id, "", updateBody(form, versionFor(CHANGE_FIELDS)), "PUT"),
      message("MSG-C14", { 対象: "利用者" }).text,
      { DUPLICATE_KEY: DUPLICATE, MASTER_NOT_FOUND: NO_MASTER },
      CHANGE_FIELDS,
    );
  };

  const cautions = detail ? changeCautions(form, saved) : [];
  // actions は上下の帯に出す操作、operations は登録の欄の中に出す操作
  const actions: Action[] = [];
  const operations: UserOperations = {};
  const busy = act.busy;
  // F9 と Ctrl+Enter に当てる操作は、新しく入れているか選んだかで替わる
  const primary = primaryOf({ screen: "SC-22", selected: detail?.user_status ?? null });
  const kindOf = (label: string) => (label === primary ? "primary" : "normal");

  if (selected.isNew && created === null) {
    actions.push({
      id: "create",
      kind: kindOf("利用者を登録"),
      label: "利用者を登録",
      short: "登録",
      onClick: create,
      busy,
    });
  }
  actions.push({
    id: "new",
    kind: "normal",
    label: "新しい利用者を入れる",
    fkey: "F2",
    onClick: () => discard.guard(openNew),
  });
  if (detail) {
    const { user_id: id, version } = detail;
    const target = aboutOf(saved);
    const active = detail.user_status === "利用中";
    actions.push({
      id: "change",
      kind: kindOf("利用者を変更"),
      label: "利用者を変更",
      short: "変更",
      busy,
      onClick: () => change(detail),
      // 誤りがあるときは、聞く前に誤りを知らせる
      confirm:
        cautions.length > 0 && !missingFields(form, false)
          ? {
              message: `この利用者を変更します。${cautions.join("")} 変更しますか`,
              target,
              confirmLabel: "はい（変更する）",
              cancelLabel: "いいえ（変更しない）",
            }
          : undefined,
    });
    operations.roles = {
      id: "roles",
      kind: "normal",
      label: "役割を割り当てる",
      busy,
      confirm: {
        message: "役割を全部入れ替えます。この人の今のログインはすべて切れます。割り当てますか",
        target,
        confirmLabel: "はい（割り当てる）",
        cancelLabel: "いいえ（割り当てない）",
      },
      onClick: () =>
        operate(
          () => post(id, "/roles", { version: versionFor(["roles"]), role_codes: form.roles }, "PUT"),
          "役割を割り当てました。本人がログインし直すと、新しい役割で使えます",
          { ROLE_NOT_ALLOWED: NOT_ALLOWED },
          ["roles"],
        ),
    };
    if (active && detail.password_managed) {
      operations.temporary = {
        id: "temporary",
        kind: "normal",
        label: "仮のパスワードを発行",
        busy,
        confirm: {
          message:
            "仮のパスワードを発行して本人へメールで送ります。使えるのは 7 日間です。今のログインは切れます。発行しますか",
          target,
          confirmLabel: "はい（発行する）",
          cancelLabel: "いいえ（発行しない）",
        },
        onClick: () =>
          operate(
            () => post(id, "/temporary-password", { version }),
            "仮のパスワードを発行して本人へメールで送りました。本人は次のログインでパスワードを変えます",
            { MAIL_NOT_REGISTERED: NO_MAIL_ISSUE },
          ),
      };
    }
    if (detail.locked) {
      operations.unlock = {
        id: "unlock",
        kind: "normal",
        label: "ロックを解除",
        busy,
        confirm: {
          message: "この利用者のロックを解除します。解除しますか",
          target,
          confirmLabel: "はい（解除する）",
          cancelLabel: "いいえ（解除しない）",
        },
        onClick: () => operate(() => post(id, "/unlock", { version }), "ロックを解除しました。すぐにログインできます"),
      };
    }
    if (!active) {
      operations.resume = {
        id: "resume",
        kind: "normal",
        label: "利用者を再開",
        busy,
        onClick: () =>
          operate(() => post(id, "/resume", { version }), "利用者を再開しました", { VALIDATION_ERROR: CANNOT_RESUME }),
      };
    } else {
      operations.suspend = {
        id: "suspend",
        kind: "danger",
        label: "利用者を止める",
        busy,
        disabledReason:
          suspendedOn === "" || incomplete(suspendedOn) || suspendedOn > todayJst()
            ? "停止日に今日以前の日を入れてください。"
            : undefined,
        confirm: {
          message: "この利用者を止めます。今のログインはすべて切れます。止めますか",
          target,
          confirmLabel: "はい（止める）",
          cancelLabel: "いいえ（止めない）",
        },
        onClick: () =>
          operate(() => post(id, "/suspend", { version, suspended_on: suspendedOn }), "利用者を止めました"),
      };
    }
  }
  actions.push({
    id: "menu",
    kind: "back",
    label: "メニューに戻る",
    onClick: () => navigate("/menu"),
    confirm: dirty ? DISCARD_BACK : undefined,
  });

  const search = () => {
    if (users.searching) return;
    failure.clear();
    users.search(cond);
  };
  const main = actions.find((a) => a.kind === "primary");
  const reloadable = detail?.user_id ?? created;

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  const roleNames = new Map(roles.map((r) => [r.role_code, r.role_name]));
  const columns: (RemoteColumn<UserRow> & { sortable?: false })[] = [
    { key: "user_type", header: "利用者区分", width: 114, render: (r) => r.user_type },
    { key: "display_name", header: "氏名", width: 152, pinned: true, render: (r) => r.display_name },
    { key: "login_id", header: "ログイン ID", width: 141, mono: true, render: (r) => r.login_id },
    {
      key: "roles",
      header: "役割",
      width: 84,
      stretch: true,
      render: (r) => r.roles.map((c) => roleNames.get(c) ?? c).join("・"),
    },
    {
      key: "user_status",
      header: "利用状態",
      width: 88,
      render: (r) => <StatusMark kind="利用状態" status={r.user_status} />,
    },
    { key: "locked", header: "ロック中", width: 70, render: (r) => (r.locked ? "ロック中" : "") },
    { key: "last_login_at", header: "最終ログイン日時", width: 159, render: (r) => formatDateTime(r.last_login_at) },
  ];

  const moreFields = (
    <>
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
        <TextField
          label="所属営業所"
          code
          hint="営業所コード"
          maxLength={4}
          value={cond.office}
          onChange={(office) => setCond({ ...cond, office })}
        />
      )}
    </>
  );

  return (
    <>
      <SearchDetailPage
        title="利用者・権限管理"
        actions={actions}
        reading={reading}
        notice={unchanged.notice}
        keys={{ search, clear: users.clear }}
        tip={`${main ? `Ctrl+Enter でも${main.short}・` : ""}一覧は矢印で選び Enter で開く`}
        search={
          <SearchPanel
            searching={users.searching}
            onSearch={search}
            onClear={users.clear}
            more={{
              values: moreOf(cond),
              defaults: moreOf(DEFAULTS),
              dateRanges: [
                { label: "最終ログイン日時", value: cond.login, onChange: (login) => setCond({ ...cond, login }) },
              ],
              children: moreFields,
            }}
          >
            <SelectField
              label="利用者区分"
              placeholder="指定なし"
              options={choicesOf(USER_TYPES)}
              value={cond.userType}
              onChange={(userType) => setCond({ ...cond, userType })}
            />
            <TextField
              label="氏名"
              hint="ログイン ID の一部も可"
              value={cond.keyword}
              onChange={(keyword) => setCond({ ...cond, keyword })}
            />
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
              options={choicesOf(USER_STATUSES.map((s) => s.value))}
              value={cond.status}
              onChange={(status) => setCond({ ...cond, status })}
            />
          </SearchPanel>
        }
        list={
          <DataTable
            caption="利用者の一覧"
            subject="利用者"
            columns={columns}
            rows={users.rows}
            total={users.total}
            page={users.query.page}
            pageSize={users.query.size}
            fit
            onSizeChange={users.fit}
            onPageChange={users.goPage}
            loading={users.loading}
            overLimit={users.over}
            unread={users.unread}
            rowKey={(r) => r.user_id}
            selection="single"
            selectedKeys={detail ? [detail.user_id] : []}
            onSelectionChange={() => {}}
            onActivate={(r) => discard.guard(() => void pick(r.user_id))}
          />
        }
        detail={
          <DetailPane
            selectedNo={selected.isNew ? "新規" : saved.loginId}
            title={selected.isNew ? "利用者" : nameOf(saved)}
            kind={selected.isNew ? undefined : "利用者"}
            keepFocus={selected.still}
            newCount={newCount}
            onReload={reloadable && (failure.stale || created !== null) ? () => refresh(reloadable) : undefined}
          >
            <FieldRound value={round}>
              <UserPane
                detail={detail}
                form={form}
                onChange={(patch) => {
                  setValues((now) => ({ ...now, form: { ...now.form, ...patch } }));
                  failure.fix(Object.keys(patch).map((key) => API_NAMES[key as keyof UserForm] ?? key));
                }}
                roles={roles}
                offices={offices}
                showErrors={showErrors}
                errors={failure.fields}
                suspendedOn={suspendedOn}
                onSuspendedOn={setSuspendedOn}
                today={todayJst()}
                actions={operations}
              />
            </FieldRound>
          </DetailPane>
        }
      />
      {discard.dialog}
    </>
  );
}
