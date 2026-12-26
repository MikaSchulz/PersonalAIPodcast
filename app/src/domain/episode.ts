/** An episode as the app shows it. Mirrors what the server will return. */
export interface Episode {
  id: string;
  title: string;
  /** The question the episode answers, shown under the title. */
  question: string;
  minutes: number;
  /** What should stay with the listener, in the order of the episode. */
  keyPoints: string[];
  sourceCount: number;
  /** True until the listener has opened the episode once. */
  isNew: boolean;
  /** ISO 8601 time the episode was finished. */
  createdAt: string;
}

/** Newest first: what was finished last is what the listener looks for. */
export function newestFirst(episodes: readonly Episode[]): Episode[] {
  return [...episodes].sort((a, b) => b.createdAt.localeCompare(a.createdAt));
}

const coverColours = ["#7a1f2b", "#1f3f7a", "#1f6b4f", "#6b3f1f", "#4a2b7a", "#1f5f6b"];

/** A stable cover colour per episode, until real cover art exists. */
export function coverColour(id: string): string {
  let sum = 0;
  for (const char of id) sum = (sum * 31 + char.charCodeAt(0)) % 9973;
  return coverColours[sum % coverColours.length];
}
