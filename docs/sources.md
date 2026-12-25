# Which sources can be used

This is not legal advice. It covers private use by one listener. Before anyone else uses the app or hears episodes, all of it has to be checked again ([decision 0009](decisions/0009-guardrails-for-stored-data.md)).

## Open feeds

Every episode is offered the newest titles of these feeds, in addition to the listener's own. They are set in `config.yaml` under `open_feeds`.

A site gets on the list if

1. its rules for bots (`robots.txt`, `tdmrep.json`) do not exclude us and a sample article could be read,
2. nothing we found in its terms stands against reading it automatically and noting claims in our own words, and
3. its feed works.

Checked on 25 December 2026 from the owner's computer: about 170 sites by a script, and the terms of about 45 of them by a search through their legal pages. **"Nothing found" is not a permission** ([decision 0021](decisions/0021-nothing-against-us-is-enough.md)), and a clause may have been missed. The rules for bots are checked again in every run, the terms are not.

| Terms | Sites |
| --- | --- |
| **Free licence** | globalvoices.org ([CC BY 3.0](https://globalvoices.org/about/global-voices-attribution-policy/)), eff.org (CC BY 4.0), opendemocracy.net ([mostly Creative Commons](https://www.opendemocracy.net/en/syndication/), stated per article), troyhunt.com (CC BY 4.0), [360info.org](https://360info.org/about-us/terms-of-use/) (CC BY 4.0), [scidev.net](https://www.scidev.net/content/media.html) (CC BY) |
| **Licence without changes or commercial use** | propublica.org (CC BY-NC-ND 3.0), carbonbrief.org (CC BY-NC-ND 4.0). We take facts, not texts |
| **Not commercial** | taz.de (reserves commercial text and data mining), [agenciabrasil.ebc.com.br](https://www.ebc.com.br/termos-de-uso-e-condicoes-gerais-do-portal-da-ebc) (free with the source named) |
| **Excerpts allowed with the source named** | notesfrompoland.com ([terms](https://notesfrompoland.com/terms-of-use/)) |
| **Press releases, free for editorial use** | presseportal.de ([terms](https://www.presseportal.de/nutzungsbedingungen)). The sender speaks for itself, so its claims are named as such and never count as independent evidence |
| **Automatic access only forbidden where the rules for bots say so** | blog.google ([terms](https://policies.google.com/terms)) |
| **Forbids training AI, which we do not do** | rferl.org |
| **Legal pages searched, no clause found** | correctiv.org, kurier.at, uebermedien.de, scinexx.de, bellingcat.com, computerbase.de, krebsonsecurity.com, schneier.com, therecord.media, thehackernews.com |
| **Only an imprint or a copyright notice found** | codecentric.de, legal-tech.de, ben-morris.com, architectelevator.com, microservices.io, taosecurity.blogspot.com |
| **No terms found at all** | verraes.net, isc.sans.edu, cyberscoop.com, blog.qualys.com, tldrsec.com |
| **Public bodies and associations, keyword search only** | bundestag.de, destatis.de, bundesbank.de, ecb.europa.eu, nasa.gov, wid.cert-bund.de, ccc.de |

**Left out because they allow private use only or forbid copying** ([decision 0020](decisions/0020-no-sites-for-private-use-only.md)): zdfheute.de ([terms](https://www.zdf.de/nutzungsbedingungen)), deutschlandfunk.de, deutschlandfunkkultur.de and deutschlandfunknova.de ([terms](https://www.deutschlandfunk.de/nutzungsbedingungen-102.html)), euronews.com ([terms](https://www.euronews.com/terms-and-conditions)), pbs.org ([terms](https://www.pbs.org/about/about-pbs/terms-of-use/)), grahamcluley.com ([terms](https://grahamcluley.com/about/website-terms-conditions/)), securelist.com ([terms](https://securelist.com/terms-of-use/)), microsoft.com ([terms](https://www.microsoft.com/en-us/legal/terms-of-use), this also leaves out its documentation), exploit-db.com ([terms](https://www.exploit-db.com/terms)), kb.cert.org (if the [terms of its institute](https://www.sei.cmu.edu/legal/) apply to it, which is not clear) and mongabay.com (free licence, but changes and translations need consent, [terms](https://news.mongabay.com/copyright/creative-commons/)). Their rules for bots let us in, and their terms say nothing about AI. But most of them forbid copying, changing or storing without consent, and it is unclear whether claims in our own words count as that.

## Left out because of their terms

Their rules for bots would let us in.

| Site | Reason |
| --- | --- |
| watson.ch | automatic access needs consent ([terms](https://www.watson.ch/o/agb), section 4) |
| sciencedaily.com | nothing from its feeds may be stored, and no database built ([terms](https://www.sciencedaily.com/terms.htm)) |
| news.un.org | personal use only, no compiling ([terms](https://www.un.org/en/about-us/terms-of-use)) |
| quantamagazine.org, cbsnews.com | forbid automatic collection and data mining |
| idw-online.de | copying many texts automatically needs consent |
| eurekalert.org | personal use only without written permission |
| ots.at, apa.at | no data mining, no storing in databases ([terms](https://apa.at/about/impressum/)) |
| entrepreneur.com | no robots, data mining or storing in databases ([terms](https://www.entrepreneur.com/terms-of-service)) |
| aws.amazon.com | no robots or data mining ([terms](https://aws.amazon.com/terms/)). This also leaves out the documentation, which has a free licence |
| malwarebytes.com, offsec.com, trendmicro.com, trendaisecurity.com | no robots or data mining ([1](https://www.malwarebytes.com/tos), [2](https://www.offsec.com/legal/terms-and-conditions/), [3](https://www.trendmicro.com/en_us/about/legal/terms-of-use.html)) |
| infosecurity-magazine.com | no continuous automatic searching ([terms](https://www.infosecurity-magazine.com/terms-and-conditions/)) |
| socprime.com | no indexes for AI answers ([terms](https://my.socprime.com/tos/)) |
| thenewhumanitarian.org | reserves its rights against data mining in `robots.txt`, which also excludes ClaudeBot |
| der-postillon.com | satire, which could end up in an episode as a fact. Its feed is closed to bots as well |
| voanews.com | its own texts are free, those of news agencies are not, and a program cannot tell them apart reliably |

These, except voanews.com, and the sites for private use only are listed under `never_use` in `config.yaml`, so the web search leaves them out too. For VOA, only the rules for bots decide.

## Could be added later

- **Home page open, but no feed found:** bundesregierung.de, umweltbundesamt.de, rki.de, bsi.bund.de, bpb.de, who.int, nato.int, wissenschaft.de, mpg.de, dlr.de, sciencemediacenter.de, icij.org, rtve.es, ifo.de, diw.de, iwkoeln.de, finanztip.de, verbraucherzentrale.de, dfb.de, en.wikinews.org, agencia.fapesp.br, pressetext.com. The web search can still find them.
- **Home page open, but the feed does not work:** sport1.de and itsecurityguru.org (status 403).
- **Feed too old:** shostack.org (2021), developertoarchitect.com (January 2024).
- **Terms still to be read:** techradar.com, seclists.org, blog.talosintelligence.com (those of Cisco), lastweekinaws.com.
- **Wikipedia:** the home page is open, the feed links that were tried are not. Articles found by the web search are checked one by one.
- **News APIs.** Not needed as long as feeds and web search bring enough. They mostly list articles, and reading those still needs the permission of each site.

| API | Free plan | Paid from | Source |
| --- | --- | --- | --- |
| NewsAPI.ai (Event Registry) | 2,000 searches once, last 30 days, with full texts. Says nothing about AI use | $90 per month | [plans](https://newsapi.ai/plans) |
| Mediastack | 100 calls per month, delayed, not commercial | $24.99 per month | [pricing](https://mediastack.com/pricing) |
| GNews | 100 requests per day, 12 hours late, for testing only | €49.99 per month | [its own comparison](https://gnews.io/blog/top-5-news-apis-in-2026-free-tiers-pricing-and-coverage-compared) |
| NewsAPI.org | 100 requests per day, 24 hours late, not even for private regular use | $449 per month | [terms](https://newsapi.org/terms), prices from the GNews comparison |
| The Guardian | Its terms could not be opened. A [user quotes](https://groups.google.com/g/guardian-api-talk/c/23KRpGToOBk) a ban on machine learning and text mining | | |

The feeds of the old daily podcast further down in `config.yaml` are unchanged, because it is switched off.

## Sites that exclude us

Also checked on 25 December 2026, by reading `robots.txt` and `/.well-known/tdmrep.json` of each site. Sites change their rules, so the program checks them again in every run.

**Why this was checked:** in the first real run, 9 of 11 pages had to be skipped and the run stopped. The check judged correctly by its rules: it skips a site if any of Anthropic's bots is excluded or the rules cannot be read ([decision 0009](decisions/0009-guardrails-for-stored-data.md)).

| Result | Sites |
| --- | --- |
| **Only ClaudeBot excluded** | orf.at, srf.ch, rnd.de, tagesspiegel.de, chip.de, darkreading.com, tagesschau.de*, sportschau.de*, mdr.de* |
| **ClaudeBot and possibly others excluded, but not Claude-User** | n-tv.de, t3n.de, techcrunch.com, aljazeera.com, handelsblatt.com, wiwo.de, bleepingcomputer.com, digitaltrends.com, aws.plainenglish.io, businessinsider.com, hbr.org, inc.com, fastcompany.com |
| **Only anthropic-ai excluded, ClaudeBot allowed** | ipsnews.net |
| **Claude-User or every bot excluded too** | apnews.com, faz.net, france24.com, heise.de, nbcnews.com, npr.org, spiegel.de, theguardian.com, theverge.com, wired.com, zeit.de, theregister.com, asia.nikkei.com, reddit.com |
| **At least one kind of bot excluded, details not noted** | ndr.de, wdr.de, br.de, swr.de, rbb24.de, hessenschau.de, swissinfo.ch (these seven with an exemption like the Tagesschau), nd-aktuell.de, fr.de, freitag.de, lto.de, klimareporter.de, thelocal.de, golem.de, kicker.de, sueddeutsche.de, dosb.de, derstandard.at, diepresse.com, nzz.ch, csmonitor.com, abcnews.go.com, politico.eu, rfi.fr, ansa.it, theconversation.com, restofworld.org, arstechnica.com, phys.org |
| **Rules could not be read** | netzpolitik.org, welt.de, capital.de, stern.de, spektrum.de, fortune.com, euractiv.com, nature.com, journals.plos.org, oecd.org, worldbank.org, imf.org, esa.int, fraunhofer.de, helmholtz.de, consilium.europa.eu, europarl.europa.eu, ec.europa.eu, pressenza.com, securityaffairs.com, blogs.cisco.com, eset.com, welivesecurity.com, securityweek.com, sophos.com |
| **Excluded in words** | bbc.co.uk, dw.com, nytimes.com, mashable.com, zdnet.com |

Not checked yet, but on the list in `config.yaml` that the program checks before each search: cnn.com, reuters.com, washingtonpost.com.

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
