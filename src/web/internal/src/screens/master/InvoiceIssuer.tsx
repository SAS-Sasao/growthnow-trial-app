// SC-36 請求書発行元設定。行は 1 つ。版を付けて保存する
import { useEffect, useRef, useState } from "react";
import { useNavigate } from "react-router";
import { MasterEntryPage, TableSkeleton, message, useSubmitOnce, type Action } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { useDirty } from "../../../../shared/app/dirty";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import { useFailure } from "../../../../shared/app/failure";
import { useNotify } from "../../../../shared/app/notify";
import { changed, keepEdits } from "./edits";
import { EMPTY_ISSUER, ISSUER_FIELDS, issuerBody, issuerFormOf, issuerValid, type Issuer, type IssuerForm } from "./issuerForm";
import { IssuerSections } from "./IssuerSections";

const ISSUER = "/api/internal/invoice-issuer";

export function InvoiceIssuerScreen() {
  const navigate = useNavigate();
  const notify = useNotify();
  const failure = useFailure();
  const [found, setFound] = useState<Issuer | null>(null);
  const [{ form, saved }, setValues] = useState({ form: EMPTY_ISSUER, saved: EMPTY_ISSUER });
  const [showErrors, setShowErrors] = useState(false);
  const act = useSubmitOnce((run: () => Promise<void>) => run());
  const dirty = changed(form, saved);
  useDirty(dirty);

  /** 読み直す。sent のほかの入れかけは残す */
  const read = async (sent: readonly (keyof IssuerForm)[] = []) => {
    try {
      const next = await request<Issuer>(ISSUER);
      const loaded = issuerFormOf(next);
      setFound(next);
      setValues((now) => ({ form: keepEdits(now.form, now.saved, loaded, sent), saved: loaded }));
    } catch (error) {
      failure.report(error, { load: true });
    }
  };

  const started = useRef(false);
  useEffect(() => {
    if (started.current) return;
    started.current = true;
    void read();
    // 画面を開いたときの 1 回だけ
  }, []);

  const save = (current: Issuer) => {
    if (!issuerValid(form)) {
      setShowErrors(true);
      failure.invalid();
      return;
    }
    void act.submit(async () => {
      failure.clear();
      try {
        await request(ISSUER, { method: "PUT", body: issuerBody(form, current.version) });
        setShowErrors(false);
        notify({ kind: "完了", text: message("MSG-C14", { 対象: "発行元設定" }).text });
        await read(ISSUER_FIELDS);
      } catch (error) {
        failure.report(error);
      }
    });
  };

  const actions: Action[] = [];
  if (found) actions.push({ id: "save", kind: "primary", label: "発行元設定を保存", busy: act.busy, onClick: () => save(found) });
  actions.push({
    id: "menu",
    kind: "back",
    label: "メニューに戻る",
    onClick: () => navigate("/menu"),
    confirm: dirty ? { message: message("MSG-C12").text, confirmLabel: "捨てて戻る", cancelLabel: "戻らない" } : undefined,
  });

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  return (
    <MasterEntryPage
      title="請求書発行元設定"
      alerts={failure.notice(() => {
        failure.clear();
        void read();
      })}
      actions={actions}
      sections={
        found ? (
          <IssuerSections
            form={form}
            onChange={(patch) => setValues((now) => ({ ...now, form: { ...now.form, ...patch } }))}
            showErrors={showErrors}
            errors={failure.fields}
          />
        ) : (
          <TableSkeleton />
        )
      }
    />
  );
}
