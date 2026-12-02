"use client";
import { useEffect, useRef, useState } from "react";
import { api, Job } from "@/lib/api";

export default function JobProgress({
  jobId, onDone, onError,
}: { jobId: string; onDone: (result: any) => void; onError?: (msg: string) => void }) {
  const [job, setJob] = useState<Job | null>(null);
  const [err, setErr] = useState<string | null>(null);
  const cbs = useRef({ onDone, onError });
  cbs.current = { onDone, onError };

  useEffect(() => {
    let stop = false;
    let timer: ReturnType<typeof setTimeout>;
    const tick = async () => {
      try {
        const j = await api.job(jobId);
        if (stop) return;
        setJob(j);
        if (j.status === "done") return cbs.current.onDone(j.result);
        if (j.status === "error") {
          setErr(j.error || "Error");
          return cbs.current.onError?.(j.error || "Error");
        }
      } catch (e: any) {
        if (stop) return;
        setErr(e.message);
        return cbs.current.onError?.(e.message);
      }
      timer = setTimeout(tick, 2000);
    };
    tick();
    return () => { stop = true; clearTimeout(timer); };
  }, [jobId]);

  if (err) return <p className="mt-3 rounded-md border border-red-500/40 bg-red-500/10 p-3 text-sm text-red-300">{err}</p>;
  const pct = job?.percent ?? 0;
  return (
    <div className="mt-3">
      <div className="mb-1 flex justify-between text-xs text-neutral-400">
        <span>{job?.message ?? "Shuru ho raha hai..."}</span>
        <span>{Math.round(pct)}%</span>
      </div>
      <div className="h-2 overflow-hidden rounded bg-line">
        <div className="h-full bg-accent transition-all" style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}
