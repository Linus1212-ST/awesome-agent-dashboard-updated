// The file viewer's folder tree (the owner, 2026-12-15: "left tree only, make it as linux, no big images icons so
// performance is most optimal"): plain text guides as `tree`, folders read only when opened, the open file's folder found.
import { describe, expect, it } from "vitest";
import { type Got, guide, pathTo, short, tally, tint, treeLines } from "../web/src/treeLines";

const root = { name: "K:\\Projects", path: "K:\\Projects", dir: true };
const got = new Map<string, Got>([
  ["K:\\Projects", { folder: "K:\\Projects", parent: null, entries: [
    { name: "app", path: "K:\\Projects\\app", dir: true },
    { name: "docs", path: "K:\\Projects\\docs", dir: true },
    { name: "README.md", path: "K:\\Projects\\README.md", dir: false, size: 812, kind: "md" },
  ] }],
  ["K:\\Projects\\app", { folder: "K:\\Projects\\app", parent: "K:\\Projects", entries: [
    { name: "main.go", path: "K:\\Projects\\app\\main.go", dir: false, size: 9604, kind: "text" },
    { name: "shot.png", path: "K:\\Projects\\app\\shot.png", dir: false, size: 2_200_000, kind: "image" },
  ], more: 3 }],
]);
const draw = (open: string[], find = "") =>
  treeLines([root], got, new Set(open), find).map((l) => guide(l) + (l.at === "note" ? l.text : l.e.name + (l.e.dir ? "/" : "")));

describe("file tree", () => {
  it("draws the guides as Linux tree", () => {
    expect(draw(["K:\\Projects", "K:\\Projects\\app"])).toEqual([
      "K:\\Projects/",
      "├── app/",
      "│   ├── main.go",
      "│   ├── shot.png",
      "│   └── 3 more not shown",
      "├── docs/",
      "└── README.md",
    ]);
  });
  it("shows loading for an open folder not read yet, and no lines for a closed one", () => {
    expect(draw(["K:\\Projects", "K:\\Projects\\docs"])).toEqual(["K:\\Projects/", "├── app/", "├── docs/", "│   └── loading", "└── README.md"]);
    expect(draw([])).toEqual(["K:\\Projects/"]);
  });
  it("a closed folder that was read tells how many entries it holds", () => {
    const app = treeLines([root], got, new Set(["K:\\Projects"])).find((l) => l.at === "entry" && l.e.name === "app");
    expect(app && app.at === "entry" && app.count).toBe(5);
  });
  it("find keeps folders and the matching files only", () => {
    expect(draw(["K:\\Projects", "K:\\Projects\\app"], ".png")).toEqual(["K:\\Projects/", "├── app/", "│   ├── shot.png", "│   └── 3 more not shown", "└── docs/"]);
  });
  it("counts and sizes as tree and ls -h, colours as ls --color", () => {
    expect(tally(treeLines([root], got, new Set(["K:\\Projects"])))).toBe("3 directories, 1 file");
    expect([short(812), short(9604), short(2_200_000)]).toEqual(["812B", "9.4K", "2.1M"]);
    expect(tint({ name: "a", path: "a", dir: true })).toBe("d");
    expect(tint({ name: "a.png", path: "a.png", dir: false, kind: "image" })).toBe("img");
  });
  it("opens every folder down to the open file's folder, one read at a time", () => {
    expect(pathTo([root], new Map(), "K:\\Projects\\app")).toEqual({ open: ["K:\\Projects"], next: "K:\\Projects" });
    expect(pathTo([root], got, "k:/projects/app/")).toEqual({ open: ["K:\\Projects", "K:\\Projects\\app"] });
    expect(pathTo([root], got, "D:\\other")).toEqual({ open: [] });
  });
});
