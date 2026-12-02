"use client";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";

type Styles = Awaited<ReturnType<typeof api.styles>>;

export default function CaptionStylePicker({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  const [styles, setStyles] = useState<Styles>({});
  useEffect(() => { api.styles().then(setStyles).catch(() => {}); }, []);
  return (
    <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
      {Object.entries(styles).map(([key, s]) => (
        <button key={key} onClick={() => onChange(key)}
          className={"rounded-md border p-3 text-center " + (value === key ? "border-accent" : "border-line hover:bg-white/5")}>
          <div className="rounded bg-neutral-800 py-2 text-base font-extrabold"
            style={{ background: s.box ? "#000" : "#3a3f4a", textTransform: s.uppercase ? "uppercase" : "none" }}>
            <span style={{ color: s.primary }}>Ye </span><span style={{ color: s.highlight }}>clip</span>
          </div>
          <span className="mt-2 block text-xs text-neutral-300">{s.label}</span>
        </button>
      ))}
    </div>
  );
}
