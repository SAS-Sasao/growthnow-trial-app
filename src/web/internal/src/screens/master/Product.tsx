// SC-07 商品マスタ登録。?code= があればその商品を直し、無ければ新しく登録する
import { useState } from "react";
import { useNavigate, useSearchParams } from "react-router";
import { MasterEntryPage, TableSkeleton, message, type Action } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { useDirty } from "../../../../shared/app/dirty";
import { backAction } from "../../../../shared/app/discard";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import type { ScreenText } from "../../../../shared/app/failure";
import { screenPath } from "../../../../shared/app/paths";
import { useCodes } from "./masterCodes";
import { useDraft } from "./masterDraft";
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
} from "./productForm";
import { useRecord } from "./useRecord";

type Part = "product" | "price";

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

function ProductEntry({ code }: { code: string }) {
  const navigate = useNavigate();
  const record = useRecord<ProductDetail>(code ? pathOf(code) : "");
  const detail = record.data;
  const deviceClasses = useCodes("device-classes");
  const taxCategories = useCodes("tax-categories");
  const product = useDraft(detail ? productFormOf(detail) : EMPTY_PRODUCT);
  const price = useDraft(EMPTY_PRICE);
  const [showErrors, setShowErrors] = useState<Part | null>(null);
  const { form } = product;
  const dirty = product.dirty || price.dirty;
  const isNew = code === "";
  useDirty(dirty);

  /** 画面の確認で誤りがあれば送らない */
  const operate = (part: Part, valid: boolean, call: () => Promise<unknown>, done: string, after: () => void) => {
    if (!valid) {
      setShowErrors(part);
      record.failure.invalid();
      return;
    }
    record.operate(
      part,
      async () => {
        await call();
        return done;
      },
      part === "product" ? PRODUCT_TEXTS : PRICE_TEXTS,
      () => {
        setShowErrors(null);
        after();
      },
    );
  };

  const create = () =>
    operate(
      "product",
      productValid(form),
      () => request(PRODUCTS, { method: "POST", body: productCreateBody(form) }),
      message("MSG-C13", { 対象: "商品" }).text,
      () => navigate(`${screenPath("SC-07")}?code=${encodeURIComponent(form.productCode)}`, { replace: true }),
    );

  const update = (current: ProductDetail) =>
    operate(
      "product",
      productValid(form),
      () => request(pathOf(code), { method: "PUT", body: productUpdateBody(form, current.version) }),
      message("MSG-C14", { 対象: "商品" }).text,
      () => product.settle(PRODUCT_FIELDS),
    );

  const addPrice = () =>
    operate(
      "price",
      priceValid(price.form),
      () => request(`${pathOf(code)}/standard-prices`, { method: "POST", body: priceBody(price.form) }),
      message("MSG-C13", { 対象: "標準単価" }).text,
      price.reset,
    );

  const { busy } = record;
  const actions: Action[] = [];
  if (isNew) actions.push({ id: "create", kind: "primary", label: "商品を登録", onClick: create, busy });
  else if (detail) {
    actions.push(
      { id: "change", kind: "normal", label: "商品を変更", onClick: () => update(detail), busy },
      { id: "price", kind: "normal", label: "標準単価を足す", onClick: addPrice, busy },
    );
  }
  actions.push(backAction("一覧へ戻る", dirty, () => navigate(screenPath("SC-21"))));

  if (record.failure.guide) return <ErrorGuide kind={record.failure.guide} />;

  return (
    <MasterEntryPage
      title="商品マスタ登録"
      number={detail ? { label: "商品コード", value: `${detail.product_code}　${detail.product_name}` } : undefined}
      alerts={record.failure.notice(() => {
        record.failure.clear();
        void record.reload();
      })}
      actions={actions}
      sections={
        record.loading ? (
          <TableSkeleton />
        ) : (
          <>
            <ProductSections
              isNew={isNew}
              form={form}
              onChange={product.set}
              deviceClasses={deviceClasses}
              taxCategories={taxCategories}
              showErrors={showErrors === "product"}
              errors={record.errorsOf("product")}
            />
            {detail && (
              <PriceSection
                rows={detail.standard_prices ?? []}
                form={price.form}
                onChange={price.set}
                showErrors={showErrors === "price"}
                errors={record.errorsOf("price")}
              />
            )}
          </>
        )
      }
    />
  );
}
