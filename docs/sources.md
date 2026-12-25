# Which sources can be used

This is not legal advice. It covers private use by one listener. Before anyone else uses the app or hears episodes, all of it has to be checked again ([decision 0009](decisions/0009-guardrails-for-stored-data.md)).

## Open feeds

Every episode is offered the newest titles of these feeds, in addition to the listener's own. They are set in `config.yaml` under `open_feeds`. Each gives its 4 newest titles, the general German news feeds up to 15, because German news hardly showed up otherwise.

A site gets on the list if

1. its rules for bots (`robots.txt`, `tdmrep.json`) do not exclude us and a sample article could be read,
2. nothing we found in its terms stands against reading it automatically and noting claims in our own words, and
3. its feed works.

Checked on 25 December 2026 from the owner's computer: about 200 sites by a script, and the terms of about 65 of them by a search through their legal pages. **"Nothing found" is not a permission** ([decision 0021](decisions/0021-nothing-against-us-is-enough.md)), and a clause may have been missed. The rules for bots are checked again in every run, the terms are not.

| Terms | Sites |
| --- | --- |
| **Free licence** | globalvoices.org ([CC BY 3.0](https://globalvoices.org/about/global-voices-attribution-policy/)), eff.org (CC BY 4.0), opendemocracy.net ([mostly Creative Commons](https://www.opendemocracy.net/en/syndication/), stated per article), troyhunt.com (CC BY 4.0), [360info.org](https://360info.org/about-us/terms-of-use/) (CC BY 4.0), [scidev.net](https://www.scidev.net/content/media.html) (CC BY), [irights.info](https://irights.info/impressum-2) (CC BY 4.0), [eea.europa.eu](https://www.eea.europa.eu/en/legal-notice) (CC BY), [ecdc.europa.eu](https://www.ecdc.europa.eu/en/ecdc-intellectual-property-notices) (CC BY 4.0), [gov.uk](https://www.gov.uk/help/reuse-govuk-content) (Open Government Licence 3.0, allows reading by programs), [elifesciences.org](https://elifesciences.org/terms) (CC BY), [africasacountry.com](https://africasacountry.com/about) (CC BY 4.0), factly.in (CC BY 4.0, without videos), balkandiskurs.com (CC BY 3.0) |
| **Public domain or free to reuse, unless marked otherwise** | [federalreserve.gov](https://www.federalreserve.gov/disclaimer.htm), [usgs.gov](https://www.usgs.gov/information-policies-and-instructions/copyrights-and-credits), [nist.gov](https://www.nist.gov/copyrights-disclaimers), [efsa.europa.eu](https://www.efsa.europa.eu/en/legalnotice) (with the source named) |
| **Licence without changes, mostly also without commercial use** | propublica.org (CC BY-NC-ND 3.0), carbonbrief.org (CC BY-NC-ND 4.0), bpb.de (stated per text, the one that was checked: CC BY-NC-ND 4.0), [umweltbundesamt.de](https://www.umweltbundesamt.de/datenschutz-haftung-urheberrecht) (CC BY-NC-ND 4.0), democracynow.org (CC BY-NC-ND 3.0), [kffhealthnews.org](https://kffhealthnews.org/syndication/) (CC BY-NC-ND 4.0), [apublica.org](https://apublica.org/republish-our-stories/) (CC BY-ND). We take facts, not texts |
| **Not commercial** | taz.de (reserves commercial text and data mining) |
| **Excerpts allowed with the source named** | notesfrompoland.com ([terms](https://notesfrompoland.com/terms-of-use/)) |
| **Press releases, free for editorial use** | presseportal.de, with a second feed for the police ([terms](https://www.presseportal.de/nutzungsbedingungen)). The sender speaks for itself, so its claims are named as such and never count as independent evidence |
| **Automatic access only forbidden where the rules for bots say so** | blog.google ([terms](https://policies.google.com/terms)) |
| **Forbids training AI, which we do not do** | rferl.org |
| **Legal pages searched, no clause found** | correctiv.org, uebermedien.de, scinexx.de, bellingcat.com, computerbase.de, digitalcourage.de (CC BY 4.0 for its press files only), krebsonsecurity.com, schneier.com, therecord.media, thehackernews.com |
| **Only an imprint or a copyright notice found** | bundesregierung.de, codecentric.de, legal-tech.de, ben-morris.com, architectelevator.com, microservices.io, taosecurity.blogspot.com |
| **No terms found at all** | verraes.net, isc.sans.edu, cyberscoop.com, blog.qualys.com, tldrsec.com |
| **Public bodies and associations, keyword search only** | bundestag.de, destatis.de, bundesbank.de, ecb.europa.eu, nasa.gov, wid.cert-bund.de, ccc.de |

**Left out because they allow private use only or forbid copying** ([decision 0020](decisions/0020-no-sites-for-private-use-only.md)): zdfheute.de ([terms](https://www.zdf.de/nutzungsbedingungen)), deutschlandfunk.de, deutschlandfunkkultur.de and deutschlandfunknova.de ([terms](https://www.deutschlandfunk.de/nutzungsbedingungen-102.html)), euronews.com ([terms](https://www.euronews.com/terms-and-conditions)), pbs.org ([terms](https://www.pbs.org/about/about-pbs/terms-of-use/)), grahamcluley.com ([terms](https://grahamcluley.com/about/website-terms-conditions/)), securelist.com ([terms](https://securelist.com/terms-of-use/)), microsoft.com ([terms](https://www.microsoft.com/en-us/legal/terms-of-use), this also leaves out its documentation), exploit-db.com ([terms](https://www.exploit-db.com/terms)), kb.cert.org (if the [terms of its institute](https://www.sei.cmu.edu/legal/) apply to it, which is not clear) and mongabay.com (free licence, but changes and translations need consent, [terms](https://news.mongabay.com/copyright/creative-commons/)). Their rules for bots let us in, and their terms say nothing about AI. But most of them forbid copying, changing or storing without consent, and it is unclear whether claims in our own words count as that.

## Left out because of their terms

Their rules for bots would let us in, unless the reason says otherwise.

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
| torrentfreak.com | reserves its rights against text and data mining in its rules for bots |
| bmftr.bund.de (research ministry) | copying needs consent ([terms](https://www.bmftr.bund.de/DE/Services/Impressum/impressum_node.html)) |
| der-postillon.com | satire, which could end up in an episode as a fact. Its feed is closed to bots as well |
| [commondreams.org](https://www.commondreams.org/republish-our-work) | its own texts are free, those it took over are not, and a program cannot tell them apart reliably |

These, except commondreams.org, and the sites for private use only are listed under `never_use` in `config.yaml`, so the web search leaves them out too. For commondreams.org, only the rules for bots decide.

## Left out because they are not reliable enough

See [decision 0027](decisions/0027-no-state-controlled-media-or-summarisers.md). Both lists are in `config.yaml`.

**`state_media`:** the publisher is rated as state-controlled or captured by the State Media Monitor, read on 25 December 2026.

| Country | Publishers | Source |
| --- | --- | --- |
| Russia | TASS, Rossiya Segodnya (RIA Novosti, Sputnik), RT, VGTRK, Zvezda, Rossiyskaya Gazeta, Channel One, New Eastern Outlook, Strategic Culture Foundation | [Russia](https://statemediamonitor.com/russia/) |
| Belarus | BelTA, Belteleradio, Belarus Segodnya | [Belarus](https://statemediamonitor.com/belarus/) |
| China | Xinhua, People's Daily (also publishes the Global Times), China Media Group (CCTV, CGTN, CRI), China Daily, China News Service | [China](https://statemediamonitor.com/china/) |
| Iran | IRIB (Press TV, Pars Today), IRNA, Fars, ISNA, Tasnim | [Iran](https://statemediamonitor.com/iran/) |
| Turkey | TRT, Anadolu | [Turkey](https://statemediamonitor.com/turkey/) |
| Qatar | Al Jazeera, Qatar News Agency | [Qatar](https://statemediamonitor.com/qatar/) |
| Saudi Arabia | Saudi Press Agency, Al Arabiya, Arab News | [Saudi Arabia](https://statemediamonitor.com/saudi-arabia/) |
| Cuba | Granma, Prensa Latina | [Cuba](https://statemediamonitor.com/cuba/) |
| Venezuela | teleSUR | [Venezuela](https://statemediamonitor.com/venezuela/) |
| Brazil | EBC (Agência Brasil) | [EBC](https://statemediamonitor.com/2026/07/empresa-brasil-de-comunicacao-ebc/) |
| United States | Voice of America | [United States](https://statemediamonitor.com/united-states/) |

The monitor names publishers, not all of their web addresses. The addresses were added from general knowledge, so one may be missing or outdated.

**`summarisers`:** sites that a real run found and that mainly summarise or copy what others reported.

## Could be added later

- **Home page open, but no feed found:** rki.de, bsi.bund.de, data.europa.eu, nato.int, wissenschaft.de, mpg.de, dlr.de, sciencemediacenter.de, icij.org, rtve.es, ifo.de, diw.de, iwkoeln.de, finanztip.de, verbraucherzentrale.de, dfb.de, en.wikinews.org, agencia.fapesp.br, pressetext.com. The web search can still find them.
- **Home page open, but the feed does not work:** sport1.de and itsecurityguru.org (status 403).
- **Feed too old:** shostack.org (2021), developertoarchitect.com (January 2024), who.int (October 2026, the first entries are from 2020).
- **Of little use for now:** arxiv.org had about 400 entries in the feed of one subject alone. Its summaries are free, but the licence of the papers differs, downloading many is forbidden, and it asks for 15 seconds between requests. thepublicrecord.ca is free (CC BY-SA 4.0), but covers one Canadian city.
- **Terms still to be read:** techradar.com, seclists.org, blog.talosintelligence.com (those of Cisco), lastweekinaws.com.
- **Wikipedia:** "In den Nachrichten" would give about three German items a day, linked to encyclopedia articles. `robots.txt` closes the interface on de.wikipedia.org to all bots. The one on api.wikimedia.org answers, but states no rules there, and [Wikimedia](https://foundation.wikimedia.org/wiki/Policy:Wikimedia_Foundation_User-Agent_Policy) wants programs to name a contact, which ours does not. The address of this repo would do, which is for the owner to decide. How long the interface stays is unclear. Articles found by the web search are checked one by one.
- **News APIs.** Looked at again on 25 December 2026, after the first complete research run brought few German news. None is worth it now: more titles from the open feeds cost less than a cent. The APIs mostly list articles, and reading those still needs the permission of each site. The one to ask with more listeners is dpa-iq.

| API | Free plan | Paid from | Source |
| --- | --- | --- | --- |
| NewsAPI.ai (Event Registry) | 2,000 searches once, last 30 days, with full texts. Says nothing about AI use | $90 per month | [plans](https://newsapi.ai/plans) |
| Mediastack | 100 calls per month, delayed, not commercial | $24.99 per month | [pricing](https://mediastack.com/pricing) |
| GNews | 100 requests per day, 12 hours late, for testing only | €49.99 per month | [its own comparison](https://gnews.io/blog/top-5-news-apis-in-2026-free-tiers-pricing-and-coverage-compared) |
| NewsAPI.org | 100 requests per day, 24 hours late, not even for private regular use | $449 per month | [terms](https://newsapi.org/terms), prices from the GNews comparison |
| dpa-iq | News of the German agency dpa, made for AI applications | no price found | [report](https://www.pulse.bot/media/news/how-the-german-press-agency-is-reinventing-news-distribution-for-the-agentic-age-3fcb8f18-9487-4a01-a54d-1ad1ef6fc940/) |
| PMG Media4AI | For businesses only, not for journalistic products or automated access | no price found | [terms](https://www.pressemonitor.de/app/uploads/2026-08-19-Geschaeftsbedingungen-PMG-Media4AI_Stand-19.08.2026-4.pdf) |
| World News API | 50 points per day. Forbids storing the data, also in changed form | $39 per month | [pricing](https://worldnewsapi.com/pricing), [terms](https://worldnewsapi.com/terms/) |
| Webz.io Lite | 1,000 calls per month. Allows use for AI answers, but the rights of the publishers are needed separately | not looked up | [terms](https://webz.io/tos-lite), [comparison](https://thunderbit.com/de/blog/best-news-apis-compared) |
| Perigon | None noted. Republishing AI summaries only named in the licence from $24,000 per year | $225 per month | [pricing](https://perigon.io/data-solutions/pricing) |
| The Guardian | Its terms could not be opened. A [user quotes](https://groups.google.com/g/guardian-api-talk/c/23KRpGToOBk) a ban on machine learning and text mining | | |

## Sites that exclude us

Also checked on 25 December 2026, by reading `robots.txt` and `/.well-known/tdmrep.json` of each site. Sites change their rules, so the program checks them again in every run.

**Why this was checked:** in the first real run, 9 of 11 pages had to be skipped and the run stopped. The check judged correctly by its rules: it skips a site if any of Anthropic's bots is excluded or the rules cannot be read ([decision 0009](decisions/0009-guardrails-for-stored-data.md)).

| Result | Sites |
| --- | --- |
| **Only ClaudeBot excluded** | orf.at, srf.ch, rnd.de, tagesspiegel.de, chip.de, darkreading.com, tagesschau.de*, sportschau.de*, mdr.de* |
| **ClaudeBot and possibly others excluded, but not Claude-User** | stateline.org, n-tv.de, t3n.de, techcrunch.com, aljazeera.com, handelsblatt.com, wiwo.de, bleepingcomputer.com, digitaltrends.com, aws.plainenglish.io, businessinsider.com, hbr.org, inc.com, fastcompany.com |
| **Only anthropic-ai excluded, ClaudeBot allowed** | ipsnews.net |
| **Claude-User or every bot excluded too** | apnews.com, faz.net, france24.com, heise.de, nbcnews.com, npr.org, spiegel.de, theguardian.com, theverge.com, wired.com, zeit.de, theregister.com, asia.nikkei.com, reddit.com |
| **At least one kind of bot excluded, details not noted** | ndr.de, wdr.de, br.de, swr.de, rbb24.de, hessenschau.de, swissinfo.ch (these seven with an exemption like the Tagesschau), nd-aktuell.de, fr.de, freitag.de, lto.de, klimareporter.de, thelocal.de, golem.de, kicker.de, sueddeutsche.de, dosb.de, derstandard.at, diepresse.com, nzz.ch, csmonitor.com, abcnews.go.com, politico.eu, rfi.fr, ansa.it, theconversation.com, restofworld.org, arstechnica.com, phys.org |
| **Rules could not be read** | netzpolitik.org, welt.de, capital.de, stern.de, spektrum.de, fortune.com, euractiv.com, nature.com, journals.plos.org, oecd.org, worldbank.org, imf.org, esa.int, fraunhofer.de, helmholtz.de, consilium.europa.eu, europarl.europa.eu, ec.europa.eu, pressenza.com, securityaffairs.com, blogs.cisco.com, eset.com, welivesecurity.com, securityweek.com, sophos.com, news.admin.ch, commission.europa.eu, nih.gov, noaa.gov, cisa.gov |
| **Lets us in by its rules, but shuts out Claude's own web access** (found in the second real run) | kurier.at |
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
