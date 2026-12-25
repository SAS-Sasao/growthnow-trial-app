// SC-06 納品先（営業事務。API-042・043）。一覧で選ぶと直し、選んでいなければ新しい納品先を入れる
import { useState } from "react";
import {
  DataTable,
  DetailPane,
  FieldGrid,
  FieldList,
  Section,
  SelectField,
  StatusMark,
  TextField,
  choicesOf,
  message,
  phoneNumberError,
  postalCodeError,
} from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { useDiscardConfirm } from "../../../../shared/app/discard";
import { institutionUrl, type Block, type BlockContext } from "./block";
import { DESTINATION_LIMIT_OVER } from "./institutionText";
import type { Columns } from "./listCommon";
import { nameOf, optionsOf } from "./masterCodes";
import { useDraft } from "./masterDraft";
import type { CodeItem, Destination } from "./masterTypes";

const formOf = (d: Destination | undefined) => ({
  code: d?.destination_code ?? "",
  name: d?.destination_name ?? "",
  department: d?.hospital_department_code ?? "",
  postalCode: d?.postal_code ?? "",
  address: d?.address ?? "",
  phone: d?.phone_no ?? "",
  center: d?.center_code ?? "",
  status: d?.destination_status ?? "利用中",
});

type Form = ReturnType<typeof formOf>;

const bodyOf = (f: Form) => ({
  destination_name: f.name,
  hospital_department_code: f.department || undefined,
  postal_code: f.postalCode || undefined,
  address: f.address,
  phone_no: f.phone || undefined,
  center_code: f.center,
  destination_status: f.status,
});

const columns = (centers: readonly CodeItem[]): Columns<Destination> => [
  { key: "code", header: "納品先コード", width: 140, mono: true, render: (r) => r.destination_code },
  { key: "name", header: "納品先名", width: 200, pinned: true, render: (r) => r.destination_name },
  { key: "department", header: "病院部署コード", width: 140, mono: true, render: (r) => r.hospital_department_code },
  { key: "postal", header: "納品先の郵便番号", width: 150, mono: true, render: (r) => r.postal_code },
  { key: "address", header: "納品先の住所", width: 240, render: (r) => r.address },
  { key: "phone", header: "納品先の電話番号", width: 150, mono: true, render: (r) => r.phone_no },
  { key: "center", header: "出荷物流センター", width: 150, render: (r) => nameOf(centers, r.center_code) },
  { key: "status", header: "利用状態", width: 100, render: (r) => <StatusMark kind="利用状態" status={r.destination_status} /> },
];

export function useDestinations(context: BlockContext, editable: boolean, centers: readonly CodeItem[]): Block {
  const { detail } = context;
  const destinations = detail?.destinations ?? [];
  const [selectedCode, setSelectedCode] = useState("");
  const selected = destinations.find((d) => d.destination_code === selectedCode);
  const draft = useDraft(formOf(selected), selected?.destination_code ?? "new");
  const [showErrors, setShowErrors] = useState(false);
  const dirty = editable && draft.dirty;
  const discard = useDiscardConfirm(dirty);
  if (!detail) return { view: null, actions: [], dirty: false };

  const { form } = draft;
  const errors = context.errorsOf("destination");
  const select = (code: string) =>
    discard.guard({ confirmLabel: "捨てて開く", cancelLabel: "開かない" }, () => {
      setSelectedCode(code);
      setShowErrors(false);
    });

  const complete = () => {
    const missing = !form.code || !form.name || !form.address || !form.center;
    if (!missing && !postalCodeError(form.postalCode) && !phoneNumberError(form.phone)) return true;
    setShowErrors(true);
    context.invalid();
    return false;
  };
  const texts = {
    DESTINATION_LIMIT_OVER,
    DUPLICATE_KEY: message("MSG-C16", { 対象: "納品先コードか病院部署コード" }),
    MASTER_NOT_FOUND: message("MSG-C22", { 対象: "出荷物流センター" }),
  };

  const add = () => {
    if (!complete()) return;
    context.operate(
      "destination",
      async () => {
        await request(institutionUrl(detail.institution_code, "/destinations"), {
          method: "POST",
          body: { destination_code: form.code, ...bodyOf(form) },
        });
        return message("MSG-C13", { 対象: "納品先" }).text;
      },
      texts,
      () => {
        draft.reset();
        setShowErrors(false);
      },
    );
  };

  const change = (destination: Destination) => {
    if (!complete()) return;
    context.operate(
      "destination",
      async () => {
        await request(`/api/internal/destinations/${encodeURIComponent(destination.destination_code)}`, {
          method: "PUT",
          body: { version: destination.version, ...bodyOf(form) },
        });
        return message("MSG-C14", { 対象: "納品先" }).text;
      },
      texts,
    );
  };

  const fields = (
    <FieldGrid>
      {selected ? (
        <FieldList items={[{ label: "納品先コード", value: selected.destination_code, kind: "code" }]} />
      ) : (
        <TextField label="納品先コード" required showErrors={showErrors} error={errors.destination_code} code maxLength={14} value={form.code} onChange={(code) => draft.set({ code })} />
      )}
      <TextField label="納品先名" required showErrors={showErrors} error={errors.destination_name} maxLength={100} value={form.name} onChange={(name) => draft.set({ name })} />
      <TextField label="病院部署コード" error={errors.hospital_department_code} code maxLength={20} value={form.department} onChange={(department) => draft.set({ department })} />
      <TextField label="納品先の郵便番号" code maxLength={8} hint="例: 100-0001" check={postalCodeError} showErrors={showErrors} error={errors.postal_code} value={form.postalCode} onChange={(postalCode) => draft.set({ postalCode })} />
      <TextField label="納品先の住所" required showErrors={showErrors} error={errors.address} maxLength={200} value={form.address} onChange={(address) => draft.set({ address })} />
      <TextField label="納品先の電話番号" type="tel" code maxLength={20} check={phoneNumberError} showErrors={showErrors} error={errors.phone_no} value={form.phone} onChange={(phone) => draft.set({ phone })} />
      <SelectField label="出荷物流センター" required showErrors={showErrors} error={errors.center_code} placeholder="選んでください" options={optionsOf(centers, form.center)} value={form.center} onChange={(center) => draft.set({ center })} />
      <SelectField label="利用状態" required options={choicesOf(["利用中", "停止"])} value={form.status} onChange={(status) => draft.set({ status: status as Form["status"] })} />
    </FieldGrid>
  );

  const tableProps = {
    caption: "納品先の一覧",
    subject: "納品先",
    columns: columns(centers),
    rows: destinations,
    rowKey: (r: Destination) => r.destination_code,
  };
  // 直せない役割には行を選ばせない
  const table = editable ? (
    <DataTable {...tableProps} selection="single" selectedKeys={selected ? [selectedCode] : []} onSelectionChange={() => {}} onActivate={(r) => select(r.destination_code)} />
  ) : (
    <DataTable {...tableProps} />
  );

  const view = (
    <Section title="納品先">
      {table}
      {editable &&
        (selected ? (
          <DetailPane selectedNo={selected.destination_code} title="納品先" onClose={() => select("")}>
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
      actions.push({ id: "destination-change", kind: "normal", label: "納品先を変更", busy: context.busy, onClick: () => change(selected) });
    } else {
      actions.push({ id: "destination-add", kind: "normal", label: "納品先を足す", busy: context.busy, onClick: add });
    }
  }
  return { view, actions, dirty };
}
