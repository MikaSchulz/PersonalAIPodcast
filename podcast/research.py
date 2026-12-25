"""Research for an episode: search, choose pages, read each one on its own, note claims.

The result is a dossier with claims in our own words and links. Texts of pages are never saved.
Research only learns the topic and the note from the order, nothing personal from the profile,
because search queries leave our hands. Rules: docs/decisions/0008, 0009 and 0010.
"""

from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from urllib.parse import urlsplit

from podcast import optout, web
from podcast.ai import AnswerError, Claude, ServerTool
from podcast.feeds import read_feeds

PROMPTS = Path(__file__).parent / "prompts"

MAX_SEARCHES = 5
MAX_RESULTS = 10  # per search
MAX_TEXT = 200  # characters per title or note in the list to choose from
MAX_CANDIDATES = 25  # more than we read, because some pages cannot be used
MAX_READ = 15
MIN_SOURCES = 3
MAX_CLAIMS_PER_PAGE = 10
MAX_CLAIM_LENGTH = 500

# The basic versions of both tools. The newer ones run extra code at Anthropic to filter results.
# Nobody knows the length of search results in advance, so 10,000 tokens is a generous guess.
SEARCH_TOKENS = 10_000
PAGE_TOKENS = 12_000


def _search_without(domains: list[str]) -> ServerTool:
    definition = {"type": "web_search_20250305", "name": "web_search"}
    if domains:
        definition["blocked_domains"] = domains
    return ServerTool(definition, max_uses=1, max_tokens_per_use=SEARCH_TOKENS, is_search=True)


def _fetch_only(url: str) -> ServerTool:
    definition = {
        "type": "web_fetch_20250910",
        "name": "web_fetch",
        "max_content_tokens": PAGE_TOKENS,
        "allowed_domains": [urlsplit(url).hostname],
    }
    return ServerTool(definition, max_uses=1, max_tokens_per_use=PAGE_TOKENS)


def _object(**properties) -> dict:
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }


def _list(items: dict) -> dict:
    return {"type": "array", "items": items}


TEXT = {"type": "string"}
PLAN_SCHEMA = _object(searches=_list(_object(terms=TEXT, angle=TEXT)))
SEARCH_SCHEMA = _object(results=_list(_object(url=TEXT, note=TEXT)))
CHOOSE_SCHEMA = _object(pages=_list(_object(number={"type": "integer"}, angle=TEXT)), missing=_list(TEXT))
READ_SCHEMA = _object(
    readable={"type": "boolean"},
    problem=TEXT,
    title=TEXT,
    publisher=TEXT,
    published=TEXT,
    claims=_list(_object(text=TEXT, topic=TEXT, type={"type": "string", "enum": ["fast-moving", "development"]})),
)
COMPARE_SCHEMA = _object(contradictions=_list(_object(claims=_list(TEXT), note=TEXT)))


class TooFewSources(Exception):
    """An episode from this material would not be worth listening to."""


def search(
    order: dict,
    claude: Claude,
    models: dict[str, str],
    today: date,
    check_site: Callable[[str], optout.Result],
    check_first: list[str],
    fetch=web.fetch,
) -> dict:
    """Returns pages from the listener's feeds and from web searches. Only those that may be read, as far as known.

    One model plans the searches, a cheaper one runs each of them in its own call. In a single call,
    all earlier results would be read and paid for again after every search.
    """
    entries, failed_feeds, left_out = read_feeds(order["feeds"], fetch, allowed=lambda url: _may_read(url, check_site))
    homes = [f"https://www.{domain}/" for domain in check_first]
    excluded = [domain for domain, is_open in zip(check_first, _may_read_all(homes, check_site)) if not is_open]

    listed = "\n".join(f"- {entry['title']} ({entry['published'] or 'no date'})" for entry in entries)
    prompt = f"Today is {today}.\n\n{_wish(order)}\n\n<feed_entries>\n{listed or 'none'}\n</feed_entries>"
    system = _prompt("plan", max_searches=MAX_SEARCHES)
    planned = claude.ask("plan", models["plan"], system, prompt, 4_000, schema=PLAN_SCHEMA).data["searches"]

    pages = {
        entry["url"]: {**entry, "from": "feed", "age": entry["published"] or "", "note": ""} for entry in entries
    }
    failed_searches, closed = [], set()
    for wanted in planned[:MAX_SEARCHES]:
        try:
            results = _run_search(order, wanted["terms"], claude, models["search"], excluded)
        except AnswerError as exc:  # one failed search must not stop the others
            failed_searches.append({"terms": wanted["terms"], "detail": str(exc)})
            continue
        new = [page for page in results if page["url"] not in pages and page["url"] not in closed]
        for page, is_open in zip(new, _may_read_all([page["url"] for page in new], check_site)):
            if is_open:
                pages[page["url"]] = page
            else:
                closed.add(page["url"])
                site = urlsplit(page["url"]).hostname
                left_out[site] = left_out.get(site, 0) + 1
    if not pages and len(failed_searches) == len(planned[:MAX_SEARCHES]):
        raise AnswerError("No search worked, and there are no usable feed entries.")  # so it can be tried again
    return {
        "angles": [wanted["angle"] for wanted in planned[:MAX_SEARCHES]],
        "pages": list(pages.values()),
        "failed_searches": failed_searches,
        "failed_feeds": failed_feeds,
        "excluded_sites": excluded,
        "excluded_entries": left_out,
    }


