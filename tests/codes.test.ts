import { describe, expect, it } from "vitest";
import { CODES, atKey, atScore, byAt, fzf, ghost, ghostWord, isCode, newestPast, optionPick, parse, pastId, type Past } from "../web/src/codes";

// Codes in the Ctrl + Space box (the owner's idea, 2026-12-21): "/r <prompt> can direct start a new session with the
// input prompt", "/p <prompt> start a new plan with input prompt"; pick B "/r @folder <prompt>, with the last folder
// used when @ is left out"; "history search and auto complete like using terminal in linux".
describe("what is typed", () => {
  it("plain text is not a code, so the menu searches tabs as before", () => {
    expect(isCode("plans")).toBe(false);
    expect(parse("start a plan")).toBeNull();
    expect(parse(" /r x")).toBeNull();
  });
  it("/ alone and a code before its space list the codes", () => {
    expect(parse("/")).toEqual({ mode: "list", typed: "" });
    expect(parse("/r")).toEqual({ mode: "list", typed: "r" });
    expect(parse("/zz top")).toEqual({ mode: "list", typed: "zz" });
  });
  it("/r and /p take @folder then the prompt; no @ leaves the folder to the last one used", () => {
    expect(parse("/r fix the login page")).toEqual({ mode: "code", code: "r", at: null, atOpen: false, rest: "fix the login page" });
    expect(parse("/p @cc plan the codes")).toEqual({ mode: "code", code: "p", at: "cc", atOpen: false, rest: "plan the codes" });
    expect(parse("/r @c")).toEqual({ mode: "code", code: "r", at: "c", atOpen: true, rest: "" });
    expect(parse("/r @cc line one\nline two")).toMatchObject({ at: "cc", rest: "line one\nline two" });
  });
  it("an @ later in the prompt is prompt text, not a target", () => {
    expect(parse("/r mail me @home")).toMatchObject({ at: null, rest: "mail me @home" });
    expect(parse("/o @home")).toMatchObject({ code: "o", at: null, rest: "@home" });
  });
  it("/v and /? need no space; !! is the last command again", () => {
    expect(parse("/v")).toMatchObject({ mode: "code", code: "v" });
    expect(parse("/?")).toMatchObject({ mode: "code", code: "?" });
    expect(parse("!!")).toEqual({ mode: "bang" });
  });
  it("every code is listed once with how to type it", () => {
    expect(CODES.map((c) => c.code)).toEqual(["r", "p", "a", "s", "o", "h", "v", "?"]);
    for (const c of CODES) expect(c.use.startsWith("/" + c.code)).toBe(true);
  });
});

describe("@word names a row", () => {
  const folders = [{ n: "cc-tools" }, { n: "cc" }, { n: "phetho tactics" }, { n: "ChoiNao" }];
  it("the same name wins over a name that only starts with it", () => {
    expect(byAt(folders, "cc", (f) => [f.n]).map((x) => [x.row.n, x.hit])).toEqual([["cc", true], ["cc-tools", true], ["phetho tactics", false], ["ChoiNao", false]]);
  });
  it("letter case, - and _ do not count; a name with spaces is filled in as one word", () => {
    expect(atScore("CHOINAO", ["ChoiNao"])).toBe(0);
    expect(atScore("phetho_tac", ["phetho tactics"])).toBe(1);
    expect(atKey("phetho tactics")).toBe("phetho_tactics");
    expect(atScore(atKey("phetho tactics"), ["phetho tactics"])).toBe(0);
  });
  it("no @word names every row; a word in no row names none", () => {
    expect(byAt(folders, "", (f) => [f.n]).every((x) => x.hit)).toBe(true);
    expect(byAt(folders, "zzz", (f) => [f.n]).some((x) => x.hit)).toBe(false);
  });
  it("an id start names its row", () => expect(atScore("9a4d89", ["9a4d89bf12039a00", "Turn preview"])).toBe(1));
});

describe("/a: an option by its number", () => {
  const opts = [{ label: "A. Tab fills" }, { label: "B. Tab picks" }];
  it("a number picks that option", () => expect(optionPick("2", opts)).toEqual({ labels: ["B. Tab picks"] }));
  it("other text is a typed answer", () => { expect(optionPick("use A", opts)).toBeNull(); expect(optionPick("2 because", opts)).toBeNull(); });
  it("a number with no option is refused, never sent as text", () => expect(optionPick("3", opts)).toEqual({ error: "no option 3: the question has 2" }));
  it("two numbers only where the question takes more than one", () => {
    expect(optionPick("1, 2", opts)).toEqual({ error: "this question takes one option" });
    expect(optionPick("1, 2", opts, true)).toEqual({ labels: ["A. Tab fills", "B. Tab picks"] });
  });
  it("a question without options takes a number as text", () => expect(optionPick("2", [])).toBeNull());
});

describe("history", () => {
  const past: Past[] = [
    { id: "1", text: "/r @cc fix the inbox count", target: "session in cc", at: "2026-12-20T10:00:00Z" },
    { id: "2", text: "/r @cc fix the town tags", target: "session in cc", at: "2026-12-21T10:00:00Z" },
    { id: "3", text: "/o Phe Tho", target: "project", at: "2026-12-21T09:00:00Z" },
  ];
  it("the grey suggestion is the newest command that starts the same way", () => {
    expect(ghost("/r @cc fix", past)).toBe(" the town tags");
    expect(ghost("/R @CC FIX the inbox", past)).toBe(" count");
    expect(ghost("/o", past)).toBe(" Phe Tho");
  });
  it("no suggestion for plain text, for a full command or with no match", () => {
    expect(ghost("fix", past)).toBe("");
    expect(ghost("/o Phe Tho", past)).toBe("");
    expect(ghost("/s", past)).toBe("");
    expect(ghost("", past)).toBe("");
  });
  it("Ctrl + Right takes one word of it", () => { expect(ghostWord(" the town tags")).toBe(" the"); expect(ghostWord("tags")).toBe("tags"); });
  it("newest first", () => expect(newestPast(past).map((p) => p.id)).toEqual(["2", "3", "1"]));
  it("one record per command text, an id safe for thousands of texts", () => {
    expect(pastId("/r x")).toBe(pastId("/r x"));
    const ids = new Set<string>();
    for (let i = 0; i < 5000; i++) { const id = pastId(`/r @cc task number ${i} ${"é".repeat(i % 7)}`); expect(id).toMatch(/^c[0-9a-f]{8}[0-9a-z]+$/); ids.add(id); }
    expect(ids.size).toBe(5000);
  });
  it("fzf search words: fuzzy, 'exact, ^start, end$, !without", () => {
    const t = "/r @cc fix the town tags";
    expect(fzf(t, "fxtwn")).toBe(true);
    expect(fzf(t, "'town")).toBe(true);
    expect(fzf(t, "'twn")).toBe(false);
    expect(fzf(t, "^/r tags$")).toBe(true);
    expect(fzf(t, "^/o")).toBe(false);
    expect(fzf(t, "town !inbox")).toBe(true);
    expect(fzf(t, "!town")).toBe(false);
    expect(fzf(t, "")).toBe(true);
    expect(fzf(t, "TOWN")).toBe(true);
  });
});

describe("/? help", () => {
  it("every code has an example that is that code", () => {
    for (const c of CODES) {
      const p = parse(c.eg);
      expect(c.args ? parse(c.eg + " ") ?? p : p, c.eg).toMatchObject({ mode: "code", code: c.code });
    }
  });
});
