import { expect, test } from "vitest";

import { coverColour, newestFirst, type Episode } from "./episode";

const episode = (id: string, createdAt: string): Episode => ({
  id,
  title: id,
  question: "",
  minutes: 10,
  keyPoints: [],
  sourceCount: 0,
  isNew: false,
  createdAt,
});

test("the newest episode comes first and the input stays as it was", () => {
  const input = [episode("old", "2026-01-01T00:00:00Z"), episode("new", "2026-01-03T00:00:00Z")];
  expect(newestFirst(input).map((e) => e.id)).toEqual(["new", "old"]);
  expect(input.map((e) => e.id)).toEqual(["old", "new"]);
});

test("an episode keeps its cover colour", () => {
  expect(coverColour("bread")).toBe(coverColour("bread"));
  expect(coverColour("bread")).toMatch(/^#[0-9a-f]{6}$/);
});
