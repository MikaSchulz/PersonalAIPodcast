/** Every text the listener reads, in one place. The interface is German. */
export const texts = {
  tabs: { listen: "Hören", series: "Serien", marked: "Gemerkt" },
  listen: {
    title: "Hören",
    empty: "Noch keine Folgen. Sobald eine fertig ist, steht sie hier.",
    isNew: "Neu",
    sample: "Beispielfolgen. Die App ist noch nicht mit dem Server verbunden.",
  },
  episode: {
    back: "Zurück",
    play: "Anhören",
    playSoon: "Abspielen folgt im nächsten Schritt.",
    keyPoints: "Das bleibt hängen",
    sources: (count: number) => (count === 1 ? "1 Quelle" : `${count} Quellen`),
    missing: "Diese Folge gibt es nicht mehr.",
    failed: "Die Folge konnte nicht geladen werden.",
  },
  series: { title: "Serien", empty: "Serien folgen in einem späteren Schritt." },
  marked: { title: "Gemerkt", empty: "Gemerkte Stellen folgen in einem späteren Schritt." },
  minutes: (count: number) => `${count} Min`,
  loading: "Lädt",
  failed: "Die Folgen konnten nicht geladen werden.",
  notFound: "Diese Seite gibt es nicht.",
} as const;
