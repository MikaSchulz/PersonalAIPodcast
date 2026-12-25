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

\* `tdmrep.json` also answered with an error, which counts as unclear.

- ClaudeBot collects training data, Claude-User fetches pages when a person asks for something ([Anthropic](https://support.claude.com/en/articles/8896518)). Anthropic does not document which name its web fetch tool checks. A site that excludes ClaudeBot may mean any use by AI.
- **BBC and Deutsche Welle** forbid automated or AI use in the comments of their `robots.txt`. A program cannot understand that reliably, so they are listed under `never_use` in `config.yaml`.
- **tagesschau.de** reserves its content against AI training, but its comments exempt automated access that only grounds answers in the source, if the source is named and the technical rules are followed. The strict check skips it anyway. Whether documented exceptions are allowed is open and up to the project owner.
