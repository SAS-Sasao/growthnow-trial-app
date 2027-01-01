// マスタ一覧のタブが共有する形
import type { ReactNode } from "react";
import type { RemoteColumn } from "../../../../shared";
import type { SearchKeys } from "../../../../shared/parts/ActionBar";
import type { ReportOptions } from "../../../../shared/app/failure";

export interface TabView {
  search: ReactNode;
  list: ReactNode;
  /** 探す・条件を消すのキー */
  keys: SearchKeys;
}

export interface TabProps {
  /** ログインした人の役割コード */
  roles: readonly string[];
  /** 行を選んで開けるか（その画面を使える役割か） */
  canOpen: boolean;
  /** 読み込みの失敗 */
  onError: (error: unknown, on: ReportOptions["on"]) => void;
  /** 探し直すときに前の知らせを消す */
  onSearch: () => void;
}

export type Columns<Row> = (RemoteColumn<Row> & { sortable?: false })[];
