"""Research for an episode: search, choose pages, read each one on its own, note claims.

The claims are added to the dossier in our own words and with links. Texts of pages are never saved.
Research only learns the topic and the note from the order, nothing personal from the profile,
because search queries leave our hands. Rules: docs/decisions/0008, 0009, 0010 and 0018.
"""

from collections import Counter
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from urllib.parse import urlsplit

from podcast import optout
from podcast.ai import AnswerError, Claude, ServerTool, SiteRefused
from podcast.material import SOURCE, add_claim
from podcast.prompting import TEXT, bullets, list_of, object_of, one_of, system_prompt, wish

MAX_RESULTS = 10  # per search
MAX_TEXT = 200  # characters per title or note in the list to choose from
SPARE_PAGES = 10  # chosen in addition to those we read, because some cannot be used
MAX_CLAIMS_PER_PAGE = 10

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


SEARCH_SCHEMA = object_of(results=list_of(object_of(url=TEXT, note=TEXT)))
CHOOSE_SCHEMA = object_of(pages=list_of(object_of(number={"type": "integer"}, angle=TEXT)), missing=list_of(TEXT))
READ_SCHEMA = object_of(
    readable={"type": "boolean"},
    problem=TEXT,
    title=TEXT,
    publisher=TEXT,
    published=TEXT,
    claims=list_of(object_of(text=TEXT, topic=TEXT, type=one_of("fast-moving", "development"))),
)


def search(
    order: dict,
    searches: list[dict],
    claude: Claude,
    model: str,
    check_site: Callable[[str], optout.Result],
    check_first: list[str],
    entries: list[dict] = (),
    known: set[str] = frozenset(),
) -> dict:
    """Returns the feed entries and the results of the planned searches, as far as they may be read.

    Each search runs in its own call. In a single call, all earlier results would be read and paid for
    again after every search. `known` are pages that were already looked at.
    """
    homes = [f"https://www.{domain}/" for domain in check_first]
    excluded = [domain for domain, is_open in zip(check_first, _may_read_all(homes, check_site)) if not is_open]
    pages = {
        entry["url"]: {**entry, "age": entry["published"] or "", "note": ""} for entry in entries
    }
    failed, closed, left_out = [], set(), Counter()
    for wanted in searches:
        try:
            results = _run_search(order, wanted["terms"], claude, model, excluded)
        except AnswerError as exc:  # one failed search must not stop the others
            failed.append({"terms": wanted["terms"], "detail": str(exc)})
            continue
        new = [page for page in results if page["url"] not in pages.keys() | closed | known]
        for page, is_open in zip(new, _may_read_all([page["url"] for page in new], check_site)):
            if is_open:
                pages[page["url"]] = page
            else:
                closed.add(page["url"])
                left_out[urlsplit(page["url"]).hostname] += 1
    return {
        "angles": [wanted["angle"] for wanted in searches],
        "pages": list(pages.values()),
        "failed_searches": failed,
        "excluded_sites": excluded,
        "excluded_entries": dict(left_out),
    }


def choose(order: dict, hits: dict, claude: Claude, model: str, today: date, max_read: int) -> dict:
    """Returns candidates for reading, most important first."""
    pages, chosen, missing, limit = hits["pages"], {}, hits["angles"], max_read + SPARE_PAGES
    if pages:
        listed = "\n".join(
            f"[{number}] {page['title']} | {urlsplit(page['url']).hostname} | {page['age'] or 'no date'} | "
            f"{page['note'] or 'from a feed'}"
            for number, page in enumerate(pages, 1)
        )
        prompt = (
            f"Today is {today}.\n\n{wish(order)}\n\n<angles>\n{bullets(hits['angles'])}\n</angles>\n\n"
            f"<pages>\n{listed}\n</pages>"
        )
        system = system_prompt("choose", max_pages=limit)
        answer = claude.ask("choose", model, system, prompt, 6_000, schema=CHOOSE_SCHEMA).data
        missing = answer["missing"]
        for picked in answer["pages"]:
            if 1 <= picked["number"] <= len(pages):
                chosen.setdefault(picked["number"], picked["angle"])
    return {
        "pages": [
            {key: pages[number - 1][key] for key in ("url", "from", "published")} | {"angle": angle}
            for number, angle in list(chosen.items())[:limit]
        ],
        "missing": missing,
        **{key: hits[key] for key in ("failed_searches", "excluded_sites", "excluded_entries")},
    }


