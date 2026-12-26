import type { Episode } from "../domain/episode";

/**
 * Where the app gets its episodes from. The screens know only this
 * interface, so the bundled samples can be replaced by the server
 * without touching a screen.
 */
export interface EpisodeSource {
  /** True when the episodes are invented samples, so the app can say so. */
  readonly isSample: boolean;
  list(): Promise<Episode[]>;
  get(id: string): Promise<Episode | undefined>;
}