def choose(order: dict, hits: dict, claude: Claude, model: str, today: date) -> dict:
    """Returns candidates for reading, most important first."""
    pages, chosen, missing = hits["pages"], {}, hits["angles"]
    if pages:
        listed = "\n".join(
            f"[{number}] {page['title']} | {urlsplit(page['url']).hostname} | {page['age'] or 'no date'} | "
            f"{page['note'] or 'from the own feeds'}"
            for number, page in enumerate(pages, 1)
        )
        angles = "\n".join(f"- {angle}" for angle in hits["angles"])
        prompt = f"Today is {today}.\n\n{_wish(order)}\n\n<angles>\n{angles}\n</angles>\n\n<pages>\n{listed}\n</pages>"
        system = _prompt("choose", max_pages=MAX_CANDIDATES)
        answer = claude.ask("choose", model, system, prompt, 6_000, schema=CHOOSE_SCHEMA).data
        missing = answer["missing"]
        for picked in answer["pages"]:
            if 1 <= picked["number"] <= len(pages):
                chosen.setdefault(picked["number"], picked["angle"])
    return {
        "pages": [
            {key: pages[number - 1][key] for key in ("url", "from", "published")} | {"angle": angle}
            for number, angle in list(chosen.items())[:MAX_CANDIDATES]
        ],
        "missing": missing,
        **{key: hits[key] for key in ("failed_searches", "failed_feeds", "excluded_sites", "excluded_entries")},
    }


def read(
    order: dict,
    links: dict,
    claude: Claude,
    model: str,
    today: date,
    check: Callable[[str], optout.Result],
    progress: Callable[[str], None] = print,
) -> dict:
    """Reads the pages one by one and returns the dossier, still without contradictions.

    Claim numbers are unique within the episode.
    """
    sources, claims, skipped, seen = [], [], [], set()
    for page in links["pages"]:
        if len(sources) == MAX_READ:
            break
        allowed = check(page["url"])
        if allowed.url in seen:
            continue
        seen.add(allowed.url)
        if allowed.status == optout.ALLOWED:
            result = _read_page(order, allowed.url, claude, model)
        else:
            result = _skip(allowed.status, allowed.detail)
        if "reason" in result:
            skipped.append({"url": allowed.url, **result})
            progress(f"  skipped: {allowed.url} ({result['detail']})")
            continue

        published = _valid_date(result["published"], today) or page["published"]
        source = {"id": f"s{len(sources) + 1}", "url": allowed.url, "angle": page["angle"], "from": page["from"]}
        sources.append(source | {"title": result["title"], "publisher": result["publisher"], "published": published})
        for claim in result["claims"][:MAX_CLAIMS_PER_PAGE]:
            claims.append(
                {
                    "id": f"c{len(claims) + 1}",
                    "text": claim["text"][:MAX_CLAIM_LENGTH],
                    "topic": claim["topic"],
                    "type": claim["type"],
                    "published": published,
                    "source": source["id"],
                    "link": allowed.url,
                }
            )
        progress(f"  read: {allowed.url}")

    dossier = {
        "researched": today.isoformat(),
        "sources": sources,
        "claims": claims,
        "contradictions": [],
        "skipped": skipped,
        "missing": links["missing"],
        "failed_feeds": links["failed_feeds"],
        "failed_searches": links["failed_searches"],
        "excluded_sites": links["excluded_sites"],
        "excluded_entries": links["excluded_entries"],
    }
    return dossier


def require_enough(dossier: dict) -> None:
    """Stops before anything is written if there is too little to write about."""
    if len(dossier["sources"]) < MIN_SOURCES or not dossier["claims"]:
        raise TooFewSources(f"There is not enough material for a good episode.\n{describe(dossier)}")


def compare(order: dict, dossier: dict, claude: Claude, model: str) -> dict:
    """Returns the dossier with the contradictions between its sources."""
    require_enough(dossier)
    claims = dossier["claims"]
    listed = "\n".join(
        f"[{c['id']}] (source {c['source']}, {c['published'] or 'no date'}) {c['text']}" for c in claims
    )
    prompt = f"{_wish(order)}\n\n<claims>\n{listed}\n</claims>"
    answer = claude.ask("compare", model, _prompt("compare"), prompt, 6_000, schema=COMPARE_SCHEMA)
    source_of = {claim["id"]: claim["source"] for claim in claims}
    contradictions = []
    for entry in answer.data["contradictions"]:
        ids = [number for number in dict.fromkeys(entry["claims"]) if number in source_of]
        if len({source_of[number] for number in ids}) > 1:
            contradictions.append({"claims": ids, "note": entry["note"]})
    return dossier | {"contradictions": contradictions}


