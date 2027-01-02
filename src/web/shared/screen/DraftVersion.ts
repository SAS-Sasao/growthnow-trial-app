// 直しかけの欄を保存するときに送る版（MD-31。PA-27・DC-253）。ほかの人の直しと重なった欄は、直し始めたときの版を持ち続ける

/** サーバーの版。まだ登録が無ければ無い */
export type Version = number | null | undefined;

/** 欄ごとに持ち続ける版 */
export type Held = Readonly<Record<string, Version>>;

const comparable = (value: unknown) => JSON.stringify(Array.isArray(value) ? [...value].sort() : value);

/** 2 つの値が同じか。並び（役割など）は順を問わない */
export const same = (a: unknown, b: unknown) => comparable(a) === comparable(b);

interface Draft {
  form: object;
  saved: object;
}

const at = (values: object, key: string) => (values as Record<string, unknown>)[key];

/** form は読み直した値（loaded）に直しかけを載せた後、saved と version は読み直す前の物 */
export const hold = ({
  form,
  saved,
  loaded,
  held,
  version,
}: Draft & { loaded: object; held: Held; version: Version }): Held =>
  Object.fromEntries(
    Object.keys(loaded)
      .filter((key) => !same(at(form, key), at(loaded, key)) && (key in held || !same(at(saved, key), at(loaded, key))))
      .map((key) => [key, key in held ? held[key] : version]),
  );

/** 欄を離れたとき。ほかの人の値に合わせた欄は、重なりが無くなったので前の版を手放す */
export const release = ({ form, saved, held }: Draft & { held: Held }): Held =>
  Object.fromEntries(Object.entries(held).filter(([key]) => !same(at(form, key), at(saved, key))));

/** keys を保存するときに送る版。version は今の版 */
export function versionOf({
  form,
  saved,
  held,
  version,
  keys,
}: Draft & { held: Held; version: Version; keys: readonly string[] }): Version {
  const overlapped = keys.find((key) => key in held && !same(at(form, key), at(saved, key)));
  return overlapped === undefined ? version : held[overlapped];
}
