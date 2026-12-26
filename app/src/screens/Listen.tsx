import { Link } from "react-router";

import { Cover } from "../components/Cover";
import type { EpisodeSource } from "../data/episodeSource";
import { useLoad } from "../data/useLoad";
import { newestFirst } from "../domain/episode";
import { texts } from "../texts";

/** Start screen: every finished episode, newest first. */
export function Listen({ source }: { source: EpisodeSource }) {
  const episodes = useLoad(() => source.list(), "list");
  return (
    <main className="screen">
      <h1>{texts.listen.title}</h1>
      {episodes.state === "loading" && <p className="mute">{texts.loading}</p>}
      {episodes.state === "failed" && <p role="alert">{texts.failed}</p>}
      {episodes.state === "ready" && episodes.value.length === 0 && (
        <p className="card empty mute">{texts.listen.empty}</p>
      )}
      {episodes.state === "ready" && episodes.value.length > 0 && (
        <ul className="rows">
          {newestFirst(episodes.value).map((episode) => (
            <li key={episode.id}>
              <Link className="episode-row" to={`/folge/${episode.id}`}>
                <Cover episode={episode} />
                <span>
                  <span className="title">{episode.title}</span>
                  <span className="mute small">{texts.minutes(episode.minutes)}</span>
                </span>
                {episode.isNew && <span className="badge">{texts.listen.isNew}</span>}
              </Link>
            </li>
          ))}
        </ul>
      )}
      {source.isSample && (
        <p className="mute note" style={{ margin: "var(--sp-3) var(--sp-1) 0" }}>
          {texts.listen.sample}
        </p>
      )}
    </main>
  );
}
