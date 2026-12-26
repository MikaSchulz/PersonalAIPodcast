import type { Episode } from "../domain/episode";
import type { EpisodeSource } from "./episodeSource";

/** Invented episodes, used until the server can deliver real ones. */
const samples: Episode[] = [
  {
    id: "earworm",
    title: "Warum Lieder im Ohr hängen bleiben",
    question: "Was macht einen Ohrwurm aus, und wie wird man ihn wieder los?",
    minutes: 10,
    keyPoints: [
      "Ein Ohrwurm ist meist nur ein kurzes Stück, oft der Refrain.",
      "Der Kopf wiederholt, was er nicht zu Ende bringen kann.",
      "Das Lied einmal ganz zu hören hilft öfter als Ablenkung.",
    ],
    sourceCount: 5,
    isNew: true,
    createdAt: "2026-01-12T07:00:00Z",
  },
  {
    id: "bread",
    title: "Was in der Kruste passiert",
    question: "Warum duftet frisches Brot, und warum ist das morgen vorbei?",
    minutes: 8,
    keyPoints: [
      "Der Duft entsteht vor allem in der Kruste.",
      "Hitze verbindet Zucker und Eiweiß zu neuen Aromen.",
      "Die Aromen verfliegen, die Krume zieht Wasser aus der Kruste.",
    ],
    sourceCount: 4,
    isNew: false,
    createdAt: "2026-01-10T07:00:00Z",
  },
  {
    id: "container",
    title: "Die Kiste, die den Handel veränderte",
    question: "Wie hat ein Stahlkasten den Welthandel billiger gemacht?",
    minutes: 15,
    keyPoints: [
      "Vor dem Container dauerte das Beladen eines Schiffs Tage.",
      "Einheitliche Maße machten Schiff, Bahn und Lkw austauschbar.",
      "Der Transport wurde so billig, dass Entfernung kaum noch zählt.",
    ],
    sourceCount: 6,
    isNew: false,
    createdAt: "2026-01-08T07:00:00Z",
  },
];

export const sampleEpisodes: EpisodeSource = {
  isSample: true,
  list: async () => samples,
  get: async (id) => samples.find((episode) => episode.id === id),
};
