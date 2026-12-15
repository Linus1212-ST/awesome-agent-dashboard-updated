// The file viewer's folder tree (the owner, 2026-12-15: "I'll need a file explorer to see the previewer as folders",
// then on the mockups "left tree only, make it as linux, no big images icons so performance is most optimal" and "good
// build this"). Plain text lines like Linux `tree`: ├── └── │ guides, no icons. Each folder is asked from the bridge
// (POST /list, files.py listing) only when it is opened; nothing is stored.

export type Entry = { name: string; path: string; dir: boolean; size?: number; kind?: string };
export type Listing = { folder: string; parent: string | null; entries: Entry[]; more?: number };
// a folder's state in the tree: its listing, "loading", or the reason it could not be read
export type Got = Listing | "loading" | { error: string };

export type Line =
  | { at: "entry"; e: Entry; lead: string; last: boolean; open: boolean; top: boolean; count?: number }
  | { at: "note"; key: string; lead: string; text: string; bad?: boolean };

// the same folder written two ways (K:\a and k:/a/) is one folder
export const norm = (p: string) => p.replace(/\\/g, "/").replace(/\/+$/, "").toLowerCase();
export const under = (child: string, folder: string) => {
  const c = norm(child), f = norm(folder);
  return c === f || c.startsWith(f + "/");
};

export const isListing = (g: Got | undefined): g is Listing => !!g && typeof g === "object" && "entries" in g;

// The lines shown: folders first (the bridge sorts them), a folder's lines only when it is open. A find word keeps
// every folder and only the files whose name holds it, in the folders that are open.
export function treeLines(roots: Entry[], got: Map<string, Got>, open: Set<string>, find = ""): Line[] {
  const q = find.trim().toLowerCase();
  const out: Line[] = [];
  const walk = (entries: Entry[], lead: string, more: number, top: boolean) => {
    const shown = q ? entries.filter((e) => e.dir || e.name.toLowerCase().includes(q)) : entries;
    shown.forEach((e, i) => {
      const last = i === shown.length - 1 && !more;
      const g = e.dir ? got.get(e.path) : undefined;
      const isOpen = e.dir && open.has(e.path);
      out.push({ at: "entry", e, lead, last, open: isOpen, top, count: isListing(g) ? g.entries.length + (g.more ?? 0) : undefined });
      if (!isOpen) return;
      const inner = top ? "" : lead + (last ? "    " : "│   ");
      if (g === undefined || g === "loading") out.push({ at: "note", key: e.path + "\0l", lead: inner, text: "loading" });
      else if (!isListing(g)) out.push({ at: "note", key: e.path + "\0e", lead: inner, text: g.error, bad: true });
      else if (!g.entries.length && !g.more) out.push({ at: "note", key: e.path + "\0n", lead: inner, text: "empty" });
      else walk(g.entries, inner, g.more ?? 0, false);
    });
    if (more) out.push({ at: "note", key: lead + "\0m" + out.length, lead, text: `${more} more not shown` });
  };
  walk(roots, "", 0, true);
  return out;
}

// the guide drawn before a line: the work folders sit at the left edge with no guide, as `tree` draws its root
export const guide = (l: Line) => (l.at === "note" ? l.lead + "└── " : l.top ? "" : l.lead + (l.last ? "└── " : "├── "));

// "N directories, M files", as `tree` ends
export function tally(lines: Line[]): string {
  let d = 0, f = 0;
  for (const l of lines) if (l.at === "entry") (l.e.dir ? d++ : f++);
  return `${d} ${d === 1 ? "directory" : "directories"}, ${f} ${f === 1 ? "file" : "files"}`;
}

// size as `ls -h`: 812B, 9.4K, 1.2M
export const short = (n?: number) =>
  n == null ? "" : n < 1024 ? `${n}B` : n < 1 << 20 ? `${(n / 1024).toFixed(1)}K` : n < 1 << 30 ? `${(n / (1 << 20)).toFixed(1)}M` : `${(n / (1 << 30)).toFixed(1)}G`;

// colour as `ls --color`: folders, pictures, pages; the rest plain
export const tint = (e: Entry) => (e.dir ? "d" : e.kind === "image" || e.kind === "video" ? "img" : e.kind === "html" || e.kind === "pdf" ? "web" : "");

// The folders to open, from the root that holds `folder` down to it: each step is the entry of the open listing that
// holds the target. Stops where the next listing is not read yet (the caller reads it and asks again).
export function pathTo(roots: Entry[], got: Map<string, Got>, folder: string): { open: string[]; next?: string } {
  const opened: string[] = [];
  let level: Entry[] = roots;
  for (;;) {
    const hit = level.find((e) => e.dir && under(folder, isListing(got.get(e.path)) ? (got.get(e.path) as Listing).folder : e.path));
    if (!hit) return { open: opened };
    opened.push(hit.path);
    const g = got.get(hit.path);
    if (!isListing(g)) return { open: opened, next: hit.path };
    if (norm(g.folder) === norm(folder)) return { open: opened };
    level = g.entries;
  }
}
