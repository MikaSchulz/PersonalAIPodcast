import { coverColour, type Episode } from "../domain/episode";

/** Placeholder cover: a colour per episode and the first letter of its title. */
export function Cover({ episode, big = false }: { episode: Episode; big?: boolean }) {
  return (
    <div
      className={big ? "cover big" : "cover"}
      style={{ background: coverColour(episode.id) }}
      aria-hidden="true"
    >
      {episode.title.charAt(0)}
    </div>
  );
}
