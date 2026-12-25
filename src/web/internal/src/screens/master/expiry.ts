// 販売許可の有効期限の注意（SC-06・21。60 日以内に切れるものと切れたもの。当日までは有効）
export const EXPIRY_DAYS = 60;

/** 今日から 60 日後の日（yyyy-mm-dd） */
export function expiryLimit(today: string): string {
  const day = new Date(`${today}T00:00:00Z`);
  day.setUTCDate(day.getUTCDate() + EXPIRY_DAYS);
  return day.toISOString().slice(0, 10);
}

export function expiryOf(validTo: string, today: string): "期限が近い" | "期限切れ" | undefined {
  if (validTo < today) return "期限切れ";
  return validTo <= expiryLimit(today) ? "期限が近い" : undefined;
}
