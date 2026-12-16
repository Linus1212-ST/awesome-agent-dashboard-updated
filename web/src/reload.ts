export const reloadForNewDeploy = () => {
  const k = "aad.chunkReload", last = Number(sessionStorage.getItem(k) || 0);
  if (Date.now() - last < 60_000) return false;
  sessionStorage.setItem(k, String(Date.now())); location.reload(); return true;
};
export const isStaleChunk = (e: unknown) => /valid JavaScript MIME type|dynamically imported module|Importing a module script failed|error loading dynamically imported/i.test(String((e as Error)?.message ?? e));
