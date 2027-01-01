// PA-03 閉じている「ほかの条件」に入っている数（MD-31）。範囲は {from, to} の 1 つの値なので 1 つと数える
type Values = Readonly<Record<string, unknown>>;

const plain = (value: unknown) => JSON.stringify(Array.isArray(value) ? [...value].sort() : value);

export function hidden_count(values: Values, defaults: Values): number {
  return Object.keys(defaults).filter((name) => plain(values[name]) !== plain(defaults[name])).length;
}
