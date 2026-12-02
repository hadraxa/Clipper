"use client";
import { useCallback, useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import { api, CaptionWord, Clip, fileUrl, Options, Project } from "@/lib/api";
import Stepper, { StepState } from "@/components/Stepper";
import JobProgress from "@/components/JobProgress";
import ClipCard from "@/components/ClipCard";
import VideoPlayer from "@/components/VideoPlayer";
import TimeRangeSlider from "@/components/TimeRangeSlider";
import CaptionStylePicker from "@/components/CaptionStylePicker";
import { btn, btnGhost, card, field } from "@/lib/ui";

const STEPS = ["Input", "Transcribe", "Find Clips", "Edit", "Export"];

function Toggle({ label, checked, onChange }: { label: string; checked: boolean; onChange: (v: boolean) => void }) {
  return (
    <label className="flex cursor-pointer items-center gap-2 text-sm">
      <input type="checkbox" className="h-4 w-4 accent-[#f2b134]" checked={checked} onChange={(e) => onChange(e.target.checked)} />
      {label}
    </label>
  );
}

export default function ProjectPage() {
  const { id } = useParams<{ id: string }>();
  const [project, setProject] = useState<Project | null>(null);
  const [loadErr, setLoadErr] = useState("");
  const [step, setStep] = useState<number | null>(null);

  // jobs
  const [trJob, setTrJob] = useState<string | null>(null);
  const [findJob, setFindJob] = useState<string | null>(null);
  const [exportJob, setExportJob] = useState<string | null>(null);
  const [exported, setExported] = useState<{ clip: number; file: string; url: string }[]>([]);
  const [msg, setMsg] = useState("");

  // find clips form
  const [language, setLanguage] = useState("auto");
  const [mode, setMode] = useState<"auto" | "custom">("auto");
  const [instruction, setInstruction] = useState("");
  const [length, setLength] = useState(30);

  // edit
  const [activeId, setActiveId] = useState<number | null>(null);
  const [range, setRange] = useState<[number, number]>([0, 1]);
  const [opts, setOpts] = useState<Options | null>(null);
  const [previewJob, setPreviewJob] = useState<string | null>(null);
  const [previewUrl, setPreviewUrl] = useState<string | null>(null);
  const [procJob, setProcJob] = useState<string | null>(null);
  const [words, setWords] = useState<CaptionWord[] | null>(null);
  const [music, setMusic] = useState<string[]>([]);
  const [stamp, setStamp] = useState(0);

  const load = useCallback(async () => {
    try {
      const p = await api.getProject(id);
      setProject(p);
      setLoadErr("");
      return p;
    } catch (e: any) { setLoadErr(e.message); return null; }
  }, [id]);
  useEffect(() => { load(); api.music().then(setMusic).catch(() => {}); }, [load]);

  const clips = project?.clips ?? [];
  const selected = clips.filter((c) => c.selected);
  const active: Clip | undefined = selected.find((c) => c.id === activeId) ?? selected[0];
  const duration = project?.info.duration ?? 0;

  // active clip badalne par local state reset
  useEffect(() => {
    if (!active) return;
    setRange([active.start, active.end]);
    setOpts(active.meta.options);
    setPreviewUrl(null); setWords(null); setMsg("");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [active?.id, active?.start, active?.end]);

  const done = useMemo(() => {
    const b = project?.blocks ?? {};
    return [b.block01 === "done", !!project?.has_transcript, project?.clips_status !== undefined && project?.clips_status !== "none",
      clips.some((c) => c.processed), b.block15 === "done"];
  }, [project, clips]);
  const firstTodo = done.findIndex((d) => !d);
  const current = step ?? (firstTodo === -1 ? 4 : firstTodo);
  const enabled = [true, done[0], done[1], done[2] && selected.length > 0, done[2] && clips.some((c) => c.processed)];
  const stepStates: StepState[] = STEPS.map((_, i) => (i === current ? "active" : done[i] ? "done" : "todo"));
  const busy = !!(trJob || findJob || procJob || exportJob || previewJob);

  async function guard(fn: () => Promise<any>) {
    setMsg("");
    try { await fn(); } catch (e: any) { setMsg(e.message); }
  }
  const setOpt = (patch: Partial<Options>) => setOpts((o) => (o ? { ...o, ...patch } : o));

  async function toggle(c: Clip) {
    await guard(async () => { await api.patchClip(id, c.id, { selected: !c.selected }); await load(); });
  }
  async function saveTime() {
    if (!active) return;
    await guard(async () => { await api.patchClip(id, active.id, { start: range[0], end: range[1] }); await load(); setMsg("Time save ho gaya."); });
  }

  if (loadErr && !project) return <main className="mx-auto max-w-3xl px-6 py-12"><p className="text-red-300">{loadErr}</p><Link href="/" className="mt-4 inline-block text-accent">← Home</Link></main>;
  if (!project) return <main className="mx-auto max-w-3xl px-6 py-12 text-neutral-400">Load ho raha hai...</main>;

  return (
    <main className="mx-auto max-w-3xl px-6 py-10">
      <Link href="/" className="text-sm text-neutral-400 hover:text-accent">← Saare projects</Link>
      <h1 className="mt-3 truncate text-2xl font-semibold">{project.name}</h1>
      <div className="mt-6">
        <Stepper steps={STEPS.map((label, i) => ({ label, state: stepStates[i], enabled: enabled[i] }))}
          onSelect={(i) => { setStep(i); setMsg(""); }} busy={busy} />
      </div>
      {msg && <p className="mt-4 rounded-md border border-line bg-panel p-3 text-sm text-neutral-200">{msg}</p>}

      {/* ---------- 1. INPUT ---------- */}
      {current === 0 && (
        <section className={card + " mt-6"}>
          {project.has_video ? (
            <>
              <VideoPlayer src={fileUrl(project.video_url!)} />
              <p className="mt-3 text-sm text-neutral-400">
                {Math.round(duration / 60)} minute · {project.info.width}×{project.info.height}
              </p>
              <button className={btn + " mt-4"} onClick={() => setStep(1)}>Aage: Transcribe</button>
            </>
          ) : (
            <p className="text-sm text-neutral-300">Is project ki video poori download nahi hui. Home par dobara naya project banayein.</p>
          )}
        </section>
      )}

      {/* ---------- 2. TRANSCRIBE ---------- */}
      {current === 1 && (
        <section className={card + " mt-6"}>
          {project.has_transcript && !trJob ? (
            <>
              <p className="text-sm">Transcript tayyar hai (language: <b>{project.language}</b>). Dobara nahi banega (cache).</p>
              <div className="mt-4 flex gap-3">
                <button className={btn} onClick={() => setStep(2)}>Aage: Find Clips</button>
                <button className={btnGhost} onClick={() => guard(async () => setTrJob((await api.transcribe(id, language, true)).job_id))}>
                  Dobara banayein
                </button>
              </div>
            </>
          ) : (
            <>
              <p className="mb-3 text-sm text-neutral-400">
                CPU par 10 minute ki video ka transcript 5–15 minute le sakta hai. Pehle chhoti video se test karein.
              </p>
              <select className={field + " mb-3"} value={language} onChange={(e) => setLanguage(e.target.value)} disabled={!!trJob}>
                <option value="auto">Language: auto-detect</option>
                <option value="ur">Urdu</option>
                <option value="hi">Hindi</option>
                <option value="en">English</option>
              </select>
              <button className={btn} disabled={!!trJob} onClick={() => guard(async () => setTrJob((await api.transcribe(id, language)).job_id))}>
                Transcribe shuru karein
              </button>
            </>
          )}
          {trJob && <JobProgress jobId={trJob}
            onDone={async () => { setTrJob(null); await load(); setStep(2); }}
            onError={() => setTrJob(null)} />}
        </section>
      )}

      {/* ---------- 3. FIND CLIPS ---------- */}
      {current === 2 && (
        <section className="mt-6 space-y-4">
          <div className={card}>
            <div className="flex gap-2">
              {(["auto", "custom"] as const).map((m) => (
                <button key={m} onClick={() => setMode(m)} disabled={!!findJob}
                  className={"flex-1 rounded-md border px-3 py-2.5 text-sm " + (mode === m ? "border-accent text-accent" : "border-line text-neutral-300")}>
                  {m === "auto" ? "Auto (AI khud dhoonde)" : "Custom (aap batayein)"}
                </button>
              ))}
            </div>
            {mode === "custom" && (
              <textarea className={field + " mt-3"} rows={2} placeholder='Jaise: "jahan speaker money ke baare mein baat kare"'
                value={instruction} onChange={(e) => setInstruction(e.target.value)} disabled={!!findJob} />
            )}
            <div className="mt-3 flex gap-2">
              {[15, 30, 60].map((l) => (
                <button key={l} onClick={() => setLength(l)} disabled={!!findJob}
                  className={"flex-1 rounded-md border px-3 py-2 text-sm " + (length === l ? "border-accent text-accent" : "border-line text-neutral-300")}>
                  {l}s
                </button>
              ))}
            </div>
            <button className={btn + " mt-4 w-full"} disabled={!!findJob || (mode === "custom" && !instruction.trim())}
              onClick={() => guard(async () => setFindJob((await api.findClips(id, { mode, instruction, length })).job_id))}>
              Clips dhoondein
            </button>
            {findJob && <JobProgress jobId={findJob}
              onDone={async () => { setFindJob(null); await load(); }}
              onError={() => setFindJob(null)} />}
          </div>

          {project.clips_status === "not_found" && (
            <p className={card + " text-sm"}>Not found: ye topic video mein nahi mila. Instruction badal kar dobara try karein.</p>
          )}
          {clips.length > 0 && (
            <>
              <div className="space-y-3">{clips.map((c) => <ClipCard key={c.id} clip={c} onToggle={toggle} />)}</div>
              <button className={btn} disabled={selected.length === 0} onClick={() => setStep(3)}>
                Aage: Edit ({selected.length} chuni hui)
              </button>
            </>
          )}
        </section>
      )}

      {/* ---------- 4. EDIT ---------- */}
      {current === 3 && active && opts && (
        <section className="mt-6 space-y-4">
          <div className="flex flex-wrap gap-2">
            {selected.map((c) => (
              <button key={c.id} onClick={() => setActiveId(c.id)}
                className={"rounded-md border px-3 py-1.5 text-sm " + (c.id === active.id ? "border-accent text-accent" : "border-line text-neutral-300")}>
                {c.processed ? "✓ " : ""}{c.title.slice(0, 24)}
              </button>
            ))}
          </div>

          <div className={card}>
            <h2 className="mb-3 font-medium">Time adjust karein</h2>
            <VideoPlayer src={fileUrl(project.video_url!)} start={range[0]} end={range[1]} />
            <div className="mt-4">
              <TimeRangeSlider min={Math.max(0, active.start - 30)} max={Math.min(duration, active.end + 30)}
                start={range[0]} end={range[1]} onChange={(s, e) => setRange([s, e])} />
            </div>
            <div className="mt-4 flex gap-3">
              <button className={btnGhost} disabled={busy} onClick={saveTime}>Time save karein</button>
              <button className={btnGhost} disabled={busy}
                onClick={() => guard(async () => { await api.patchClip(id, active.id, { start: range[0], end: range[1] }); setPreviewUrl(null); setPreviewJob((await api.preview(id, active.id)).job_id); })}>
                Preview
              </button>
            </div>
            {previewJob && <JobProgress jobId={previewJob}
              onDone={(r) => { setPreviewJob(null); setPreviewUrl(fileUrl(r.url) + `?t=${Date.now()}`); }}
              onError={() => setPreviewJob(null)} />}
            {previewUrl && <video className="mt-3 max-h-72 rounded-lg bg-black" src={previewUrl} controls />}
          </div>

          <div className={card + " space-y-5"}>
            <h2 className="font-medium">Options</h2>
            <div>
              <p className="mb-2 text-sm text-neutral-400">Format</p>
              <div className="flex gap-2">
                {(["9:16", "1:1", "16:9"] as const).map((a) => (
                  <button key={a} onClick={() => setOpt({ aspect: a })}
                    className={"flex-1 rounded-md border px-3 py-2 text-sm " + (opts.aspect === a ? "border-accent text-accent" : "border-line")}>{a}</button>
                ))}
              </div>
              <div className="mt-3 flex flex-wrap gap-x-6 gap-y-2">
                <Toggle label="Background blur (crop ki jagah)" checked={opts.fit === "blur"} onChange={(v) => setOpt({ fit: v ? "blur" : "crop" })} />
                <Toggle label="Speaker tracking (chehra follow kare)" checked={opts.speaker_tracking} onChange={(v) => setOpt({ speaker_tracking: v })} />
              </div>
            </div>
            <div>
              <p className="mb-2 text-sm text-neutral-400">Safai</p>
              <div className="flex flex-wrap gap-x-6 gap-y-2">
                <Toggle label="Lambi khamoshi hatao" checked={opts.clean.silence} onChange={(v) => setOpt({ clean: { ...opts.clean, silence: v } })} />
                <Toggle label="Umm / aaa hatao" checked={opts.clean.filler} onChange={(v) => setOpt({ clean: { ...opts.clean, filler: v } })} />
                <Toggle label="Awaz barabar karo" checked={opts.clean.loudnorm} onChange={(v) => setOpt({ clean: { ...opts.clean, loudnorm: v } })} />
              </div>
            </div>
            <div>
              <div className="mb-2 flex items-center justify-between">
                <p className="text-sm text-neutral-400">Captions</p>
                <Toggle label="Captions lagayein" checked={opts.captions} onChange={(v) => setOpt({ captions: v })} />
              </div>
              {opts.captions && (
                <>
                  <CaptionStylePicker value={opts.caption_style} onChange={(v) => setOpt({ caption_style: v })} />
                  <button className={btnGhost + " mt-3"} disabled={busy}
                    onClick={() => guard(async () => { await api.patchClip(id, active.id, { start: range[0], end: range[1] }); setWords((await api.getCaptions(id, active.id)).words); })}>
                    Caption text edit karein
                  </button>
                  {words && (
                    <div className="mt-3">
                      <div className="flex max-h-56 flex-wrap gap-1.5 overflow-y-auto rounded-md border border-line p-3">
                        {words.map((w, i) => (
                          <input key={i} value={w.w} dir="auto" size={Math.max(2, w.w.length)}
                            className="rounded border border-line bg-ink px-1.5 py-1 text-sm"
                            onChange={(e) => setWords(words.map((x, j) => (j === i ? { ...x, w: e.target.value } : x)))} />
                        ))}
                      </div>
                      {words.length === 0 && <p className="text-sm text-neutral-500">Is clip mein koi word nahi mila.</p>}
                      <button className={btn + " mt-3"} onClick={() => guard(async () => { await api.putCaptions(id, active.id, words.filter((w) => w.w.trim())); setMsg("Captions save ho gaye."); })}>
                        Captions save karein
                      </button>
                    </div>
                  )}
                </>
              )}
            </div>
            <div>
              <p className="mb-2 text-sm text-neutral-400">Extras</p>
              <div className="flex flex-wrap gap-x-6 gap-y-2">
                <Toggle label="Hook title (pehle 3 second)" checked={opts.extras.hook} onChange={(v) => setOpt({ extras: { ...opts.extras, hook: v } })} />
                <Toggle label="Progress bar" checked={opts.extras.progress_bar} onChange={(v) => setOpt({ extras: { ...opts.extras, progress_bar: v } })} />
              </div>
              {opts.extras.hook && (
                <input className={field + " mt-3"} placeholder="Hook text (khali = clip ka title)" value={opts.extras.hook_text}
                  onChange={(e) => setOpt({ extras: { ...opts.extras, hook_text: e.target.value } })} />
              )}
              <select className={field + " mt-3"} value={opts.extras.music} onChange={(e) => setOpt({ extras: { ...opts.extras, music: e.target.value } })}>
                <option value="">Background music: koi nahi</option>
                {music.map((m) => <option key={m} value={m}>{m}</option>)}
              </select>
              {music.length === 0 && <p className="mt-1 text-xs text-neutral-500">Music ke liye mp3 files <code>data/music/</code> mein rakhein.</p>}
            </div>
          </div>

          <button className={btn + " w-full py-3"} disabled={busy}
            onClick={() => guard(async () => {
              await api.patchClip(id, active.id, { start: range[0], end: range[1] });
              setProcJob((await api.process(id, active.id, opts)).job_id);
            })}>
            Clip banao
          </button>
          {procJob && <JobProgress jobId={procJob}
            onDone={async () => { setProcJob(null); setStamp(Date.now()); await load(); }}
            onError={() => setProcJob(null)} />}

          {active.processed && active.final_url && (
            <div className={card}>
              <p className="mb-3 text-sm text-neutral-400">Tayyar clip</p>
              <video key={stamp} className="mx-auto max-h-[480px] rounded-lg bg-black" controls src={fileUrl(active.final_url) + `?t=${stamp}`} />
              {active.meta.hashtags.length > 0 && (
                <p className="mt-3 text-sm"><b>{active.meta.title}</b><br /><span className="text-accent">{active.meta.hashtags.join(" ")}</span></p>
              )}
              <button className={btn + " mt-4"} onClick={() => setStep(4)}>Aage: Export</button>
            </div>
          )}
        </section>
      )}
      {current === 3 && !active && <p className={card + " mt-6 text-sm"}>Pehle &quot;Find Clips&quot; mein kam az kam ek clip select karein.</p>}

      {/* ---------- 5. EXPORT ---------- */}
      {current === 4 && (
        <section className={card + " mt-6"}>
          <ul className="space-y-2 text-sm">
            {selected.map((c) => (
              <li key={c.id} className="flex justify-between">
                <span>{c.meta.title || c.title}</span>
                <span className={c.processed ? "text-accent" : "text-neutral-500"}>{c.processed ? "tayyar" : "abhi nahi bani"}</span>
              </li>
            ))}
          </ul>
          <button className={btn + " mt-4"} disabled={busy || !selected.some((c) => c.processed)}
            onClick={() => guard(async () => { setExported([]); setExportJob((await api.exportClips(id, selected.filter((c) => c.processed).map((c) => c.id))).job_id); })}>
            Export All
          </button>
          {exportJob && <JobProgress jobId={exportJob}
            onDone={async (r) => { setExportJob(null); setExported(r.exported); await load(); }}
            onError={() => setExportJob(null)} />}
          {exported.length > 0 && (
            <div className="mt-4 space-y-2 text-sm">
              <p className="text-neutral-400">Save ho gaye (<code>data/exports/</code>):</p>
              {exported.map((x) => (
                <p key={x.file}><a className="text-accent underline" href={fileUrl(x.url)} target="_blank" rel="noreferrer">{x.file}</a></p>
              ))}
            </div>
          )}
        </section>
      )}
    </main>
  );
}
