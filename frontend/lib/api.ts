export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
export const fileUrl = (p: string) => (p.startsWith("http") ? p : `${API_URL}${p}`);

export interface Options {
  aspect: "9:16" | "1:1" | "16:9";
  fit: "crop" | "blur";
  speaker_tracking: boolean;
  clean: { silence: boolean; filler: boolean; loudnorm: boolean };
  captions: boolean;
  caption_style: string;
  extras: { hook: boolean; hook_text: string; progress_bar: boolean; music: string };
}
export interface Clip {
  id: number; start: number; end: number; title: string; reason: string; score: number; selected: boolean;
  processed: boolean; final_url: string | null;
  meta: { title: string; hashtags: string[]; options: Options };
}
export interface Project {
  id: string; name: string; created: string; blocks: Record<string, string>;
  info: { title?: string; duration?: number; width?: number; height?: number };
  clip_count: number; thumb: string | null;
  has_video?: boolean; video_url?: string; has_transcript?: boolean; language?: string | null;
  clips_status?: "none" | "ok" | "not_found"; clips_mode?: "auto" | "custom"; clips?: Clip[];
}
export interface Job {
  id: string; status: "queued" | "running" | "done" | "error"; percent: number; message: string;
  result: any; error: string | null;
}
export interface CaptionWord { w: string; s: number; e: number }

async function req<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(API_URL + path, { cache: "no-store", ...init });
  } catch {
    throw new Error("Backend se rabta nahi hua. Kya backend (localhost:8000) chal raha hai?");
  }
  if (!res.ok) {
    let msg = `Error ${res.status}`;
    try {
      const j = await res.json();
      if (typeof j.detail === "string") msg = j.detail;
    } catch {}
    throw new Error(msg);
  }
  return res.json();
}
const send = (method: string, body?: unknown): RequestInit => ({
  method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(body ?? {}),
});

export const api = {
  health: () => req<{ status: string; data_dir: string }>("/api/health"),
  listProjects: () => req<Project[]>("/api/projects"),
  getProject: (id: string) => req<Project>(`/api/projects/${id}`),
  createProject: (fd: FormData) => req<{ project_id: string; job_id: string }>("/api/projects", { method: "POST", body: fd }),
  deleteProject: (id: string) => req<{ ok: boolean }>(`/api/projects/${id}`, { method: "DELETE" }),
  transcribe: (id: string, language: string, force = false) =>
    req<{ job_id: string }>(`/api/projects/${id}/transcribe`, send("POST", { language, force })),
  findClips: (id: string, body: { mode: string; instruction: string; length: number }) =>
    req<{ job_id: string }>(`/api/projects/${id}/find-clips`, send("POST", body)),
  patchClip: (id: string, n: number, body: Record<string, unknown>) =>
    req<any>(`/api/projects/${id}/clips/${n}`, send("PATCH", body)),
  preview: (id: string, n: number) => req<{ job_id: string }>(`/api/projects/${id}/clips/${n}/preview`, send("POST")),
  process: (id: string, n: number, options: Options) =>
    req<{ job_id: string }>(`/api/projects/${id}/clips/${n}/process`, send("POST", options)),
  getCaptions: (id: string, n: number) => req<{ words: CaptionWord[] }>(`/api/projects/${id}/clips/${n}/captions`),
  putCaptions: (id: string, n: number, words: CaptionWord[]) =>
    req<{ ok: boolean }>(`/api/projects/${id}/clips/${n}/captions`, send("PUT", { words })),
  exportClips: (id: string, clip_ids: number[]) =>
    req<{ job_id: string }>(`/api/projects/${id}/export`, send("POST", { clip_ids })),
  job: (jobId: string) => req<Job>(`/api/jobs/${jobId}`),
  styles: () => req<Record<string, { label: string; primary: string; highlight: string; uppercase: boolean; box: boolean }>>("/api/styles"),
  music: () => req<string[]>("/api/music"),
};
