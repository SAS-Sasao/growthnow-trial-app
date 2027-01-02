// SC-07 商品マスタ登録。?code= があればその商品を直し、無ければ新しく登録する
import { useEffect, useId, useState } from "react";
import { useLocation, useNavigate, useSearchParams } from "react-router";
import { EntrySheet, FieldRound, MasterEntryPage, SectionTabs, TabPanel, TableSkeleton, message, type Action, type SectionTabsProps } from "../../../../shared";
import { request } from "../../../../shared/app/api";
import { useDirty } from "../../../../shared/app/dirty";
import { backAction } from "../../../../shared/app/discard";
import { ErrorGuide } from "../../../../shared/app/ErrorGuide";
import type { ScreenText } from "../../../../shared/app/failure";
import { useUnchanged } from "../../../../shared/app/unchanged";
import { screenPath } from "../../../../shared/app/paths";
import { arrive } from "../../../../shared/parts/returning";
import { RETURN_KEYS, useReturnRow } from "../../../../shared/parts/returnRow";
import { primaryOf } from "../../../../shared/screen/KeyBar";
import { saved } from "../../../../shared/screen/SectionTabs";
import { useCodes } from "./masterCodes";
import { useDraft } from "./masterDraft";
import { PriceSection, ProductSections } from "./ProductSections";
import {
  EMPTY_PRICE,
  EMPTY_PRODUCT,
  PRICE_API_NAMES,
  PRODUCT_API_NAMES,
  PRODUCT_FIELDS,
  priceBody,
  priceWrong,
  productCreateBody,
  productFormOf,
  productUpdateBody,
  productWrong,
  type PriceForm,
  type ProductDetail,
  type ProductForm,
} from "./productForm";
import { useRecord, type Done } from "./useRecord";

const PRODUCT_TAB = "商品";
const PRICE_TAB = "標準単価の履歴";
const TABS = [PRODUCT_TAB, PRICE_TAB] as const;
type Tab = (typeof TABS)[number];

const PRODUCTS = "/api/internal/products";
const pathOf = (code: string) => `${PRODUCTS}/${encodeURIComponent(code)}`;

const PRODUCT_TEXTS: Readonly<Record<string, ScreenText>> = {
  GTIN_REQUIRED: {
    kind: "エラー",
    text: "高度管理医療機器は GS1 バーコード番号が無いと登録できません。GS1 バーコード番号を入れてください",
    field: "gtin",
  },
  DUPLICATE_KEY: message("MSG-C16", { 対象: "商品コードか GS1 バーコード番号" }),
  MASTER_NOT_FOUND: message("MSG-C22", { 対象: "医療機器分類か税区分" }),
};

const PRICE_TEXTS: Readonly<Record<string, ScreenText>> = {
  PRICE_PERIOD_OVERLAP: {
    kind: "エラー",
    text: "同じ期間に始まる単価がもうあります。適用開始日を、その単価より後の日にしてください",
    field: "valid_from",
  },
};

export function ProductScreen() {
  const [params] = useSearchParams();
  const code = params.get("code") ?? "";
  return <ProductEntry key={code} code={code} />;
}

