import { expect, it } from "vitest";
import { recentWords, applyWord } from "./edit";
import { makeRounds } from "./trial";
it("keeps the most recent casing and ignores duplicate terms", () =>
  expect(recentWords("ZoneCast build ZoneCast ")).toEqual([
    "ZoneCast",
    "build",
  ]));
it("completes a mixed-case word without eating punctuation", () =>
  expect(applyWord("ZoXX, later", 2, "ZoneCast")?.text).toBe(
    "ZoneCast, later",
  ));
it("counterbalances passages independently of conditions", () => {
  const a = makeRounds(true, 0, 0),
    b = makeRounds(true, 1, 0),
    c = makeRounds(true, 0, 1);
  expect(a.map((x) => x.target)).toEqual(b.map((x) => x.target));
  expect(a[0].model).not.toBe(b[0].model);
  expect(a[0].target).not.toBe(c[0].target);
  expect(new Set(b.map((x) => x.model)).size).toBe(3);
  expect(makeRounds(false, 0, 0)).toHaveLength(2);
});
