// 本人の入力のまとまり・区切り・読むための文・文言の知らせの件数の見本。値はすべて架空
import { useState } from "react";
import { EntryForm } from "../../parts/EntryForm";
import { PasswordField, SelectField, TextField } from "../../parts/Fields";
import { NoticeCounts } from "../../parts/NoticeCounts";
import { SearchPanel } from "../../parts/SearchPanel";
import { Section } from "../../parts/Section";
import { TextBlock } from "../../parts/TextBlock";

export function EntryFormSample() {
  const [loginId, setLoginId] = useState("");
  const [password, setPassword] = useState("");
  const [sent, setSent] = useState(0);
  return (
    <>
      <p>欄で Enter を押すと主の操作が動きます。押した回数: {sent}</p>
      <EntryForm
        label="ボタンを中に持つ形"
        heading={
          <>
            <strong>販売管理</strong>（社内向け）
          </>
        }
        onSubmit={() => setSent(sent + 1)}
        actions={
          <button type="submit" data-variant="primary">
            ログイン
          </button>
        }
        note="利用時間の案内をここに出します。"
      >
        <TextField label="ログイン ID" value={loginId} onChange={setLoginId} required code />
        <PasswordField
          label="パスワード"
          value={password}
          onChange={setPassword}
          required
          autoComplete="current-password"
        />
      </EntryForm>
      <EntryForm label="ボタンを操作の帯に置く形" onSubmit={() => setSent(sent + 1)}>
        <PasswordField
          label="今のパスワード"
          value={password}
          onChange={setPassword}
          error="今のパスワードが違います。"
          autoComplete="current-password"
        />
      </EntryForm>
    </>
  );
}

export function SectionSample() {
  return (
    <>
      <Section title="利用者">
        <p>区画の中身を並べます。</p>
      </Section>
      <Section title="役割">
        <p>区切りが続くときは、間を空けます。</p>
      </Section>
    </>
  );
}

export function TextBlockSample() {
  const [screen, setScreen] = useState("a");
  return (
    <TextBlock
      title="受注登録の使い方"
      text={"医療機関を選び、明細を入れて登録します。\n登録の後は受注照会で確かめます。"}
      link={{ to: "/catalog", label: "受注登録の画面を開く" }}
    >
      <SelectField
        label="画面の一覧"
        value={screen}
        onChange={setScreen}
        options={[
          { value: "a", label: "受注登録" },
          { value: "b", label: "受注照会" },
        ]}
      />
    </TextBlock>
  );
}

/** PA-03 の、一覧でないものを出す形（言葉を替え、「条件を消す」を出さない） */
export function SearchLabelSample() {
  const [year, setYear] = useState("2027");
  const [shown, setShown] = useState(0);
  return (
    <>
      <p>出した回数: {shown}</p>
      <SearchPanel searchLabel="暦を出す" onSearch={() => setShown(shown + 1)}>
        <TextField label="年" value={year} onChange={setYear} required code />
      </SearchPanel>
    </>
  );
}

/** PA-17 の、画面の文言をそのまま出す形 */
export function NoticeTextSample() {
  return (
    <NoticeCounts
      items={[
        {
          label: "承認待ちの保留の受注",
          count: 3,
          to: "/catalog",
          kind: "注意",
          text: "承認待ちの保留の受注が 3 件あります",
        },
        { label: "取り込めなかった注文", count: 0, to: "/catalog", kind: "注意", text: "0 件は出しません" },
      ]}
    />
  );
}