function ProductEntry({ code }: { code: string }) {
  const navigate = useNavigate();
  const [, setReturnRow] = useReturnRow(RETURN_KEYS.products);
  const location = useLocation();
  const record = useRecord<ProductDetail>(code ? pathOf(code) : "");
  const { data: detail, failure, busy } = record;
  const deviceClasses = useCodes("device-classes");
  const taxCategories = useCodes("tax-categories");
  const product = useDraft(detail ? productFormOf(detail) : EMPTY_PRODUCT, detail?.version);
  const price = useDraft(EMPTY_PRICE, undefined);
  const tabsId = useId();
  const [tab, setTab] = useState<Tab>(PRODUCT_TAB);
  /** 画面の確認で誤りがあった操作のタブ */
  const [checkedTab, setCheckedTab] = useState<Tab | null>(null);
  const drafts = { [PRODUCT_TAB]: product, [PRICE_TAB]: price };
  const edited = TABS.filter((name) => drafts[name].dirty);
  const dirty = edited.length > 0;
  const isNew = code === "";
  useDirty(dirty);
  const unchanged = useUnchanged(edited.join(), tab, busy);

  // 登録の後に変更で開き直したとき。押したボタンは作り直されて無いので、最初の欄へ移る
  const reopened = (location.state as { registered?: boolean } | null)?.registered === true;
  const opened = detail !== null;
  useEffect(() => {
    if (reopened && opened) arrive(null);
  }, [reopened, opened]);

  const errorsOf = { [PRODUCT_TAB]: record.errorsOf(PRODUCT_TAB), [PRICE_TAB]: record.errorsOf(PRICE_TAB) };
  const wrongOf = { [PRODUCT_TAB]: productWrong(product.form), [PRICE_TAB]: priceWrong(price.form) };
  /** タブに出す誤りの数。画面の確認の分と、サーバーが返した分 */
  const countOf = (name: Tab) =>
    new Set([...(checkedTab === name ? wrongOf[name] : []), ...Object.keys(errorsOf[name])]).size;

  /** 画面の確認で誤りがあれば送らない */
  const operate = (action: string, name: Tab, call: () => Promise<unknown>, done: Done, after: () => void) => {
    if (wrongOf[name].length > 0) {
      setCheckedTab(name);
      record.invalid(action);
      return;
    }
    record.operate(
      action,
      async () => {
        await call();
        return done;
      },
      name === PRODUCT_TAB ? PRODUCT_TEXTS : PRICE_TEXTS,
      () => {
        setCheckedTab(null);
        after();
      },
    );
  };

  const target = `${product.form.productCode}・${product.form.productName}`;

  const create = () =>
    operate(
      "商品を登録",
      PRODUCT_TAB,
      () => request(PRODUCTS, { method: "POST", body: productCreateBody(product.form) }),
      {
        text: message("MSG-C13", { 対象: "商品" }).text,
        target,
        onClose: () =>
          navigate(`${screenPath("SC-07")}?code=${encodeURIComponent(product.form.productCode)}`, {
            replace: true,
            state: { registered: true },
          }),
      },
      () => {
        product.settle(PRODUCT_FIELDS);
        setReturnRow(product.form.productCode);
      },
    );

  const update = () => {
    if (wrongOf[PRODUCT_TAB].length === 0 && !product.dirty) return unchanged.tell();
    operate(
      "商品を変更",
      PRODUCT_TAB,
      () => request(pathOf(code), { method: "PUT", body: productUpdateBody(product.form, product.versionOf(PRODUCT_FIELDS)) }),
      { text: message("MSG-C14", { 対象: "商品" }).text, target },
      () => product.settle(PRODUCT_FIELDS),
    );
  };

  const addPrice = () =>
    operate(
      "標準単価を足す",
      PRICE_TAB,
      () => request(`${pathOf(code)}/standard-prices`, { method: "POST", body: priceBody(price.form) }),
      { text: message("MSG-C13", { 対象: "標準単価" }).text, target },
      price.reset,
    );

  /** 読み直すと、失敗した操作が保存するタブだけを最新の中身に替える */
  const reload = () => {
    const { refresh } = saved({ dirty: edited, action: record.failed, result: "reload" });
    record.reload(() => {
      setCheckedTab(null);
      for (const name of TABS) if (refresh.includes(name)) drafts[name].reset();
    });
  };

  const actions: Action[] = [];
  const primary = record.loading ? null : primaryOf({ screen: "SC-07", selected: detail?.sales_status ?? null, tab });
  if (primary === "商品を登録") {
    actions.push({ id: "create", kind: "primary", label: primary, short: "登録", onClick: create, busy });
  } else if (primary === "商品を変更" && detail) {
    actions.push({ id: "change", kind: "primary", label: primary, short: "変更", onClick: update, busy });
  } else if (primary === "標準単価を足す" && detail) {
    actions.push({
      id: "price",
      kind: "primary",
      label: primary,
      short: "足す",
      onClick: addPrice,
      busy,
      // 誤りがあるときは、聞く前に誤りを知らせる
      confirm:
        wrongOf[PRICE_TAB].length > 0
          ? undefined
          : {
              message: "標準単価を足します。足した標準単価は直せません。足しますか",
              target,
              confirmLabel: "はい（足す）",
              cancelLabel: "いいえ（足さない）",
            },
    });
  }
  actions.push(backAction("一覧へ戻る", edited, () => navigate(screenPath("SC-21"))));

  if (failure.guide) return <ErrorGuide kind={failure.guide} />;

  const sectionTabs: SectionTabsProps = {
    id: tabsId,
    label: "商品の区画",
    current: tab,
    onSelect: (name) => setTab(name as Tab),
    tabs: [
      { name: PRODUCT_TAB, input: product.dirty, errors: countOf(PRODUCT_TAB), disabled: record.loading },
      { name: PRICE_TAB, input: price.dirty, errors: countOf(PRICE_TAB), disabled: record.loading || isNew },
    ],
  };

  return (
    <MasterEntryPage
      title="商品マスタ登録"
      sectionTabs={sectionTabs}
      actions={actions}
      notice={unchanged.notice}
      sections={
        record.loading ? (
          <TableSkeleton />
        ) : (
          <EntrySheet
            no={isNew ? "新規" : detail?.product_code}
            title={detail?.product_name ?? "商品"}
            onReload={failure.stale ? reload : undefined}
          >
            <SectionTabs {...sectionTabs} />
            <TabPanel tabs={tabsId} name={PRODUCT_TAB} current={tab}>
              <ProductSections
                isNew={isNew}
                form={product.form}
                onChange={(patch) => {
                  record.fix(PRODUCT_TAB, (Object.keys(patch) as (keyof ProductForm)[]).map((name) => PRODUCT_API_NAMES[name]));
                  product.set(patch);
                }}
                deviceClasses={deviceClasses}
                taxCategories={taxCategories}
                showErrors={checkedTab === PRODUCT_TAB}
                errors={errorsOf[PRODUCT_TAB]}
              />
            </TabPanel>
            <TabPanel tabs={tabsId} name={PRICE_TAB} current={tab}>
              {detail && (
                <FieldRound value={price.round}>
                  <PriceSection
                    rows={detail.standard_prices ?? []}
                    form={price.form}
                    onChange={(patch) => {
                      record.fix(PRICE_TAB, (Object.keys(patch) as (keyof PriceForm)[]).map((name) => PRICE_API_NAMES[name]));
                      price.set(patch);
                    }}
                    showErrors={checkedTab === PRICE_TAB}
                    errors={errorsOf[PRICE_TAB]}
                  />
                </FieldRound>
              )}
            </TabPanel>
          </EntrySheet>
        )
      }
    />
  );
}