def read(
    order: dict,
    links: dict,
    dossier: dict,
    claude: Claude,
    model: str,
    today: date,
    check: Callable[[str], optout.Result],
    max_read: int,
    so_far: dict | None = None,
    save: Callable[[dict], None] = lambda so_far: None,
    progress: Callable[[str], None] = print,
) -> dict:
    """Reads the pages one by one and returns the dossier with what they say. No page is read twice.

    After every page, `save` gets what was noted so far. Given back as `so_far`, reading goes on from there.
    """
    so_far = so_far or {key: dossier[key] for key in ("sources", "claims", "skipped")}
    sources, claims, skipped = (list(so_far[key]) for key in ("sources", "claims", "skipped"))
    seen = looked_at(so_far)
    enough = len(dossier["sources"]) + max_read
    for page in links["pages"]:
        if len(sources) == enough:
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
            save({"sources": sources, "claims": claims, "skipped": skipped})
            progress(f"  skipped: {allowed.url} ({result['detail']})")
            continue

        published = _valid_date(result["published"], today) or page["published"]
        source = {"id": f"s{len(sources) + 1}", "url": allowed.url, "angle": page["angle"], "from": page["from"]}
        sources.append(source | {"title": result["title"], "publisher": result["publisher"], "published": published})
        origin = {"origin": SOURCE, "published": published, "source": source["id"], "link": allowed.url}
        for claim in result["claims"][:MAX_CLAIMS_PER_PAGE]:
            add_claim(claims, claim["text"], claim["topic"], claim["type"], **origin)
        save({"sources": sources, "claims": claims, "skipped": skipped})
        progress(f"  read: {allowed.url}")

    left_out = Counter(dossier["excluded_entries"])
    left_out.update(links["excluded_entries"])
    return dossier | {
        "sources": sources,
        "claims": claims,
        "skipped": skipped,
        "missing": list(dict.fromkeys(dossier["missing"] + links["missing"])),
        "failed_searches": dossier["failed_searches"] + links["failed_searches"],
        "excluded_sites": links["excluded_sites"],
        "excluded_entries": dict(left_out),
    }


def looked_at(dossier: dict) -> set[str]:
    """Pages that were read or skipped."""
    return {page["url"] for page in dossier["sources"] + dossier["skipped"]}


def _run_search(order: dict, terms: str, claude: Claude, model: str, excluded: list[str]) -> list[dict]:
    prompt = f"{wish(order)}\n\n<search_terms>{terms}</search_terms>"
    system = system_prompt("search", max_results=MAX_RESULTS)
    answer = claude.ask("search", model, system, prompt, 3_000, (_search_without(excluded),), schema=SEARCH_SCHEMA)
    if not answer.found:
        raise AnswerError(", ".join(answer.search_errors) or "no results")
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


def _may_read_all(urls: list[str], check_site: Callable[[str], optout.Result]) -> list[bool]:
    """The rules mostly come from different sites, so asking for them at the same time bothers nobody."""
    with ThreadPoolExecutor(8) as pool:
        return list(pool.map(lambda url: check_site(url).status == optout.ALLOWED, urls))


def _read_page(order: dict, url: str, claude: Claude, model: str) -> dict:
    prompt = f"{wish(order)}\n\n<address>{url}</address>"
    system = system_prompt("read", max_claims=MAX_CLAIMS_PER_PAGE)
    try:
        answer = claude.ask("read", model, system, prompt, 4_000, (_fetch_only(url),), schema=READ_SCHEMA)
    except SiteRefused as exc:
        return _skip(optout.OPTED_OUT, str(exc))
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


def _valid_date(text: str, today: date) -> str | None:
    try:
        found = date.fromisoformat(text.strip())
    except ValueError:
        return None
    return found.isoformat() if found <= today else None
