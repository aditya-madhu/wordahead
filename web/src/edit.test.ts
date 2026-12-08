import { describe, it, expect } from "vitest";
import { position, applyWord } from "./edit.ts";
describe("caret-aware editing", () => {
  it("inserts at the end without adding a space", () =>
    expect(applyWord("the ", 4, "gate")).toEqual({
      text: "the gate",
      caret: 8,
      saved: 3,
    }));
  it("replaces an existing suffix", () =>
    expect(applyWord("the gatxx, too", 6, "gate")).toEqual({
      text: "the gate, too",
      caret: 8,
      saved: 0,
    }));
  it("preserves case, apostrophes and punctuation", () =>
    expect(applyWord("I’!\n", 2, "i'll")?.text).toBe("I’ll!\n"));
  it("preserves a following newline", () =>
    expect(applyWord("the g\nhere", 5, "gate")?.text).toBe("the gate\nhere"));
  it("skips selections and invalid words", () => {
    expect(position("apple", 2, 3)).toBeNull();
    expect(applyWord("ap", 2, "zoo")).toBeNull();
  });
  it("bounds outgoing context", () =>
    expect(position("x ".repeat(400) + "li", 802, 802)?.context.length).toBe(
      512,
    ));
});
