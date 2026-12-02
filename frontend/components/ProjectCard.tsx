"use client";
import Link from "next/link";
import { fileUrl, Project } from "@/lib/api";

export default function ProjectCard({ p, onDelete }: { p: Project; onDelete: (id: string) => void }) {
  const ready = p.blocks.block01 === "done";
  return (
    <div className="overflow-hidden rounded-lg border border-line bg-panel">
      <Link href={`/project/${p.id}`} className="block">
        <div className="aspect-video bg-black">
          {p.thumb && /* eslint-disable-next-line @next/next/no-img-element */
            <img src={fileUrl(p.thumb)} alt="" className="h-full w-full object-cover" />}
        </div>
        <div className="p-4">
          <p className="truncate font-medium" dir="auto">{p.name}</p>
          <p className="mt-1 text-xs text-neutral-400">
            {ready ? `${p.clip_count} clips` : "Video adhoori hai"}
            {p.info?.duration ? ` · ${Math.round(p.info.duration / 60)} min` : ""}
          </p>
        </div>
      </Link>
      <div className="border-t border-line px-4 py-2 text-right">
        <button className="text-xs text-neutral-500 hover:text-red-400"
          onClick={() => confirm("Ye project aur uski clips delete karein?") && onDelete(p.id)}>
          Delete
        </button>
      </div>
    </div>
  );
}
