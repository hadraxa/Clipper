"use client";
import { useEffect, useRef } from "react";

export default function VideoPlayer({
  src, start, end, className,
}: { src: string; start?: number; end?: number; className?: string }) {
  const ref = useRef<HTMLVideoElement>(null);
  useEffect(() => {
    const v = ref.current;
    if (v && start !== undefined && v.readyState > 0) v.currentTime = start;
  }, [start, src]);
  return (
    <video
      ref={ref} src={src} controls playsInline preload="metadata"
      className={className ?? "w-full rounded-lg bg-black"}
      onLoadedMetadata={(e) => { if (start !== undefined) e.currentTarget.currentTime = start; }}
      onTimeUpdate={(e) => {
        const v = e.currentTarget;
        if (end !== undefined && v.currentTime >= end) { v.pause(); v.currentTime = start ?? 0; }
      }}
    />
  );
}
