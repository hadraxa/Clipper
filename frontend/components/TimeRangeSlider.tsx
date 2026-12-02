"use client";
import { fmtTime } from "@/lib/ui";

export default function TimeRangeSlider({
  min, max, start, end, onChange,
}: { min: number; max: number; start: number; end: number; onChange: (s: number, e: number) => void }) {
  return (
    <div className="space-y-3">
      <label className="block text-sm">
        <span className="text-neutral-400">Start: </span><span className="font-mono">{fmtTime(start)}</span>
        <input type="range" className="mt-1 w-full accent-[#f2b134]" min={min} max={max} step={0.1} value={start}
          onChange={(e) => onChange(Math.min(Number(e.target.value), end - 1), end)} />
      </label>
      <label className="block text-sm">
        <span className="text-neutral-400">End: </span><span className="font-mono">{fmtTime(end)}</span>
        <input type="range" className="mt-1 w-full accent-[#f2b134]" min={min} max={max} step={0.1} value={end}
          onChange={(e) => onChange(start, Math.max(Number(e.target.value), start + 1))} />
      </label>
      <p className="text-xs text-neutral-500">Clip length: {Math.round(end - start)}s</p>
    </div>
  );
}
