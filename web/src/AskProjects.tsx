import { Section } from "./Section";

// Way 2 of the owner's auto discovery (2026-12-22, review a35f6191: "A. Chips in the Start box + #project in /r"): the
// projects a free session asks. A pressed project is named first in the session's project map and its best matching KB
// records go with the first message (bridge projects.py); the session stays free and real work stays inside each
// project. Folded on every open (the owner: "this default collapsed"); the header tells what is picked while folded.
export const askHead = (picked: string[], projects: { id: string; name: string }[]) =>
  picked.length ? picked.map((id) => projects.find((p) => p.id === id)?.name ?? id).join(", ") : "none";

export function AskProjects({ projects, picked, onChange }: { projects: { id: string; name: string }[]; picked: string[]; onChange: (ids: string[]) => void }) {
  const rows = [...projects].sort((a, b) => a.name.toLowerCase().localeCompare(b.name.toLowerCase()));
  return (
    <div className="ask-projects" data-ask-projects>
      <Section id="start.ask" title={`Ask projects (${picked.length})`} extra={askHead(picked, projects)} shut>
        <div className="ask-chips" role="group" aria-label="Projects this session asks">
          {rows.map((p) => {
            const on = picked.includes(p.id);
            return (
              <button key={p.id} type="button" role="checkbox" aria-checked={on} className={on ? "chip on" : "chip"}
                onClick={() => onChange(on ? picked.filter((x) => x !== p.id) : [...picked, p.id])}>{p.name}</button>
            );
          })}
        </div>
        <p className="muted small guide">The session stays free: it reads these projects' knowledge bases, read-only.</p>
      </Section>
    </div>
  );
}
