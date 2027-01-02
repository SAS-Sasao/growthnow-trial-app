// SC-06 販売許可（品質保証・薬事。API-044・045）。一覧で選ぶと直し、選んでいなければ新しい許可を入れる
import { useState } from "react";
import {
  DataTable,
  DateField,
  EntryFact,
  EntrySplit,
  FieldRound,
  SelectField,
  StatusMark,
  TextField,
  formatDate,
  message,
  todayJst,
} from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { useDiscardConfirm } from "../../../../shared/app/discard";
import { useMe } from "../../../../shared/app/session";
import { incomplete } from "../../../../shared/screen/DateEntry";
import { countWrong, institutionUrl, type Block, type BlockContext, type TabSection } from "./block";
import { expiryOf } from "./expiry";
import type { Columns } from "./listCommon";
import { nameOf, optionsOf, userNameOf } from "./masterCodes";
import { useDraft } from "./masterDraft";
import type { CodeItem, License } from "./masterTypes";

const keyOf = (license: License) => `${license.license_type_code}|${license.valid_from}`;

const formOf = (license: License | undefined) => ({
  type: license?.license_type_code ?? "",
  validFrom: license?.valid_from ?? "",
  validTo: license?.valid_to ?? "",
  licenseNo: license?.license_no ?? "",
  verifiedOn: license?.verified_on ?? todayJst(),
});

/** 注意の印は、許可種別ごとに一番遅い有効期限の許可にだけ付ける */
function latestKeys(licenses: readonly License[]): Set<string> {
  const latest = new Map<string, License>();
  for (const license of licenses) {
    const now = latest.get(license.license_type_code);
    if (!now || license.valid_to > now.valid_to) latest.set(license.license_type_code, license);
  }
  return new Set([...latest.values()].map(keyOf));
}

function columns(licenses: readonly License[], types: readonly CodeItem[]): Columns<License> {
  const latest = latestKeys(licenses);
  const today = todayJst();
  return [
    { key: "type", header: "許可種別", width: 188, pinned: true, render: (r) => nameOf(types, r.license_type_code) },
    { key: "from", header: "有効開始日", width: 92, mono: true, render: (r) => formatDate(r.valid_from) },
    {
      key: "to",
      header: "有効期限",
      width: 196,
      mono: true,
      render: (r) => {
        const expiry = latest.has(keyOf(r)) ? expiryOf(r.valid_to, today) : undefined;
        return (
          <>
            {formatDate(r.valid_to)} {expiry && <StatusMark kind="販売許可の期限" status={expiry} />}
          </>
        );
      },
    },
    { key: "no", header: "許可番号", width: 116, stretch: true, mono: true, render: (r) => r.license_no },
    { key: "verified", header: "確認日", width: 92, mono: true, render: (r) => formatDate(r.verified_on) },
  ];
}

/** 変更のときに送る項目 */
const CHANGE_FIELDS = ["validTo", "licenseNo", "verifiedOn"] as const;

