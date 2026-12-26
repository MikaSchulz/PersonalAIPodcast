import { useLocation, useNavigate, useParams } from "react-router";

import { Cover } from "../components/Cover";
import type { EpisodeSource } from "../data/episodeSource";
import { useLoad } from "../data/useLoad";
import { texts } from "../texts";

/** One episode: what it is about and what should stay with the listener. */
export function EpisodePage({ source }: { source: EpisodeSource }) {
  const { id = "" } = useParams();
  const navigate = useNavigate();
  const location = useLocation();
  // Opened directly there is nothing to go back to, so back leads to the start screen.
  const back = () => (location.key === "default" ? navigate("/") : navigate(-1));
  const episode = useLoad(() => source.get(id), id);
  return (
    <main className="screen">
      <button className="back" aria-label={texts.episode.back} onClick={back}>
        ‹
      </button>
      {episode.state === "loading" && <p className="mute">{texts.loading}</p>}
      {episode.state === "failed" && <p role="alert">{texts.episode.failed}</p>}
      {episode.state === "ready" && !episode.value && (
        <p className="card empty mute">{texts.episode.missing}</p>
      )}
      {episode.state === "ready" && episode.value && (
        <>
          <Cover episode={episode.value} big />
          <h1 style={{ fontSize: "var(--fs-head)", margin: "var(--sp-4) 0 var(--sp-2)" }}>
            {episode.value.title}
          </h1>
          <p>{episode.value.question}</p>
          <p className="mute small" style={{ margin: "var(--sp-2) 0 var(--sp-4)" }}>
            {texts.minutes(episode.value.minutes)},{" "}
            {texts.episode.sources(episode.value.sourceCount)}
          </p>
          <button className="cta" disabled>
            {texts.episode.play}
          </button>
          <p className="mute note" style={{ margin: "var(--sp-2) var(--sp-1) 0" }}>
            {texts.episode.playSoon}
          </p>
          <h2>{texts.episode.keyPoints}</h2>
          <ol className="rows keypoints">
            {episode.value.keyPoints.map((point) => (
              <li key={point}>{point}</li>
            ))}
          </ol>
        </>
      )}
    </main>
  );
}
