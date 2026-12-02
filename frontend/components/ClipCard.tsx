"use client";
import { Clip } from "@/lib/api";
import { fmtTime } from "@/lib/ui";

export default function ClipCard({ clip, onToggle }: { clip: Clip; onToggle: (c: Clip) => void }) {
  return (
    <label className={"flex cursor-pointer gap-3 rounded-lg border p-4 " + (clip.selected ? "border-accent bg-accent/5" : "border-line bg-panel")}>
      <input type="checkbox" className="mt-1 h-4 w-4 accent-accent" checked={clip.selected} onChange={() => onToggle(clip)} />
      <div className="min-w-0 flex-1">
        <div className="flex items-start justify-between gap-3">
          <p className="font-medium" dir="auto">{clip.title}</p>
          <span className="shrink-0 rounded bg-accent px-2 py-0.5 text-xs font-bold text-ink">{clip.score}/10</span>
        </div>
        <p className="mt-1 text-sm text-neutral-400" dir="auto">{clip.reason}</p>
        <p className="mt-2 text-xs text-neutral-500">
          {fmtTime(clip.start)} – {fmtTime(clip.end)} · {Math.round(clip.end - clip.start)}s
        </p>
      </div>
    </label>
  );
}
