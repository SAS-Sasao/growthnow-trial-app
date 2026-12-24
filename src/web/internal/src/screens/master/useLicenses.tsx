// SC-06 販売許可（品質保証・薬事。API-044・045）。一覧で選ぶと直し、選んでいなければ新しい許可を入れる
import { useState } from "react";
import {
  DataTable,
  DateField,
  DetailPane,
  FieldGrid,
  FieldList,
  Section,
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
import { institutionUrl, type Block, type BlockContext } from "./block";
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

function columns(licenses: readonly License[], types: readonly CodeItem[], employees: readonly CodeItem[]): Columns<License> {
  const latest = latestKeys(licenses);
  const today = todayJst();
  return [
    { key: "type", header: "許可種別", width: 170, pinned: true, render: (r) => nameOf(types, r.license_type_code) },
    { key: "from", header: "有効開始日", width: 110, render: (r) => formatDate(r.valid_from) },
    {
      key: "to",
      header: "有効期限",
      width: 210,
      render: (r) => {
        const expiry = latest.has(keyOf(r)) ? expiryOf(r.valid_to, today) : undefined;
        return (
          <>
            {formatDate(r.valid_to)} {expiry && <StatusMark kind="販売許可の期限" status={expiry} />}
          </>
        );
      },
    },
    { key: "no", header: "許可番号", width: 160, mono: true, render: (r) => r.license_no },
    { key: "verified", header: "確認日", width: 110, render: (r) => formatDate(r.verified_on) },
    { key: "by", header: "確認者", width: 110, render: (r) => userNameOf(employees, r.verified_by) || undefined },
  ];
}

export function useLicenses(context: BlockContext, editable: boolean, types: readonly CodeItem[], employees: readonly CodeItem[]): Block {
  const { detail } = context;
  const me = useMe();
  const licenses = detail?.licenses ?? [];
  const [selectedKey, setSelectedKey] = useState("");
  const selected = licenses.find((l) => keyOf(l) === selectedKey);
  const draft = useDraft(formOf(selected), selected ? keyOf(selected) : "new");
  const [showErrors, setShowErrors] = useState(false);
  const dirty = editable && draft.dirty;
  const discard = useDiscardConfirm(dirty);
  if (!detail) return { view: null, actions: [], dirty: false };

  const { form } = draft;
  const today = todayJst();
  const errors = context.errorsOf("license");
  const periodError = form.validFrom && form.validTo && form.validTo <= form.validFrom ? "有効開始日より後の日を入れてください。" : undefined;

  const select = (key: string) =>
    discard.guard({ confirmLabel: "捨てて開く", cancelLabel: "開かない" }, () => {
      setSelectedKey(key);
      setShowErrors(false);
    });

  const complete = () => {
    const missing = !form.type || !form.validFrom || !form.validTo || !form.licenseNo || !form.verifiedOn;
    if (!missing && !periodError && form.verifiedOn <= today) return true;
    setShowErrors(true);
    context.invalid();
    return false;
  };
  const texts = {
    DUPLICATE_KEY: message("MSG-C16", { 対象: "許可種別と有効開始日の販売許可" }),
    MASTER_NOT_FOUND: message("MSG-C22", { 対象: "許可種別" }),
  };
  const values = { valid_to: form.validTo, license_no: form.licenseNo, verified_on: form.verifiedOn };

  const register = () => {
    if (!complete()) return;
    context.operate(
      "license",
      async () => {
        await request(institutionUrl(detail.institution_code, "/licenses"), {
          method: "POST",
          body: { license_type_code: form.type, valid_from: form.validFrom, ...values },
        });
        return message("MSG-C13", { 対象: "販売許可" }).text;
      },
      texts,
      () => {
        draft.reset();
        setShowErrors(false);
      },
    );
  };

  const change = (license: License) => {
    if (!complete()) return;
    const path = `/licenses/${encodeURIComponent(license.license_type_code)}/${license.valid_from}`;
    context.operate(
      "license",
      async () => {
        await request(institutionUrl(detail.institution_code, path), { method: "PUT", body: { version: license.version, ...values } });
        return message("MSG-C14", { 対象: "販売許可" }).text;
      },
      texts,
    );
  };

  const fields = (
    <FieldGrid>
      {selected ? (
        <FieldList
          items={[
            { label: "許可種別", value: nameOf(types, selected.license_type_code) },
            { label: "有効開始日", value: formatDate(selected.valid_from) },
          ]}
        />
      ) : (
        <>
          <SelectField label="許可種別" required showErrors={showErrors} error={errors.license_type_code} placeholder="選んでください" options={optionsOf(types, form.type)} value={form.type} onChange={(type) => draft.set({ type })} />
          <DateField label="有効開始日" required showErrors={showErrors} error={errors.valid_from} value={form.validFrom} onChange={(validFrom) => draft.set({ validFrom })} />
        </>
      )}
      <DateField label="有効期限" required showErrors={showErrors} error={periodError ?? errors.valid_to} value={form.validTo} onChange={(validTo) => draft.set({ validTo })} />
      <TextField label="許可番号" required showErrors={showErrors} error={errors.license_no} code maxLength={40} value={form.licenseNo} onChange={(licenseNo) => draft.set({ licenseNo })} />
      <DateField label="確認日" required showErrors={showErrors} error={errors.verified_on} max={today} value={form.verifiedOn} onChange={(verifiedOn) => draft.set({ verifiedOn })} />
      <FieldList items={[{ label: "確認者", value: me.display_name }]} />
    </FieldGrid>
  );

  const tableProps = {
    caption: "販売許可の一覧",
    subject: "販売許可",
    columns: columns(licenses, types, employees),
    rows: licenses,
    rowKey: keyOf,
  };
  // 直せない役割には行を選ばせない
  const table = editable ? (
    <DataTable {...tableProps} selection="single" selectedKeys={selected ? [selectedKey] : []} onSelectionChange={() => {}} onActivate={(r) => select(keyOf(r))} />
  ) : (
    <DataTable {...tableProps} />
  );

  const view = (
    <Section title="販売許可">
      {table}
      {editable &&
        (selected ? (
          <DetailPane selectedNo={selected.license_no} title="販売許可" onClose={() => select("")}>
            {fields}
          </DetailPane>
        ) : (
          fields
        ))}
      {discard.dialog}
    </Section>
  );

  const actions: Block["actions"] = [];
  if (editable) {
    if (selected) {
      actions.push({ id: "license-change", kind: "normal", label: "販売許可を変更", busy: context.busy, onClick: () => change(selected) });
    } else {
      actions.push({ id: "license-add", kind: "normal", label: "販売許可を登録", busy: context.busy, onClick: register });
    }
  }
  return { view, actions, dirty };
}