export function useLicenses(
  context: BlockContext,
  editable: boolean,
  types: readonly CodeItem[],
  employees: readonly CodeItem[],
): Block {
  const { detail } = context;
  const me = useMe();
  const licenses = detail?.licenses ?? [];
  const [selectedKey, setSelectedKey] = useState("");
  const selected = licenses.find((l) => keyOf(l) === selectedKey);
  const draft = useDraft(formOf(selected), selected?.version, selected ? keyOf(selected) : "new");
  const [showErrors, setShowErrors] = useState(false);
  const dirty = editable && draft.dirty;
  const discard = useDiscardConfirm(dirty);
  const [newCount, setNewCount] = useState(0);
  const section: TabSection = { tab: "販売許可", view: null, dirty: false, errors: 0, revert: () => draft.reset() };
  if (!detail) return { sections: [section], actions: [] };

  const { form } = draft;
  const today = todayJst();
  const errors = context.errorsOf("販売許可");
  const periodError =
    form.validFrom && form.validTo && !incomplete(form.validTo) && form.validTo <= form.validFrom
      ? "有効開始日より後の日を入れてください。"
      : undefined;

  const found = {
    license_type_code: !form.type,
    valid_from: !form.validFrom || incomplete(form.validFrom),
    valid_to: !form.validTo || incomplete(form.validTo) || Boolean(periodError),
    license_no: !form.licenseNo,
    verified_on: !form.verifiedOn || incomplete(form.verifiedOn) || form.verifiedOn > today,
  };
  const set = (patch: Partial<typeof form>, name: string) => {
    draft.set(patch);
    context.fix("販売許可", [name]);
  };
  const select = (key: string, fresh = false) =>
    discard.guard(() => {
      draft.reset();
      setSelectedKey(key);
      setShowErrors(false);
      context.fix("販売許可", Object.keys(found));
      if (fresh) setNewCount((count) => count + 1);
    });

  const complete = (action: string) => {
    setShowErrors(true);
    if (!Object.values(found).some(Boolean)) return true;
    context.invalid(action);
    return false;
  };
  const texts = {
    DUPLICATE_KEY: { ...message("MSG-C16", { 対象: "許可種別と有効開始日の販売許可" }), field: "license_type_code" },
    MASTER_NOT_FOUND: { ...message("MSG-C22", { 対象: "許可種別" }), field: "license_type_code" },
  };
  const targetOf = (type: string) => `${nameOf(types, type)}（${form.licenseNo}）`;
  const values = { valid_to: form.validTo, license_no: form.licenseNo, verified_on: form.verifiedOn };

  const register = () => {
    if (!complete("販売許可を登録")) return;
    context.operate(
      "販売許可を登録",
      async () => {
        await request(institutionUrl(detail.institution_code, "/licenses"), {
          method: "POST",
          body: { license_type_code: form.type, valid_from: form.validFrom, ...values },
        });
        return { text: message("MSG-C13", { 対象: "販売許可" }).text, target: targetOf(form.type) };
      },
      texts,
      () => {
        draft.reset();
        setShowErrors(false);
      },
    );
  };

  const change = (license: License) => {
    if (!complete("販売許可を変更")) return;
    // 同じ値でも送る。確かめ直した記録として、サーバーが確認者を書く
    const path = `/licenses/${encodeURIComponent(license.license_type_code)}/${license.valid_from}`;
    context.operate(
      "販売許可を変更",
      async () => {
        await request(institutionUrl(detail.institution_code, path), {
          method: "PUT",
          body: { version: draft.versionOf(CHANGE_FIELDS), ...values },
        });
        return { text: message("MSG-C14", { 対象: "販売許可" }).text, target: targetOf(license.license_type_code) };
      },
      texts,
      () => {
        draft.settle(CHANGE_FIELDS);
        setShowErrors(false);
      },
    );
  };

  const verifier = selected ? userNameOf(employees, selected.verified_by) : editable ? me.display_name : "";
  const fields = (
    <>
      {selected || !editable ? (
        <>
          <EntryFact label="許可種別" value={nameOf(types, selected?.license_type_code)} />
          <EntryFact label="有効開始日" value={selected && formatDate(selected.valid_from)} code />
        </>
      ) : (
        <>
          <SelectField
            label="許可種別"
            required
            showErrors={showErrors}
            error={errors.license_type_code}
            placeholder="選んでください"
            options={optionsOf(types, form.type)}
            value={form.type}
            onChange={(type) => set({ type }, "license_type_code")}
          />
          <DateField
            label="有効開始日"
            required
            showErrors={showErrors}
            error={errors.valid_from}
            value={form.validFrom}
            onChange={(validFrom) => set({ validFrom }, "valid_from")}
          />
        </>
      )}
      {editable ? (
        <>
          <DateField
            label="有効期限"
            required
            showErrors={showErrors}
            error={periodError ?? errors.valid_to}
            value={form.validTo}
            onChange={(validTo) => set({ validTo }, "valid_to")}
          />
          <TextField
            label="許可番号"
            required
            showErrors={showErrors}
            error={errors.license_no}
            code
            maxLength={40}
            value={form.licenseNo}
            onChange={(licenseNo) => set({ licenseNo }, "license_no")}
          />
          <DateField
            label="確認日"
            required
            showErrors={showErrors}
            error={errors.verified_on}
            max={today}
            value={form.verifiedOn}
            onChange={(verifiedOn) => set({ verifiedOn }, "verified_on")}
          />
        </>
      ) : (
        <>
          <EntryFact label="有効期限" value={selected && formatDate(selected.valid_to)} code />
          <EntryFact label="許可番号" value={selected?.license_no} code />
          <EntryFact label="確認日" value={selected && formatDate(selected.verified_on)} code />
        </>
      )}
      <EntryFact label="確認者" value={verifier} />
    </>
  );

  const view = (
    <EntrySplit
      title={selected || !editable ? "選んだ販売許可" : "新しい販売許可"}
      row={selected && selectedKey}
      newCount={newCount}
      list={
        <DataTable
          caption="販売許可の一覧"
          subject="販売許可"
          columns={columns(licenses, types)}
          rows={licenses}
          rowKey={keyOf}
          scroll
          selection="single"
          selectedKeys={selected ? [selectedKey] : []}
          onSelectionChange={() => {}}
          onActivate={(r) => select(keyOf(r))}
        />
      }
    >
      <FieldRound value={draft.round}>{fields}</FieldRound>
      {discard.dialog}
    </EntrySplit>
  );

  const actions: Block["actions"] = [];
  if (editable) {
    if (selected) {
      actions.push({
        id: "license-change",
        kind: "normal",
        label: "販売許可を変更",
        short: "変更",
        busy: context.busy,
        onClick: () => change(selected),
      });
    } else {
      actions.push({
        id: "license-add",
        kind: "normal",
        label: "販売許可を登録",
        short: "登録",
        busy: context.busy,
        onClick: register,
      });
    }
    actions.push({
      id: "license-new",
      kind: "normal",
      label: "新しく入れる",
      fkey: "F2",
      onClick: () => select("", true),
    });
  }
  return {
    sections: [
      { ...section, view, dirty, errors: countWrong(errors, showErrors, found), row: selected && selectedKey },
    ],
    actions,
  };
}
