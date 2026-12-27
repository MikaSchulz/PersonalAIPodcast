# Decisions

Key decisions as Architecture Decision Records (ADRs): short, numbered, with reasons.

A decision belongs here if it is hard to change later, or if someone would ask a year from now why it is this way. Everything else goes in the issue.

| No. | Decision | Status |
| --- | --- | --- |
| [0001](0001-record-decisions.md) | Record decisions as ADRs | accepted |
| [0002](0002-web-app-on-cloud-run.md) | Web app on Cloud Run | accepted |
| [0003](0003-claude-api-with-fixed-steps.md) | Claude API with fixed steps instead of an agent in a sandbox | accepted, order of steps changed by 0016, personal login for tests allowed by 0028 |
| [0004](0004-keep-current-google-voice.md) | Keep the current Google voice, replaceable | accepted, refined by 0031 |
| [0005](0005-tasks-in-github-issues.md) | Tasks in GitHub issues and milestones | accepted |
| [0006](0006-episodes-in-a-private-bucket.md) | Store episodes in a private bucket and play them in our own app | accepted, Google Drive until then dropped by 0026, audio quality changed by 0031 |
| [0007](0007-iphone-app-with-capacitor.md) | Package the web app as an iPhone app with Capacitor | accepted |
| [0008](0008-structured-knowledge-rag-later.md) | Store research in a structured way, add RAG when it pays off | accepted |
| [0009](0009-guardrails-for-stored-data.md) | Guardrails for stored content and personal data | accepted |
| [0010](0010-knowledge-expires.md) | Stored knowledge expires, listening history avoids repetition | accepted, amended by 0016 and 0019 |
| [0011](0011-free-wish-fixed-order.md) | Free wish, fixed order | accepted |
| [0012](0012-stronger-model-where-it-counts.md) | Use the stronger model only where it counts | accepted, search changed by 0018 |
| [0013](0013-produce-on-own-computer-first.md) | Produce episodes on the owner's computer until the app exists | accepted, API key replaced by 0014, place by 0022 |
| [0014](0014-sign-in-without-a-stored-key.md) | Sign in to Claude without a stored key | accepted, second sign-in for tests added by 0028 |
| [0015](0015-firestore-as-database.md) | Firestore as the database | accepted |
| [0016](0016-work-like-an-editorial-team.md) | Work like an editorial team, with a research loop and a final edit | accepted |
| [0017](0017-exceptions-need-written-permission.md) | Opt-outs stay strict, exceptions need written permission | accepted |
| [0018](0018-cheaper-model-searches.md) | The cheaper model searches, the stronger one plans and chooses | accepted |
| [0019](0019-series-grow-episode-by-episode.md) | Series grow episode by episode | accepted |
| [0020](0020-no-sites-for-private-use-only.md) | Sites that allow private use only are left out | accepted, made more precise by 0021 |
| [0021](0021-nothing-against-us-is-enough.md) | A source needs no explicit permission if nothing stands against our use | accepted |
| [0022](0022-episodes-as-cloud-run-jobs.md) | Produce episodes as Cloud Run jobs in Belgium | accepted, test of a new image and start of Firestore changed by 0036 |
| [0023](0023-one-program-with-saved-steps.md) | One program that runs saved steps in order | accepted, module for Claude split by 0028 |
| [0024](0024-structurizr-for-the-architecture.md) | Structurizr as the one source for the architecture | accepted |
| [0025](0025-diagrams-on-github-pages.md) | Show the diagrams on GitHub Pages | accepted |
| [0026](0026-remove-the-daily-podcast-now.md) | Remove the old daily podcast now, keep the voice | accepted |
| [0027](0027-no-state-controlled-media-or-summarisers.md) | Media controlled by a state and sites that only summarise others are left out | accepted |
| [0028](0028-ai-access-behind-a-port.md) | Exchangeable access to the AI, with local tests on the Claude plan | accepted |
| [0029](0029-overviews-go-deep-on-a-few-stories.md) | Overviews tell a few stories in depth and the rest as short news | proposed |
| [0030](0030-storyboard-first-checker-marks-writer-repairs.md) | Storyboard first, the checker only marks, the writer repairs | proposed |
| [0031](0031-voice-line-by-line-join-ourselves.md) | Voice dialogues line by line and join the episode ourselves | accepted |
| [0036](0036-google-cloud-set-up-with-terraform.md) | Set up Google Cloud with Terraform from this repo, with a free check after every update | accepted |
| [0037](0037-pieces-written-by-a-private-guide.md) | Write an episode as short pieces, each by the listener's private writing guide | proposed |
| [0038](0038-fact-sheet-and-rules-per-piece.md) | Join the sources in a fact sheet, and pick the rules for an order by the listener's values | proposed |

**New decision:** copy [template.md](template.md), take the next number, open a pull request with status "proposed" and add it to this list. Only the human sets "accepted", or Claude after the human's explicit yes.

**Changed your mind:** accepted decisions are not rewritten. A new one replaces the old one, and the old one gets the status "superseded by NNNN".
