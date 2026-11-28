import { T } from "../texts";
import { formatNumber } from "./format";

/** “Haftasiga 100 sahifa”, “Yiliga 12 ta kitob” — bot bilan bir xil. */
export function goalText(period: string, unit: string, target: number): string {
  const prefix = T.goals.prefix[period] ?? "";
  const n = formatNumber(target);
  return unit === "books" ? `${prefix} ${n} ta kitob` : `${prefix} ${n} sahifa`;
}