def describe(dossier: dict) -> str:
    """Says in a few lines what the research found and what is missing."""
    origins = Counter(source["from"] for source in dossier["sources"])
    reasons = Counter(page["reason"] for page in dossier["skipped"])
    rows = [
        f"Sources read: {len(dossier['sources'])} "
        f"({origins['feed']} from own feeds, {origins['search']} from web search)",
        f"Claims noted: {len(dossier['claims'])}, contradictions: {len(dossier['contradictions'])}",
        f"Skipped: {reasons[optout.OPTED_OUT]} opted out, {reasons[optout.UNCLEAR]} opt-out could not be checked, "
        f"{reasons[optout.UNREADABLE]} not readable",
    ]
    if dossier["excluded_entries"]:
        sites = ", ".join(f"{site} ({count})" for site, count in sorted(dossier["excluded_entries"].items()))
        rows.append(f"Found, but the site opts out or cannot be checked: {sites}")
    if dossier["excluded_sites"]:
        sites = ", ".join(dossier["excluded_sites"])
        rows.append(f"Left out of the search, because they opt out or cannot be checked: {sites}")
    rows += [f"Search failed: {search['terms']} ({search['detail']})" for search in dossier["failed_searches"]]
    rows += [f"Feed not usable: {feed['url']} ({feed['detail']})" for feed in dossier["failed_feeds"]]
    rows += [f"No good page found for: {angle}" for angle in dossier["missing"]]
    return "\n".join(rows)


def _run_search(order: dict, terms: str, claude: Claude, model: str, excluded: list[str]) -> list[dict]:
    prompt = f"{_wish(order)}\n\n<search_terms>{terms}</search_terms>"
    system = _prompt("search", max_results=MAX_RESULTS)
    answer = claude.ask("search", model, system, prompt, 3_000, (_search_without(excluded),), schema=SEARCH_SCHEMA)
    if not answer.found:
        raise AnswerError("no results")
    # Title and date come from the search itself. Addresses that it did not return may be made up.
    found = {page.url: page for page in answer.found}
    return [
        {
            "url": result["url"],
            "title": " ".join(found[result["url"]].title.split())[:MAX_TEXT],
            "from": "search",
            "published": None,
            "age": found[result["url"]].age,
            "note": " ".join(result["note"].split())[:MAX_TEXT],
        }
        for result in answer.data["results"][:MAX_RESULTS]
        if result["url"] in found
    ]


def _may_read(url: str, check_site: Callable[[str], optout.Result]) -> bool:
    return check_site(url).status == optout.ALLOWED


def _may_read_all(urls: list[str], check_site: Callable[[str], optout.Result]) -> list[bool]:
    """The rules mostly come from different sites, so asking for them at the same time bothers nobody."""
    with ThreadPoolExecutor(8) as pool:
        return list(pool.map(lambda url: _may_read(url, check_site), urls))


def _read_page(order: dict, url: str, claude: Claude, model: str) -> dict:
    prompt = f"{_wish(order)}\n\n<address>{url}</address>"
    system = _prompt("read", max_claims=MAX_CLAIMS_PER_PAGE)
    try:
        answer = claude.ask("read", model, system, prompt, 4_000, (_fetch_only(url),), schema=READ_SCHEMA)
    except AnswerError as exc:  # one bad page must not stop the others
        return _skip(optout.UNREADABLE, str(exc))
    if not answer.fetched:  # then the notes would come from the model's memory
        if "url_not_allowed" in answer.fetch_errors:
            return _skip(optout.OPTED_OUT, "refused by Anthropic's fetch tool")
        return _skip(optout.UNREADABLE, ", ".join(answer.fetch_errors) or "the page was not fetched")
    if [_same(fetched) for fetched in answer.fetched] != [_same(url)]:
        # Only the checked page may be read, and the link must belong to the claims.
        return _skip(optout.UNREADABLE, "another page was fetched instead")
    if not answer.data["readable"]:
        return _skip(optout.UNREADABLE, answer.data["problem"] or "no reason given")
    return answer.data


def _same(url: str) -> str:
    """The address without differences that do not matter."""
    parts = urlsplit(url)
    return f"{parts.netloc.lower()}{parts.path.rstrip('/')}?{parts.query}"


def _skip(reason: str, detail: str) -> dict:
    return {"reason": reason, "detail": detail}


def _prompt(name: str, **values) -> str:
    return (PROMPTS / f"{name}.md").read_text(encoding="utf-8").format(**values)


def _wish(order: dict) -> str:
    return f"<topic>{order['topic']}</topic>\n<listener_note>{order['note'] or 'none'}</listener_note>"


def _valid_date(text: str, today: date) -> str | None:
    try:
        found = date.fromisoformat(text.strip())
    except ValueError:
        return None
    return found.isoformat() if found <= today else None
