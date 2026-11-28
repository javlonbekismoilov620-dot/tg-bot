/**
 * Bitta qatorli ustunli grafik (sahifalar). Qoidalar: bitta rang (accent), ustun ≤ 24px,
 * yuqori uchi 4px yumaloq, asosi to‘g‘ri; ustunlar orasida 2px bo‘shliq; to‘r chiziqlari
 * sokin; bosilganda/hoverda qiymat ko‘rsatiladi; ekran o‘quvchilari uchun jadval bor.
 */
import { AnimatePresence, motion } from "framer-motion";
import { useLayoutEffect, useRef, useState } from "react";

import { formatNumber } from "../lib/format";
import { haptic } from "../lib/telegram";

const HEIGHT = 168;
const PAD_TOP = 22;
const PAD_BOTTOM = 22;
const PAD_LEFT = 30;
const MAX_BAR = 24;
const GAP = 2;
const RADIUS = 4;

function niceMax(value: number): number {
  if (value <= 5) return 5;
  const magnitude = 10 ** Math.floor(Math.log10(value));
  for (const step of [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10]) {
    if (step * magnitude >= value) return step * magnitude;
  }
  return 10 * magnitude;
}

/** Yuqori burchaklari yumaloq, pastki qismi to‘g‘ri ustun. */
function barPath(x: number, y: number, width: number, height: number): string {
  const r = Math.min(RADIUS, width / 2, height);
  return [
    `M${x},${y + height}`,
    `V${y + r}`,
    `Q${x},${y} ${x + r},${y}`,
    `H${x + width - r}`,
    `Q${x + width},${y} ${x + width},${y + r}`,
    `V${y + height}`,
    "Z",
  ].join(" ");
}

export function BarChart({
  values,
  ticks,
  titles,
  unit,
  title,
  totalLabel = "jami",
}: {
  values: readonly number[];
  /** O‘q ostidagi yozuv (bo‘sh satr — yozuv yo‘q). */
  ticks: readonly string[];
  /** Har bir ustun uchun to‘liq nom (tooltip va jadval). */
  titles: readonly string[];
  unit: string;
  title: string;
  totalLabel?: string;
}) {
  const ref = useRef<HTMLDivElement>(null);
  const [width, setWidth] = useState(320);
  const [active, setActive] = useState<number | null>(null);

  useLayoutEffect(() => {
    const element = ref.current;
    if (!element) return;
    const observer = new ResizeObserver(([entry]) => entry && setWidth(entry.contentRect.width));
    observer.observe(element);
    return () => observer.disconnect();
  }, []);

  const max = niceMax(Math.max(...values, 0));
  const plotWidth = Math.max(width - PAD_LEFT, 40);
  const plotHeight = HEIGHT - PAD_TOP - PAD_BOTTOM;
  const band = plotWidth / Math.max(values.length, 1);
  const barWidth = Math.max(Math.min(MAX_BAR, band - GAP), 2);
  const gridValues = [max / 2, max];
  const y = (value: number) => PAD_TOP + plotHeight - (value / max) * plotHeight;
  const total = values.reduce((sum, value) => sum + value, 0);

  const select = (index: number | null) => {
    if (index !== null && index !== active) haptic.select();
    setActive(index);
  };

  const activeValue = active !== null ? values[active] : undefined;

  return (
    <figure className="m-0">
      <figcaption className="mb-2 flex min-h-5 items-baseline justify-between gap-3 text-[13px]">
        <span className="font-semibold text-muted">{title}</span>
        {/* Tanlangan ustun qiymati — grafik ustida, hech qachon ekrandan chiqib ketmaydi. */}
        <AnimatePresence mode="wait">
          <motion.span
            key={active ?? "total"}
            initial={{ opacity: 0, y: 3 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0 }}
            transition={{ duration: 0.15 }}
            className="text-right whitespace-nowrap"
            aria-live="polite"
          >
            {active !== null && activeValue !== undefined ? (
              <>
                <span className="text-muted">{titles[active]}</span>{" "}
                <b className="tabular-nums">
                  {formatNumber(activeValue)} {unit}
                </b>
              </>
            ) : (
              <span className="text-muted tabular-nums">
                {totalLabel} {formatNumber(total)} {unit}
              </span>
            )}
          </motion.span>
        </AnimatePresence>
      </figcaption>
      <div ref={ref} className="relative" onPointerLeave={() => select(null)}>
        <svg
          width={width}
          height={HEIGHT}
          role="img"
          aria-label={`${title}: jami ${formatNumber(total)} ${unit}`}
          className="block overflow-visible"
        >
          {gridValues.map((value) => (
            <g key={value}>
              <line
                x1={PAD_LEFT}
                x2={width}
                y1={y(value)}
                y2={y(value)}
                stroke="var(--hairline)"
                strokeDasharray="3 4"
              />
              <text x={PAD_LEFT - 6} y={y(value) + 4} textAnchor="end" fontSize="10" fill="var(--muted)">
                {formatNumber(value)}
              </text>
            </g>
          ))}
          <line x1={PAD_LEFT} x2={width} y1={y(0)} y2={y(0)} stroke="var(--hairline)" />

          {values.map((value, index) => {
            const x = PAD_LEFT + band * index + (band - barWidth) / 2;
            const height = Math.max(y(0) - y(value), value > 0 ? 2 : 0);
            const dimmed = active !== null && active !== index;
            return (
              <g key={index}>
                {height > 0 && (
                  <motion.path
                    d={barPath(x, y(0) - height, barWidth, height)}
                    fill="var(--accent)"
                    initial={{ scaleY: 0 }}
                    animate={{ scaleY: 1, opacity: dimmed ? 0.4 : 1 }}
                    transition={{ duration: 0.6, delay: index * 0.015, ease: [0.22, 1, 0.36, 1] }}
                    style={{ transformBox: "fill-box", transformOrigin: "50% 100%" }}
                  />
                )}
                {ticks[index] && (
                  <text
                    x={PAD_LEFT + band * index + band / 2}
                    y={HEIGHT - 6}
                    textAnchor="middle"
                    fontSize="10"
                    fill="var(--muted)"
                    fontWeight={active === index ? 700 : 400}
                  >
                    {ticks[index]}
                  </text>
                )}
                {/* Bosish maydoni ustundan kattaroq — barmoq bilan oson tanlanadi. */}
                <rect
                  x={PAD_LEFT + band * index}
                  y={PAD_TOP - 10}
                  width={band}
                  height={plotHeight + 10}
                  fill="transparent"
                  tabIndex={0}
                  aria-label={`${titles[index]}: ${formatNumber(value)} ${unit}`}
                  onPointerEnter={(event) => event.pointerType === "mouse" && select(index)}
                  onPointerDown={() => select(active === index ? null : index)}
                  onFocus={() => select(index)}
                  onBlur={() => select(null)}
                  className="cursor-pointer outline-none"
                />
              </g>
            );
          })}
        </svg>

      </div>

      <table className="sr-only">
        <caption>{title}</caption>
        <tbody>
          {values.map((value, index) => (
            <tr key={index}>
              <th scope="row">{titles[index]}</th>
              <td>
                {value} {unit}
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}
