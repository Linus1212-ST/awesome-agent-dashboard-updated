// The trash on the page (the owner, 2026-12-15: "Xoá mềm có thùng rác 7 ngày cho các bảng moneyEntries, plans, records,
// inbox"; "có option xóa vĩnh viễn"): which writes a delete sends.
import { beforeEach, describe, expect, it, vi } from "vitest";

const sent: { coll: string; writes: unknown[] }[] = [];
const money: { paths: string[]; o: unknown }[] = [];
vi.mock("../web/src/firebase", () => ({ db: {} }));
vi.mock("../web/src/moneyData", () => ({ deleteMoney: async (paths: string[], o: unknown) => void money.push({ paths, o }) }));
vi.mock("../web/src/fs", async () => {
  const real = await vi.importActual<Record<string, unknown>>("../web/src/fs");
  return {
    ...real,
    getDoc: async () => ({ exists: () => false }),
    setDoc: async () => undefined,
    writeBatch: () => {
      const writes: unknown[] = [];
      return {
        set: (r: { path: string }, d: unknown) => void writes.push({ op: "set", path: r.path, d }),
        delete: (r: { path: string }, o: unknown = {}) => void writes.push({ op: "delete", path: r.path, ...(o as object) }),
        commit: async () => void sent.push({ coll: "", writes }),
      };
    },
  };
});

const { deleteRecords, inTrash } = await import("../web/src/links");

beforeEach(() => {
  sent.length = 0;
  money.length = 0;
});

describe("trash", () => {
  it("puts a plan and its linked records in one trash entry", async () => {
    await deleteRecords(["plans/p1", "planSteps/s1", "inbox/i1"], { label: "My plan" });
    const deletes = sent.flatMap((b) => b.writes as { op: string; path: string; trash?: string; forever?: boolean }[]).filter((w) => w.op === "delete");
    expect(deletes.map((w) => w.path)).toEqual(["plans/p1", "planSteps/s1", "inbox/i1"]);
    const ids = new Set(deletes.map((w) => w.trash));
    expect(ids.size).toBe(1);
    expect([...ids][0]).toMatch(/^[a-z0-9]{20}$/);
    expect(deletes.some((w) => w.forever)).toBe(false);
  });

  it("deletes forever when asked, with no trash id", async () => {
    await deleteRecords(["records/r1"], { forever: true });
    const w = (sent[0].writes as { forever?: boolean; trash?: string }[])[0];
    expect(w.forever).toBe(true);
    expect(w.trash).toBeUndefined();
  });

  it("sends money to the Firestore trash", async () => {
    await deleteRecords(["moneyEntries/m1"], { label: "m" });
    expect(money).toHaveLength(1);
    expect((money[0].o as { trash?: string }).trash).toMatch(/^[a-z0-9]{20}$/);
  });

  it("leaves other records as before", async () => {
    expect(inTrash(["commands/c1", "commands/c2"])).toBe(false);
    expect(inTrash(["sessions/s", "plans/p"])).toBe(true);
  });
});
