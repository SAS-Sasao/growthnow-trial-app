// マスタ一覧のタブが共有する形
import type { ReactNode } from "react";
import type { RemoteColumn } from "../../../../shared";

export const PAGE_SIZE = 50;

export interface TabView {
  search: ReactNode;
  list: ReactNode;
}

export interface TabProps {
  /** 選んでいるタブか。開くまで探さない */
  active: boolean;
  /** ログインした人の役割コード */
  roles: readonly string[];
  /** 行を選んで開けるか（その画面を使える役割か） */
  canOpen: boolean;
  /** 読み込みの失敗 */
  onError: (error: unknown) => void;
  /** 探し直すときに前の知らせを消す */
  onSearch: () => void;
}

export type Columns<Row> = (RemoteColumn<Row> & { sortable?: false })[];
