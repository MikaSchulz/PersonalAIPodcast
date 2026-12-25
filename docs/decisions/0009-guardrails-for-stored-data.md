# 0009: Guardrails for stored content and personal data

- **Status:** accepted
- **Date:** 2026-12-25

This is our own working rule, not legal advice.

## Context

The podcast reads third-party articles and learns what its listener knows and is interested in. Freely accessible does not mean free to use. The rules should fit private use now and not block more users later.

What we found in the sources:

- German law allows copies for text and data mining if the rights holder has not opted out. Copies have to be deleted when no longer needed, and for online content an opt-out must be machine-readable ([Section 44b UrhG](https://www.gesetze-im-internet.de/urhg/__44b.html)). Whether our use counts as text and data mining is itself not certain.
- What "machine-readable" means is open. On 17 December 2026 the Federal Court of Justice [referred this and other questions](https://www.beck-aktuell.de/heute-im-recht/rechtsprechung/bgh-izr28125-vorlagefrage-eugh-data-mining-ki-training-2026-12-17) to the Court of Justice of the EU.
- Vectors are not anonymous. Researchers [recovered 92% of short texts exactly](https://arxiv.org/abs/2310.06816) from their vectors, including names from clinical notes.

## Options

- **Store full articles:** best for later search, highest copyright risk.
- **Store our own summaries and claims with a link:** loses some detail, clearly lower risk.
- **Store nothing:** lowest risk, but no series that build on each other.

## Decision

1. **Own words only.** We store claims and summaries in our own words, keywords, date and link. Article texts are deleted once the episode is finished.
2. **Respect opt-outs.** Sources that exclude automated use or text and data mining are skipped. If it is unclear, we skip them too.
3. **Vectors count as text.** They are made only from our own summaries and get the same access protection and deletion as the text behind them.
4. **Profiles stay separate.** Knowledge level, interests and listening history are stored apart from general knowledge, kept to what is needed, and can be deleted completely.
5. **Storage in the EU**, for example Google's Frankfurt region. This covers what we store; which data the AI and voice providers process, and where, is checked before more users join.

Before anyone else uses the app or hears episodes, a lawyer checks copyright and data protection, including the legal basis for storing profiles.

## Consequences

Some news sites will drop out as sources, possibly important ones. M1 shows how many, and episodes name such gaps. We review these rules when the Court of Justice of the EU has decided.
