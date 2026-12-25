---
status: accepted
date: 2026-12-25
---

# 0027: Media controlled by a state and sites that only summarise others are left out

## Context

The first complete research run used a report of a state news agency like any other source, and several pages that only repeat what others reported. The listener would hear claims without knowing who is behind them. [0020](0020-no-sites-for-private-use-only.md) and [0021](0021-nothing-against-us-is-enough.md) only ask whether we may use a site, not whether it is reliable.

## Options

- **State media only as evidence of what a government says, and named as such:** keeps a view that can matter in reports on conflicts. But a model has to get it right every time, and independent media usually quote such statements anyway.
- **Leave state media out completely (chosen):** simple, works without a model, and the listener can rely on it.
- **Let the model judge every page:** costs nothing extra, but the run showed that a request in the prompt alone is not enough.

For summarisers:

- **Allow them if nothing else is found:** fewer gaps, but weaker claims.
- **Never (chosen):** a point may stay without a page. The gap is named.

## Decision

`config.yaml` has two more lists, `state_media` and `summarisers`. Sites on them are never searched, read or taken from feeds, the listener's own feeds included.

**State media** are those whose publisher the [State Media Monitor](https://statemediamonitor.com/) of the Media and Journalism Research Center rates as state-controlled or [captured](https://statemediamonitor.com/?p=1617), meaning that a government controls the editorial line. Public broadcasters with editorial independence do not belong there. Neither do authorities such as ministries: they speak openly for themselves. The list contains the best-known sites that a search in German or English is likely to find, not all of them.

**Summarisers** cannot be recognised by a program. Those found in a run go on the list, and the model that chooses the pages is told never to take one.

## Consequences

- Two sites we used or allowed so far are left out: Agência Brasil, whose feed was offered to every episode, and Voice of America. Their publishers are rated as state-controlled.
- Al Jazeera is rated as state-controlled too. It was closed to us by its rules for bots already.
- Radio Free Europe stays. The monitor rates its funder as state-controlled since 2025, but says that the broadcasters it funds need an assessment of their own.
- The lists have to be looked after. New sites are added when a run finds them, and the ratings are checked again once a year.
- The search gets a longer list of sites to leave out, up to 137 instead of about 80. The provider names no limit, only that a very long list can be refused. Whether this one is accepted shows in the next real run. A refusal is named in the summary of the run as a failed search with its reason.
