// T3 (the owner, 2026-12-12: "All five"; plan 5061060a s8b): one polite live region for the whole page, so a screen
// reader hears what a click did (WCAG 4.1.3 status messages): an answer saved, a result reviewed, a step or a check started.
let box: HTMLElement | null = null;
export function announce(text: string): void {
  if (!box || !box.isConnected) {
    box = document.createElement("p");
    box.setAttribute("role", "status");
    box.setAttribute("aria-live", "polite");
    box.className = "sr-only";
    document.body.appendChild(box);
  }
  const b = box;
  b.textContent = ""; // the same words twice are read twice
  requestAnimationFrame(() => (b.textContent = text));
}
