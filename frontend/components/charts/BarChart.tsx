"use client";

import { useState } from "react";
import { cn } from "@/lib/utils";

export type Bar = {
  /** Axis label under the bar (may be empty to thin out labels). */
  label: string;
  value: number;
  /** Tooltip heading, e.g. the full date. */
  title: string;
};

/** A round axis maximum just above the largest value: 2, 4, 5, 10, 20, 25, 50... */
function niceMax(max: number) {
  if (max <= 2) return 2;
  if (max <= 4) return 4;
  const step = 10 ** Math.floor(Math.log10(max));
  for (const m of [1, 2, 2.5, 5, 10]) if (m * step >= max) return m * step;
  return 10 * step;
}

/**
 * Single-series bar chart: one colour (primary), thin bars with 4px rounded
 * tops on a zero baseline, recessive grid, a tooltip per bar on hover or
 * focus, and a visually hidden table for screen readers.
 */
export default function BarChart({
  data,
  unit,
  caption,
  height = 180,
  highlight,
}: {
  data: Bar[];
  /** Singular noun for the value, e.g. "consultation". */
  unit: string;
  caption: string;
  height?: number;
  /** Index of a bar to draw in full colour (e.g. today); others are softer. */
  highlight?: number;
}) {
  const [hover, setHover] = useState<number | null>(null);
  const max = niceMax(Math.max(0, ...data.map((d) => d.value)));
  const ticks = [max, max / 2, 0];
  const plural = (n: number) => `${n} ${unit}${n === 1 ? "" : "s"}`;

  return (
    <figure className="relative">
      <div className="flex gap-2">
        {/* Y axis labels */}
        <div className="relative w-6 shrink-0 text-right text-[10px] text-muted tabular-nums" style={{ height }}>
          {ticks.map((t) => (
            <span key={t} className="absolute right-0 -translate-y-1/2" style={{ top: `${(1 - t / max) * 100}%` }}>
              {Number.isInteger(t) ? t : t.toFixed(1)}
            </span>
          ))}
        </div>

        <div className="min-w-0 flex-1">
          <div className="relative" style={{ height }} onMouseLeave={() => setHover(null)}>
            {/* Grid */}
            {ticks.map((t) => (
              <div
                key={t}
                aria-hidden
                className={cn("absolute inset-x-0 border-t", t === 0 ? "border-line" : "border-dashed border-line/60")}
                style={{ top: `${(1 - t / max) * 100}%` }}
              />
            ))}

            {/* Bars: the whole column is the hit target, wider than the bar */}
            <div className="absolute inset-0 flex items-end gap-[2px]" aria-hidden>
              {data.map((d, i) => {
                const on = hover === i;
                const strong = highlight === undefined || highlight === i || on;
                return (
                  <div
                    key={i}
                    className="group relative flex h-full flex-1 items-end justify-center"
                    onMouseEnter={() => setHover(i)}
                  >
                    {on && <div className="absolute inset-y-0 w-full rounded-md bg-primary/6" />}
                    <div
                      className={cn(
                        "relative w-full max-w-[22px] rounded-t-[4px] transition-[height,background-color] duration-500",
                        strong ? "bg-primary" : "bg-primary/45",
                        d.value === 0 && "bg-line/70",
                      )}
                      style={{ height: d.value === 0 ? 2 : `${(d.value / max) * 100}%` }}
                    />
                  </div>
                );
              })}
            </div>

            {hover !== null && data[hover] && (
              <div
                role="tooltip"
                className={cn(
                  "glass-strong pointer-events-none absolute z-10 -translate-y-full rounded-xl px-3 py-2 text-xs whitespace-nowrap",
                  // Keep the tooltip inside the card at both ends.
                  hover < 2 ? "-translate-x-3" : hover > data.length - 3 ? "-translate-x-[calc(100%-12px)]" : "-translate-x-1/2",
                )}
                style={{
                  left: `${((hover + 0.5) / data.length) * 100}%`,
                  top: `calc(${(1 - data[hover].value / max) * 100}% - 8px)`,
                }}
              >
                <p className="text-muted">{data[hover].title}</p>
                <p className="font-semibold text-ink">{plural(data[hover].value)}</p>
              </div>
            )}
          </div>

          {/* X axis labels */}
          <div className="mt-2 flex gap-[2px] text-[10px] text-muted" aria-hidden>
            {data.map((d, i) => (
              <span key={i} className="flex-1 text-center whitespace-nowrap">
                {d.label}
              </span>
            ))}
          </div>
        </div>
      </div>

      <table className="sr-only">
        <caption>{caption}</caption>
        <tbody>
          {data.map((d, i) => (
            <tr key={i}>
              <th scope="row">{d.title}</th>
              <td>{plural(d.value)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </figure>
  );
}
