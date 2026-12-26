import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { HashRouter } from "react-router";

import { App } from "./App";
import { sampleEpisodes } from "./data/sampleEpisodes";
import "./styles/tokens.css";
import "./styles/base.css";

// The hash router works the same in the browser and inside the iPhone app,
// where the page is loaded from the app itself and has no server for paths.
createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <HashRouter>
      <App source={sampleEpisodes} />
    </HashRouter>
  </StrictMode>,
);
