import { Route, Routes } from "react-router";

import { TabBar } from "./components/TabBar";
import type { EpisodeSource } from "./data/episodeSource";
import { EpisodePage } from "./screens/EpisodePage";
import { Listen } from "./screens/Listen";
import { Placeholder } from "./screens/Placeholder";
import { texts } from "./texts";

/** The whole app: the current screen above, the tab bar below. */
export function App({ source }: { source: EpisodeSource }) {
  return (
    <div className="shell">
      <Routes>
        <Route path="/" element={<Listen source={source} />} />
        <Route path="/folge/:id" element={<EpisodePage source={source} />} />
        <Route
          path="/serien"
          element={<Placeholder title={texts.series.title} text={texts.series.empty} />}
        />
        <Route
          path="/gemerkt"
          element={<Placeholder title={texts.marked.title} text={texts.marked.empty} />}
        />
        <Route path="*" element={<Placeholder title={texts.tabs.listen} text={texts.notFound} />} />
      </Routes>
      <TabBar />
    </div>
  );
}
