// PA-19 案内の区画。何が起きたか・次にすること・問合せの窓口の順
import { useId, type ReactNode } from "react";
import { Link } from "react-router";
import styles from "./GuidePanel.module.css";

export type GuideAction = { label: string } & (
  | { to: string; onClick?: undefined }
  | { to?: undefined; onClick: () => void }
);

export interface GuidePanelProps {
  title: string;
  /** 何が起きたか */
  what: ReactNode;
  /** 次にすること（箇条） */
  steps?: readonly string[];
  /** 次にすることの入口（戻る・ログイン・ヘルプ）。画面の帯に置くときは省く */
  actions?: readonly GuideAction[];
  contact?: ReactNode;
  /** 操作の結果の案内は読み上げに伝える */
  announce?: boolean;
}

export function GuidePanel({ title, what, steps, actions, contact, announce }: GuidePanelProps) {
  const id = useId();
  return (
    <section className={styles.panel} aria-labelledby={id} role={announce ? "status" : undefined}>
      <h2 className={styles.title} id={id}>
        {title}
      </h2>
      <div className={styles.block}>
        <h3>何が起きたか</h3>
        <div>{what}</div>
      </div>
      {steps && steps.length > 0 && (
        <div className={styles.block}>
          <h3>次にすること</h3>
          <ol className={styles.steps}>
            {steps.map((step) => (
              <li key={step}>{step}</li>
            ))}
          </ol>
        </div>
      )}
      {actions && (
        <div className={styles.actions}>
          {actions.map((a) =>
            a.to !== undefined ? (
              <Link key={a.label} className={styles.link} to={a.to}>
                {a.label}
              </Link>
            ) : (
              <button key={a.label} type="button" onClick={a.onClick}>
                {a.label}
              </button>
            ),
          )}
        </div>
      )}
      {contact && (
        <div className={styles.block}>
          <h3>問合せの窓口</h3>
          <div>{contact}</div>
        </div>
      )}
    </section>
  );
}
