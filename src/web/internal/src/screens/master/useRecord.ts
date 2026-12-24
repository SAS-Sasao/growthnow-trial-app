// 登録の画面が開いている 1 件の読み込みと、1 回ずつの操作（SC-06・29）
import { useEffect, useRef, useState } from "react";
import { useSubmitOnce } from "../../../../shared";
import { ApiError, request } from "../../../../shared/app/api";
import { useFailure, type ScreenText } from "../../../../shared/app/failure";
import { useNotify } from "../../../../shared/app/notify";

export type OperationTexts = Readonly<Record<string, ScreenText>> | ((error: ApiError) => Readonly<Record<string, ScreenText>>);

/** url が空なら新しい登録で、何も読まない */
export function useRecord<T>(url: string) {
  const failure = useFailure();
  const notify = useNotify();
  const [data, setData] = useState<T | null>(null);
  const [failedBlock, setFailedBlock] = useState("");
  const started = useRef(false);
  const act = useSubmitOnce((run: () => Promise<void>) => run());

  const reload = async () => {
    if (!url) return;
    try {
      setData(await request<T>(url));
    } catch (error) {
      failure.report(error, { load: true });
    }
  };

  useEffect(() => {
    if (started.current) return;
    started.current = true;
    void reload();
    // 画面を開いたときの 1 回だけ
  }, []);

  const operate = (block: string, run: () => Promise<string>, texts: OperationTexts = {}, after?: () => void) =>
    void act.submit(async () => {
      failure.clear();
      setFailedBlock("");
      try {
        const done = await run();
        notify({ kind: "完了", text: done });
        after?.();
        await reload();
      } catch (error) {
        setFailedBlock(block);
        const found = typeof texts !== "function" ? texts : error instanceof ApiError ? texts(error) : {};
        failure.report(error, { texts: found });
      }
    });

  return {
    data,
    loading: url !== "" && data === null,
    failure,
    busy: act.busy,
    operate,
    errorsOf: (block: string) => (block === failedBlock ? failure.fields : {}),
    reload,
  };
}
