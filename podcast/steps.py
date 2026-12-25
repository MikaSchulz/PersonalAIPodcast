"""Runs the steps of an episode one after the other and keeps every finished result."""

from collections.abc import Callable

from podcast.episode_store import EpisodeStore

# Gets all results so far by name and returns its own.
Step = Callable[[dict[str, dict]], dict]


def run_steps(store: EpisodeStore, episode_id: str, steps: dict[str, Step]) -> dict[str, dict]:
    """Returns the results of all steps. Finished steps are not repeated, so nothing is paid twice.

    If a step fails or the cost limit is reached, the exception passes through. The results
    of the steps before it are already saved, and the next run goes on from there.
    """
    results: dict[str, dict] = {}
    for name, step in steps.items():
        result = store.load(episode_id, name)
        if result is None:
            result = step(dict(results))
            store.save(episode_id, name, result)
        results[name] = result
    return results
