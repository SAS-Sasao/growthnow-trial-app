// SC-07 商品マスタ登録。?code= があればその商品を直し、無ければ新しく登録する
import { useEffect, useRef, useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { MasterEntryPage, TableSkeleton, message, useSubmitOnce, type Action } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { useDirty } from "../../../../shared/app/dirty";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import { useFailure, type ScreenText } from "../../../../shared/app/failure";
import { useNotify } from "../../../../shared/app/notify";
import { changed, keepEdits } from "./edits";
import { useCodes } from "./masterCodes";
import { PriceSection, ProductSections } from "./ProductSections";
import {
  EMPTY_PRICE,
  EMPTY_PRODUCT,
  PRODUCT_FIELDS,
  priceBody,
  priceValid,
  productCreateBody,
  productFormOf,
  productUpdateBody,
  productValid,
  type ProductDetail,
  type ProductForm,
} from "./productForm";

const PRODUCTS = "/api/internal/products";
const pathOf = (code: string) => `${PRODUCTS}/${encodeURIComponent(code)}`;

const PRODUCT_TEXTS: Readonly<Record<string, ScreenText>> = {
  GTIN_REQUIRED: {
    kind: "エラー",
    text: "高度管理医療機器は GS1 バーコード番号が無いと登録できません。GS1 バーコード番号を入れてください",
  },
  DUPLICATE_KEY: message("MSG-C16", { 対象: "商品コードか GS1 バーコード番号" }),
  MASTER_NOT_FOUND: message("MSG-C22", { 対象: "医療機器分類か税区分" }),
};

const PRICE_TEXTS: Readonly<Record<string, ScreenText>> = {
  PRICE_PERIOD_OVERLAP: {
    kind: "エラー",
    text: "同じ期間に始まる単価がもうあります。適用開始日を、その単価より後の日にしてください",
  },
};

export function ProductScreen() {
  const [params] = useSearchParams();
  const code = params.get("code") ?? "";
  return <ProductEntry key={code} code={code} />;
}

/** 読んだ商品と、区画に入れている値・読んだ値・標準単価の入力 */
function useProduct(code: string, onError: (error: unknown) => void) {
  const [detail, setDetail] = useState<ProductDetail | null>(null);
  const [{ form, saved }, setValues] = useState({ form: EMPTY_PRODUCT, saved: EMPTY_PRODUCT });
  const [price, setPrice] = useState(EMPTY_PRICE);
  const started = useRef(false);

  /** 読み直す。sent のほかの入れかけは残す */
  const read = async (sent: readonly (keyof ProductForm)[] = []) => {
    try {
      const found = await request<ProductDetail>(pathOf(code));
      const loaded = productFormOf(found);
      setDetail(found);
      setValues((now) => ({ form: keepEdits(now.form, now.saved, loaded, sent), saved: loaded }));
    } catch (error) {
      onError(error);
    }
  };

  useEffect(() => {
    if (code === "" || started.current) return;
    started.current = true;
    void read();
    // 画面を開いたときの 1 回だけ
  }, []);

  return {
    detail,
    form,
    price,
    dirty: changed(form, saved) || changed(price, EMPTY_PRICE),
    read,
    change: (patch: Partial<ProductForm>) => setValues((now) => ({ ...now, form: { ...now.form, ...patch } })),
    setPrice,
  };
}

function ProductEntry({ code }: { code: string }) {
  const navigate = useNavigate();
  const notify = useNotify();
  const failure = useFailure();
  const load = (error: unknown) => failure.report(error, { load: true });
  const deviceClasses = useCodes("device-classes");
  const taxCategories = useCodes("tax-categories");
  const { detail, form, price, dirty, read, change, setPrice } = useProduct(code, load);
  const [showErrors, setShowErrors] = useState<"product" | "price" | null>(null);
  const act = useSubmitOnce((run: () => Promise<void>) => run());
  const isNew = code === "";
  useDirty(dirty);

  /** 画面の確認で誤りがあれば送らない。できたら知らせて after を呼ぶ */
  const operate = (
    part: "product" | "price",
    valid: boolean,
    call: () => Promise<unknown>,
    done: string,
    after: () => Promise<void> | void,
  ) => {
    if (!valid) {
      setShowErrors(part);
      failure.invalid();
      return;
    }
    void act.submit(async () => {
      failure.clear();
      try {
        await call();
        setShowErrors(null);
        notify({ kind: "完了", text: done });
        await after();
      } catch (error) {
        failure.report(error, { texts: part === "product" ? PRODUCT_TEXTS : PRICE_TEXTS });
      }
    });
  };

  const create = () =>
    operate(
      "product",
      productValid(form),
      () => request(PRODUCTS, { method: "POST", body: productCreateBody(form) }),
      message("MSG-C13", { 対象: "商品" }).text,
      () => navigate(`/sc-07?code=${encodeURIComponent(form.productCode)}`, { replace: true }),
    );

  const update = (current: ProductDetail) =>
    operate(
      "product",
      productValid(form),
      () => request(pathOf(code), { method: "PUT", body: productUpdateBody(form, current.version) }),
      message("MSG-C14", { 対象: "商品" }).text,
      () => read(PRODUCT_FIELDS),
    );

  const addPrice = () =>
    operate(
      "price",
      priceValid(price),
      () => request(`${pathOf(code)}/standard-prices`, { method: "POST", body: priceBody(price) }),
      message("MSG-C13", { 対象: "標準単価" }).text,
      async () => {
        setPrice(EMPTY_PRICE);
        await read();
      },
    );

  const actions: Action[] = [];
  if (isNew) actions.push({ id: "create", kind: "primary", label: "商品を登録", onClick: create, busy: act.busy });
  else if (detail) {
    actions.push(
      { id: "change", kind: "normal", label: "商品を変更", onClick: () => update(detail), busy: act.busy },
      { id: "price", kind: "normal", label: "標準単価を足す", onClick: addPrice, busy: act.busy },
    );
  }
  actions.push({
    id: "list",
    kind: "back",
    label: "一覧へ戻る",
    onClick: () => navigate("/sc-21"),
    confirm: dirty ? { message: message("MSG-C12").text, confirmLabel: "捨てて戻る", cancelLabel: "戻らない" } : undefined,
  });

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  return (
    <MasterEntryPage
      title="商品マスタ登録"
      number={detail ? { label: "商品コード", value: `${detail.product_code}　${detail.product_name}` } : undefined}
      alerts={failure.notice(() => void read())}
      actions={actions}
      sections={
        !isNew && !detail ? (
          <TableSkeleton />
        ) : (
          <>
            <ProductSections
              isNew={isNew}
              form={form}
              onChange={change}
              deviceClasses={deviceClasses}
              taxCategories={taxCategories}
              showErrors={showErrors === "product"}
              errors={failure.fields}
            />
            {detail && (
              <PriceSection
                rows={detail.standard_prices ?? []}
                form={price}
                onChange={(patch) => setPrice((now) => ({ ...now, ...patch }))}
                showErrors={showErrors === "price"}
                errors={failure.fields}
              />
            )}
          </>
        )
      }
    />
  );
}
