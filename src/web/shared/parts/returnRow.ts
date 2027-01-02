// 行を開いて別の画面へ移る一覧に、戻ったときに選ぶ行。覚えるのは画面を移る間だけ（DC-255・DC-258）
import { useRetainedState } from "./retained";

/** 行を開く一覧の名前。一覧（DataTable の returnKey）と、そこから開く登録の画面が同じ名前を使う */
export const RETURN_KEYS = {
  institutions: "master-institutions",
  billing: "master-billing",
  products: "master-products",
  contracts: "master-contract-prices",
} as const;

/** [選ぶ行, 覚える, 忘れる]。登録の画面は、新しく登録できたときに登録した行を覚える */
export const useReturnRow = (returnKey: string | undefined) =>
  useRetainedState<string | null>(`${returnKey}-opened`, null);
