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
          // Keep the backend's message on screen. The caller clears the job id
          // (and the busy state) when the user dismisses it.
          setErr(j.error || "Error");
          return;
        }
      } catch (e: any) {
        if (stop) return;
        setErr(e.message);
        return;
      }
      timer = setTimeout(tick, 2000);
    };
    tick();
    return () => { stop = true; clearTimeout(timer); };
  }, [jobId]);

  if (err) {
    return (
      <div className="mt-3 rounded-md border border-red-500/40 bg-red-500/10 p-3 text-sm text-red-300" role="alert">
        <p className="whitespace-pre-wrap">{err}</p>
        <button className="mt-3 rounded-md border border-red-500/40 px-3 py-1.5 text-xs text-red-200 hover:bg-red-500/10"
          onClick={() => cbs.current.onError?.(err)}>
          Theek hai
        </button>
      </div>
    );
  }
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