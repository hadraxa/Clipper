"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { api, Project } from "@/lib/api";
import ProjectCard from "@/components/ProjectCard";
import JobProgress from "@/components/JobProgress";
import { btn, card, field } from "@/lib/ui";

export default function Home() {
  const router = useRouter();
  const [projects, setProjects] = useState<Project[]>([]);
  const [backend, setBackend] = useState<"checking" | "ok" | "down">("checking");
  const [link, setLink] = useState("");
  const [name, setName] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [drag, setDrag] = useState(false);
  const [creating, setCreating] = useState<{ project_id: string; job_id: string } | null>(null);
  const [error, setError] = useState("");
  const fileRef = useRef<HTMLInputElement>(null);

  const load = useCallback(() => {
    api.listProjects().then((p) => { setProjects(p); setBackend("ok"); }).catch(() => setBackend("down"));
  }, []);
  useEffect(load, [load]);

  async function create() {
    setError("");
    const fd = new FormData();
    fd.append("link", link);
    fd.append("name", name);
    if (file) fd.append("file", file);
    try { setCreating(await api.createProject(fd)); } catch (e: any) { setError(e.message); }
  }

  return (
    <main className="mx-auto max-w-3xl px-6 py-12">
      <h1 className="text-3xl font-semibold">Clipper</h1>
      <p className="mt-2 text-neutral-400">Lambi video se mobile clips banayein: captions aur speaker tracking ke saath.</p>

      {backend === "down" && (
        <p className="mt-6 rounded-md border border-red-500/40 bg-red-500/10 p-3 text-sm text-red-300">
          Backend band hai. <code>backend</code> folder mein <code>uvicorn main:app --port 8000</code> chalayein.
        </p>
      )}

      <section className={card + " mt-8"}>
        <h2 className="font-medium">Naya project</h2>
        <div className="mt-4 space-y-3">
          <input className={field} placeholder="Video ka link paste karein (YouTube etc.)" value={link}
            onChange={(e) => { setLink(e.target.value); if (e.target.value) setFile(null); }} disabled={!!creating} />
          <div
            onDragOver={(e) => { e.preventDefault(); setDrag(true); }}
            onDragLeave={() => setDrag(false)}
            onDrop={(e) => { e.preventDefault(); setDrag(false); const f = e.dataTransfer.files[0]; if (f) { setFile(f); setLink(""); } }}
            onClick={() => fileRef.current?.click()}
            className={"cursor-pointer rounded-md border border-dashed p-6 text-center text-sm " + (drag ? "border-accent text-accent" : "border-line text-neutral-400")}
          >
            {file ? `Chuni hui file: ${file.name}` : "Ya yahan video file drop karein (ya click karein)"}
            <input ref={fileRef} type="file" accept="video/*" hidden
              onChange={(e) => { const f = e.target.files?.[0]; if (f) { setFile(f); setLink(""); } }} />
          </div>
          <input className={field} placeholder="Project ka naam (optional)" value={name} onChange={(e) => setName(e.target.value)} disabled={!!creating} />
          <button className={btn + " w-full"} disabled={!!creating || (!link && !file)} onClick={create}>Project banayein</button>
          {error && <p className="text-sm text-red-300">{error}</p>}
          {creating && (
            <JobProgress jobId={creating.job_id}
              onDone={() => router.push(`/project/${creating.project_id}`)}
              onError={() => { /* project card mein 'adhoori' dikhega */ setCreating(null); load(); }} />
          )}
        </div>
      </section>

      <h2 className="mb-4 mt-12 font-medium">Purane projects</h2>
      {projects.length === 0 ? (
        <p className="text-sm text-neutral-500">Abhi koi project nahi. Upar se pehla video add karein.</p>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          {projects.map((p) => (
            <ProjectCard key={p.id} p={p} onDelete={async (id) => { await api.deleteProject(id); load(); }} />
          ))}
        </div>
      )}
    </main>
  );
}
