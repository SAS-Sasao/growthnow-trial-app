// PA-11 読み込み中。表の形の骨組みと、時間のかかる処理の進み具合
import styles from "./Loading.module.css";

export function TableSkeleton({
  rows = 8,
  columns = 5,
  label = "読み込み中",
}: {
  rows?: number;
  columns?: number;
  label?: string;
}) {
  return (
    <div data-testid="skeleton" aria-busy="true">
      <span className="ui-visually-hidden" role="status">
        {label}
      </span>
      <div className={styles.table} aria-hidden="true">
        {Array.from({ length: rows + 1 }, (_, row) => (
          <div key={row} className={styles.row}>
            {Array.from({ length: columns }, (_, column) => (
              <span key={column} className={styles.cell} />
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}

export interface ProgressProps {
  /** 何をしているか（一覧を出しています） */
  label: string;
  /** 省くと、終わりの分からない進み方にする */
  value?: number;
  max?: number;
  onCancel?: () => void;
  cancelLabel?: string;
}

export function Progress({ label, value, max = 100, onCancel, cancelLabel = "出力を中止" }: ProgressProps) {
  return (
    <div className={styles.progress}>
      <span role="status">{label}</span>
      <progress className={styles.meter} aria-label={label} value={value} max={max} />
      {onCancel && (
        <button type="button" onClick={onCancel}>
          {cancelLabel}
        </button>
      )}
    </div>
  );
}
