import type { LucideIcon } from "lucide-react";
import { ArrowDownRight, ArrowUpRight } from "lucide-react";
import { cn } from "@/lib/utils";

/** One headline number on a glass tile, with an optional change chip. */
export default function StatTile({
  label,
  value,
  note,
  icon: Icon,
  delta,
  deltaLabel,
}: {
  label: string;
  value: string | number;
  note?: string;
  icon: LucideIcon;
  /** Change against a previous period; the chip is hidden when undefined. */
  delta?: number;
  deltaLabel?: string;
}) {
  const up = (delta ?? 0) >= 0;
  return (
    <div className="glass group relative overflow-hidden rounded-3xl p-5 transition-transform duration-300 hover:-translate-y-0.5">
      <div
        aria-hidden
        className="absolute -top-10 -right-10 size-28 rounded-full bg-sky-soft/50 blur-2xl transition-opacity group-hover:opacity-90"
      />
      <div className="relative flex items-start justify-between gap-3">
        <p className="text-sm font-medium text-slate">{label}</p>
        <span className="flex size-10 shrink-0 items-center justify-center rounded-2xl bg-gradient-to-br from-primary to-sky-ink text-white shadow-[0_8px_18px_-8px_rgb(62_142_222/0.9)]">
          <Icon className="size-[18px]" />
        </span>
      </div>
      <p className="relative mt-2 text-[34px] leading-none font-bold tracking-tight text-ink tabular-nums">{value}</p>
      <div className="relative mt-3 flex flex-wrap items-center gap-2 text-xs text-muted">
        {delta !== undefined && delta !== 0 && (
          <span
            className={cn(
              "inline-flex items-center gap-0.5 rounded-full px-2 py-0.5 font-semibold",
              up ? "bg-success-soft text-success" : "bg-white/70 text-slate",
            )}
          >
            {up ? <ArrowUpRight className="size-3.5" /> : <ArrowDownRight className="size-3.5" />}
            {up ? "+" : ""}
            {delta} {deltaLabel}
          </span>
        )}
        {note && <span>{note}</span>}
      </div>
    </div>
  );
}
