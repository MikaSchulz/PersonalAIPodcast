# Decisions

Key decisions as Architecture Decision Records (ADRs): short, numbered, with reasons.

A decision belongs here if it is hard to change later, or if someone would ask a year from now why it is this way. Everything else goes in the issue.

| No. | Decision | Status |
| --- | --- | --- |
| [0001](0001-record-decisions.md) | Record decisions as ADRs | accepted |
| [0002](0002-web-app-on-cloud-run.md) | Web app on Cloud Run | accepted |
| [0003](0003-claude-api-with-fixed-steps.md) | Claude API with fixed steps instead of an agent in a sandbox | proposed |
| [0004](0004-keep-current-google-voice.md) | Keep the current Google voice, replaceable | accepted |
| [0005](0005-tasks-in-github-issues.md) | Tasks in GitHub issues and milestones | proposed |
| [0006](0006-episodes-in-a-private-bucket.md) | Store episodes in a private bucket and play them in our own app | proposed |
| [0007](0007-iphone-app-with-capacitor.md) | Package the web app as an iPhone app with Capacitor | proposed |
| [0008](0008-structured-knowledge-rag-later.md) | Store research in a structured way, add RAG when it pays off | proposed |
| [0009](0009-guardrails-for-stored-data.md) | Guardrails for stored content and personal data | proposed |
| [0010](0010-knowledge-expires.md) | Stored knowledge expires, listening history avoids repetition | proposed |
| [0011](0011-free-wish-fixed-order.md) | Free wish, fixed order | proposed |

**New decision:** copy [template.md](template.md), take the next number, open a pull request with status "proposed" and add it to this list. Only the human sets "accepted", or Claude after the human's explicit yes.

**Changed your mind:** accepted decisions are not rewritten. A new one replaces the old one, and the old one gets the status "superseded by NNNN".
