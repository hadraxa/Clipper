export const btn =
  "rounded-md bg-accent px-4 py-2.5 text-sm font-semibold text-ink hover:brightness-110 disabled:opacity-40 disabled:cursor-not-allowed";
export const btnGhost =
  "rounded-md border border-line px-4 py-2.5 text-sm text-neutral-200 hover:bg-white/5 disabled:opacity-40 disabled:cursor-not-allowed";
export const field =
  "w-full rounded-md border border-line bg-ink px-3 py-2.5 text-sm text-neutral-100 placeholder:text-neutral-500 focus:border-accent focus:outline-none";
export const card = "rounded-lg border border-line bg-panel p-5";
export const fmtTime = (s: number) => {
  const m = Math.floor(s / 60);
  return `${m}:${(s - m * 60).toFixed(1).padStart(4, "0")}`;
};
