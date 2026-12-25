# Which news sites can be used

Checked on 25 December 2026 from the owner's computer, by reading `robots.txt` and `/.well-known/tdmrep.json` of each site. Sites change their rules, so the program checks them again in every run. This is not legal advice.

**Why this was checked:** in the first real run, 9 of 11 pages had to be skipped and the run stopped. The check judged correctly by its rules: it skips a site if any of Anthropic's bots is excluded or the rules cannot be read ([decision 0009](decisions/0009-guardrails-for-stored-data.md)).

| Result | Sites |
| --- | --- |
| **No exclusion found** | zdfheute.de, deutschlandfunk.de, taz.de, euronews.com, correctiv.org, news.un.org, bundesregierung.de, bsi.bund.de, computerbase.de, ccc.de, krebsonsecurity.com, schneier.com, thehackernews.com, fortune.com, de.wikipedia.org |
| **Only ClaudeBot excluded** | orf.at, srf.ch, rnd.de, tagesspiegel.de, chip.de, darkreading.com, tagesschau.de*, sportschau.de*, mdr.de* |
| **ClaudeBot and others excluded, but not Claude-User** | n-tv.de, t3n.de, techcrunch.com, aljazeera.com, handelsblatt.com, wiwo.de |
| **Claude-User or every bot excluded too** | apnews.com, faz.net, france24.com, heise.de, nbcnews.com, npr.org, spiegel.de, theguardian.com, theverge.com, wired.com, zeit.de, theregister.com |
| **Rules could not be read (status 403)** | netzpolitik.org, welt.de, capital.de, stern.de |
| **Excluded in words** | bbc.co.uk, dw.com |

Not checked yet, but on the list in `config.yaml` that the program checks before each search: cnn.com, nytimes.com, reuters.com, sueddeutsche.de, washingtonpost.com.

\* `tdmrep.json` also answered with an error, which counts as unclear.

- ClaudeBot collects training data, Claude-User fetches pages when a person asks for something ([Anthropic](https://support.claude.com/en/articles/8896518)). Anthropic does not document which name its web fetch tool checks. A site that excludes ClaudeBot may mean any use by AI.
- **BBC and Deutsche Welle** forbid automated or AI use in the comments of their `robots.txt`. A program cannot understand that reliably, so they are listed under `never_use` in `config.yaml`.
- **tagesschau.de, sportschau.de and mdr.de** block ClaudeBot and reserve their content against AI training. Their [robots.txt](https://www.tagesschau.de/robots.txt) (as of 19 May 2026) says that this "does not apply to automated access for the sole purpose of" retrieval-augmented generation or grounding, if the access follows the technical directives of the file and the original source is named.

## Exceptions

A site that blocks us is only used if it permits our use in writing ([decision 0017](decisions/0017-exceptions-need-written-permission.md)). **There is no exception so far.** The Tagesschau came closest and stays closed until these points are settled:

| Condition | State |
| --- | --- |
| The access follows the rules for bots | **Open.** The rules block ClaudeBot. Anthropic does not document under which name its fetch tool opens pages |
| Grounding is the only purpose | **Open.** Keeping claims for later episodes ([0008](decisions/0008-structured-knowledge-rag-later.md)) may go beyond it |
| The source is named | Can be met in the script and the episode description, not built yet |
| Our own check can read the rules | No. `tdmrep.json` answered with status 500 |

Ways to settle them: ask the editors, whose contact is in the file, or let the fetch tool open a page on our own server and look at the name it uses.
