import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router";
import { expect, test } from "vitest";

import { App } from "./App";
import type { EpisodeSource } from "./data/episodeSource";
import { sampleEpisodes } from "./data/sampleEpisodes";
import { texts } from "./texts";

const show = (source: EpisodeSource, path = "/") =>
  render(
    <MemoryRouter initialEntries={[path]}>
      <App source={source} />
    </MemoryRouter>,
  );

test("the start screen lists the episodes, newest first, and says they are samples", async () => {
  show(sampleEpisodes);
  await screen.findByText("Was in der Kruste passiert");
  const titles = screen
    .getAllByRole("link")
    .map((link) => link.querySelector(".title")?.textContent)
    .filter(Boolean);
  expect(titles[0]).toBe("Warum Lieder im Ohr hängen bleiben");
  expect(titles).toHaveLength(3);
  expect(screen.getByText(texts.listen.sample)).toBeInTheDocument();
});

test("tapping an episode opens it with its key points", async () => {
  show(sampleEpisodes);
  await userEvent.click(await screen.findByText("Was in der Kruste passiert"));
  expect(await screen.findByText("Der Duft entsteht vor allem in der Kruste.")).toBeInTheDocument();
  expect(screen.getByText("8 Min, 4 Quellen")).toBeInTheDocument();
});

test("an empty source shows the empty text and no sample note", async () => {
  show({ isSample: false, list: async () => [], get: async () => undefined });
  expect(await screen.findByText(texts.listen.empty)).toBeInTheDocument();
  expect(screen.queryByText(texts.listen.sample)).not.toBeInTheDocument();
});

test("a source that fails shows the error text", async () => {
  show({
    isSample: false,
    list: () => Promise.reject(new Error("offline")),
    get: async () => undefined,
  });
  expect(await screen.findByRole("alert")).toHaveTextContent(texts.failed);
});

test("an unknown episode says that it is gone", async () => {
  show(sampleEpisodes, "/folge/nope");
  expect(await screen.findByText(texts.episode.missing)).toBeInTheDocument();
});

test("the tab bar leads to the other areas", async () => {
  show(sampleEpisodes);
  await userEvent.click(screen.getByRole("link", { name: texts.tabs.series }));
  expect(screen.getByText(texts.series.empty)).toBeInTheDocument();
});
