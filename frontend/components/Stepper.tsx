"use client";
export type StepState = "done" | "active" | "todo";

export default function Stepper({
  steps, onSelect, busy,
}: { steps: { label: string; state: StepState; enabled: boolean }[]; onSelect: (i: number) => void; busy?: boolean }) {
  return (
    <ol className="flex flex-wrap gap-2">
      {steps.map((s, i) => (
        <li key={s.label}>
          <button
            disabled={!s.enabled}
            onClick={() => onSelect(i)}
            className={
              "flex items-center gap-2 rounded-md border px-3 py-2 text-sm " +
              (s.state === "active" ? "border-accent text-accent " : "border-line text-neutral-300 ") +
              (s.enabled ? "hover:bg-white/5" : "opacity-40")
            }
          >
            <span>
              {s.state === "done" ? "✓" : s.state === "active" && busy ? (
                <span className="inline-block h-3 w-3 animate-spin rounded-full border-2 border-accent border-t-transparent" />
              ) : i + 1}
            </span>
            {s.label}
          </button>
        </li>
      ))}
    </ol>
  );
}
