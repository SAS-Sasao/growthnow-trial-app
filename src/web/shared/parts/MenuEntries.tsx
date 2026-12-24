// PT-09 の業務の入口。左のメニューと同じ区切りと順を、区切りごとの 1 行の表にする
import { Link } from "react-router";
import { useShell } from "./ShellProvider";
import styles from "./MenuEntries.module.css";

export function MenuEntries() {
  const { menu } = useShell();
  return (
    <div className={styles.frame}>
      <table className={styles.table}>
        <tbody>
          {menu.map((group) => (
            <tr key={group.label}>
              <th scope="row">{group.label}</th>
              <td>
                <div className={styles.entries}>
                  {group.items.map((entry) => (
                    <Link key={entry.label} to={entry.to}>
                      {entry.label}
                    </Link>
                  ))}
                </div>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
