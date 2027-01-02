// SC-06 納品先（営業事務。API-042・043）。一覧で選ぶと直し、選んでいなければ新しい納品先を入れる
import { useState } from "react";
import {
  DataTable,
  EntryFact,
  EntrySplit,
  FieldRound,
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
import { countWrong, institutionUrl, type Block, type BlockContext, type TabSection } from "./block";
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
  { key: "code", header: "納品先コード", width: 134, mono: true, render: (r) => r.destination_code },
  { key: "name", header: "納品先名", width: 200, pinned: true, stretch: true, render: (r) => r.destination_name },
  { key: "center", header: "出荷物流センター", width: 176, render: (r) => nameOf(centers, r.center_code) },
  {
    key: "status",
    header: "利用状態",
    width: 96,
    render: (r) => <StatusMark kind="利用状態" status={r.destination_status} />,
  },
];

export function useDestinations(context: BlockContext, editable: boolean, centers: readonly CodeItem[]): Block {
  const { detail } = context;
  const destinations = detail?.destinations ?? [];
  const [selectedCode, setSelectedCode] = useState("");
  const selected = destinations.find((d) => d.destination_code === selectedCode);
  const draft = useDraft(formOf(selected), selected?.version, selected?.destination_code ?? "new");
  const [showErrors, setShowErrors] = useState(false);
  const dirty = editable && draft.dirty;
  const discard = useDiscardConfirm(dirty);
  const [newCount, setNewCount] = useState(0);
  const section: TabSection = { tab: "納品先", view: null, dirty: false, errors: 0, revert: () => draft.reset() };
  if (!detail) return { sections: [section], actions: [] };

  const { form } = draft;
  const errors = context.errorsOf("納品先");
  const found = {
    destination_code: !form.code,
    destination_name: !form.name,
    hospital_department_code: false,
    postal_code: Boolean(postalCodeError(form.postalCode)),
    address: !form.address,
    phone_no: Boolean(phoneNumberError(form.phone)),
    center_code: !form.center,
    destination_status: false,
  };
  const set = (patch: Partial<Form>, name: string) => {
    draft.set(patch);
    context.fix("納品先", [name]);
  };
  const select = (code: string, fresh = false) =>
    discard.guard(() => {
      draft.reset();
      setSelectedCode(code);
      setShowErrors(false);
      context.fix("納品先", Object.keys(found));
      if (fresh) setNewCount((count) => count + 1);
    });

  const complete = (action: string) => {
    setShowErrors(true);
    if (!Object.values(found).some(Boolean)) return true;
    context.invalid(action);
    return false;
  };
  const target = `${form.name}（${form.code}）`;
  const texts = {
    DESTINATION_LIMIT_OVER,
    DUPLICATE_KEY: message("MSG-C16", { 対象: "納品先コードか病院部署コード" }),
    MASTER_NOT_FOUND: { ...message("MSG-C22", { 対象: "出荷物流センター" }), field: "center_code" },
  };

  const add = () => {
    if (!complete("納品先を足す")) return;
    context.operate(
      "納品先を足す",
      async () => {
        await request(institutionUrl(detail.institution_code, "/destinations"), {
          method: "POST",
          body: { destination_code: form.code, ...bodyOf(form) },
        });
        return { text: message("MSG-C13", { 対象: "納品先" }).text, target };
      },
      texts,
      () => {
        draft.reset();
        setShowErrors(false);
      },
    );
  };

  const change = (destination: Destination) => {
    if (!complete("納品先を変更")) return;
    if (!draft.dirty) return context.unchanged();
    context.operate(
      "納品先を変更",
      async () => {
        await request(`/api/internal/destinations/${encodeURIComponent(destination.destination_code)}`, {
          method: "PUT",
          body: { version: draft.versionOf(Object.keys(form) as (keyof Form)[]), ...bodyOf(form) },
        });
        return { text: message("MSG-C14", { 対象: "納品先" }).text, target };
      },
      texts,
      () => {
        draft.settle(Object.keys(form) as (keyof Form)[]);
        setShowErrors(false);
      },
    );
  };

  const fields = editable ? (
    <>
      {selected ? (
        <EntryFact label="納品先コード" value={selected.destination_code} code />
      ) : (
        <TextField
          label="納品先コード"
          required
          showErrors={showErrors}
          error={errors.destination_code}
          code
          maxLength={14}
          value={form.code}
          onChange={(code) => set({ code }, "destination_code")}
        />
      )}
      <TextField
        label="納品先名"
        required
        showErrors={showErrors}
        error={errors.destination_name}
        maxLength={100}
        value={form.name}
        onChange={(name) => set({ name }, "destination_name")}
      />
      <TextField
        label="病院部署コード"
        error={errors.hospital_department_code}
        code
        maxLength={20}
        value={form.department}
        onChange={(department) => set({ department }, "hospital_department_code")}
      />
      <TextField
        label="納品先の郵便番号"
        code
        maxLength={8}
        placeholder="例: 100-0001"
        check={postalCodeError}
        showErrors={showErrors}
        error={errors.postal_code}
        value={form.postalCode}
        onChange={(postalCode) => set({ postalCode }, "postal_code")}
      />
      <TextField
        label="納品先の住所"
        required
        showErrors={showErrors}
        error={errors.address}
        maxLength={200}
        value={form.address}
        onChange={(address) => set({ address }, "address")}
      />
      <TextField
        label="納品先の電話番号"
        type="tel"
        code
        maxLength={20}
        check={phoneNumberError}
        showErrors={showErrors}
        error={errors.phone_no}
        value={form.phone}
        onChange={(phone) => set({ phone }, "phone_no")}
      />
      <SelectField
        label="出荷物流センター"
        required
        showErrors={showErrors}
        error={errors.center_code}
        placeholder="選んでください"
        options={optionsOf(centers, form.center)}
        value={form.center}
        onChange={(center) => set({ center }, "center_code")}
      />
      <SelectField
        label="利用状態"
        required
        options={choicesOf(["利用中", "停止"])}
        value={form.status}
        onChange={(status) => set({ status: status as Form["status"] }, "destination_status")}
      />
    </>
  ) : (
    <>
      <EntryFact label="納品先コード" value={selected?.destination_code} code />
      <EntryFact label="納品先名" value={selected?.destination_name} />
      <EntryFact label="病院部署コード" value={selected?.hospital_department_code} code />
      <EntryFact label="納品先の郵便番号" value={selected?.postal_code} code />
      <EntryFact label="納品先の住所" value={selected?.address} />
      <EntryFact label="納品先の電話番号" value={selected?.phone_no} code />
      <EntryFact label="出荷物流センター" value={nameOf(centers, selected?.center_code)} />
      <EntryFact
        label="利用状態"
        value={selected && <StatusMark kind="利用状態" status={selected.destination_status} />}
      />
    </>
  );

  const view = (
    <EntrySplit
      title={selected || !editable ? "選んだ納品先" : "新しい納品先"}
      row={selected && selectedCode}
      newCount={newCount}
      list={
        <DataTable
          caption="納品先の一覧"
          subject="納品先"
          columns={columns(centers)}
          rows={destinations}
          rowKey={(r: Destination) => r.destination_code}
          scroll="1 つの医療機関に 40 まで"
          selection="single"
          selectedKeys={selected ? [selectedCode] : []}
          onSelectionChange={() => {}}
          onActivate={(r) => select(r.destination_code)}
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
        id: "destination-change",
        kind: "normal",
        label: "納品先を変更",
        short: "変更",
        busy: context.busy,
        onClick: () => change(selected),
      });
    } else {
      actions.push({
        id: "destination-add",
        kind: "normal",
        label: "納品先を足す",
        short: "足す",
        busy: context.busy,
        onClick: add,
      });
    }
    actions.push({
      id: "destination-new",
      kind: "normal",
      label: "新しく入れる",
      fkey: "F2",
      onClick: () => select("", true),
    });
  }
  return {
    sections: [
      { ...section, view, dirty, errors: countWrong(errors, showErrors, found), row: selected && selectedCode },
    ],
    actions,
  };
}
