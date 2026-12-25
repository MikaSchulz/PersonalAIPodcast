# 0020: Sites that allow private use only are left out

- **Status:** accepted
- **Date:** 2026-12-25

## Context

Some sites let our program in by their rules for bots and say nothing about AI, but their terms allow private use only and forbid copying or changing without consent. Whether claims in our own words count as that is unclear. Among them are important German news sites: ZDFheute, Deutschlandfunk and Euronews. PBS likewise forbids reproduction without consent.

## Options

- **Use them as long as only the owner listens:** better daily news in German. Rejected, because the permission is not certain and would have to be checked again before anyone else listens.
- **Ask the publishers first:** possible at any time, but takes time and may not get an answer.
- **Leave them out (chosen):** the owner does not want to rely on an unclear permission.

## Decision

These sites are listed under `never_use`, so neither the feeds nor the web search use them. As in [0017](0017-exceptions-need-written-permission.md), a written permission by the site can change that.

An explicit permission is not required: a site can be used if its rules for bots let us in and nothing was found in its terms that stands against our use. Requiring one would leave about 11 feeds, in German mostly press releases. The owner accepted that "nothing found" is not a guarantee.

## Consequences

There is less daily news in German. Sites that only exclude commercial use stay possible, because the podcast is not commercial. This is not legal advice.
