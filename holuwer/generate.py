"""Build the game for a day: sample facts, pair them, and save the result.

Usage: python -m holuwer.generate [YYYY-MM-DD] [--force]
The default date is tomorrow (UTC).
"""

import argparse
import logging
import random
from collections import Counter
from datetime import date, datetime, timedelta, timezone

from . import settings, storage
from .categories import all_categories
from .categories.base import GenerationContext
from .wikis import ApiClient, WikiDirectory

logger = logging.getLogger("holuwer.generate")

# A pair is fair when (larger + 1) / (smaller + 1) is at most this value.
# The +1 lets a zero pair with a small number.
MAX_PAIR_RATIO = 10
PAIRING_ATTEMPTS = 200
# If the pool gives too few fair pairs, sample more facts, up to this many rounds.
MAX_SAMPLING_ROUNDS = 5


def pair_ratio(first_fact, second_fact):
    smaller, larger = sorted((first_fact.value, second_fact.value))
    return (larger + 1) / (smaller + 1)


def is_fair_pair(first_fact, second_fact):
    return (
        first_fact.value != second_fact.value
        and first_fact.label != second_fact.label
        and pair_ratio(first_fact, second_fact) <= MAX_PAIR_RATIO
        # Players should know at least one of the two wikis.
        and not (first_fact.from_obscure_wiki and second_fact.from_obscure_wiki)
    )


def choose_pairs(facts, category_limits, pair_count, rng):
    """Return up to pair_count fair pairs. Each fact appears at most once.

    Prefer pairs from two different categories. Try many random orders
    and keep the attempt that gives the most pairs.
    """
    best_pairs = []
    for _ in range(PAIRING_ATTEMPTS):
        shuffled_facts = list(facts)
        rng.shuffle(shuffled_facts)
        used_indexes = set()
        category_usage = Counter()
        pairs = []

        def can_use(fact):
            return category_usage[fact.category] < category_limits.get(fact.category, 1)

        for first_index, first_fact in enumerate(shuffled_facts):
            if len(pairs) == pair_count:
                break
            if first_index in used_indexes or not can_use(first_fact):
                continue
            # Count the first fact now, so that a partner from the same
            # category must also fit in the limit.
            category_usage[first_fact.category] += 1
            partner_indexes = [
                index for index, fact in enumerate(shuffled_facts)
                if index != first_index and index not in used_indexes
                and can_use(fact) and is_fair_pair(first_fact, fact)
            ]
            cross_category_indexes = [
                index for index in partner_indexes
                if shuffled_facts[index].category != first_fact.category
            ]
            candidate_indexes = cross_category_indexes or partner_indexes
            if not candidate_indexes:
                category_usage[first_fact.category] -= 1
                continue
            partner_index = rng.choice(candidate_indexes)
            used_indexes.update((first_index, partner_index))
            category_usage[shuffled_facts[partner_index].category] += 1
            pairs.append((first_fact, shuffled_facts[partner_index]))

        if len(pairs) > len(best_pairs):
            best_pairs = pairs
        if len(best_pairs) == pair_count:
            break
    return best_pairs


def sample_facts(categories, context, seen_labels):
    """Sample a pool of new facts. Skip labels in seen_labels and add new ones to it."""
    facts = []
    for category in categories:
        for _ in range(category.pool_size):
            try:
                fact = category.sample(context)
            except Exception:
                logger.exception("Category %s failed to sample a fact", category.key)
                continue
            if fact is None or fact.label in seen_labels:
                continue
            seen_labels.add(fact.label)
            logger.info("%s = %d", fact.label, fact.value)
            facts.append(fact)
    return facts


def build_game(game_date):
    rng = random.Random(f"holuwer-{game_date.isoformat()}")
    api = ApiClient()
    context = GenerationContext(
        api=api,
        wikis=WikiDirectory(api, api.open_wikis()),
        rng=rng,
        year=game_date.year,
        generated_at=datetime.now(timezone.utc),
    )
    categories = all_categories()
    category_limits = {category.key: category.max_per_game for category in categories}
    # Each pair uses two facts. Stop early if the limits cannot fill a game.
    fact_capacity = sum(category.max_per_game for category in categories)
    if fact_capacity < 2 * settings.PAIRS_PER_GAME:
        raise RuntimeError(
            f"The category limits allow only {fact_capacity} facts;"
            f" a game needs {2 * settings.PAIRS_PER_GAME}"
        )

    facts = []
    seen_labels = set()
    for sampling_round in range(1, MAX_SAMPLING_ROUNDS + 1):
        facts += sample_facts(categories, context, seen_labels)
        pairs = choose_pairs(facts, category_limits, settings.PAIRS_PER_GAME, rng)
        logger.info("Round %d: %d fair pairs from %d facts", sampling_round, len(pairs), len(facts))
        if len(pairs) == settings.PAIRS_PER_GAME:
            break
    if len(pairs) < settings.PAIRS_PER_GAME:
        raise RuntimeError(
            f"Only {len(pairs)} fair pairs from {len(facts)} facts;"
            f" a game needs {settings.PAIRS_PER_GAME}"
        )

    # Put the easiest pairs (the largest ratio) first.
    pairs.sort(key=lambda pair: pair_ratio(*pair), reverse=True)
    game_pairs = []
    for pair in pairs:
        left_fact, right_fact = rng.sample(pair, 2)
        game_pairs.append({"left": left_fact.to_dict(), "right": right_fact.to_dict()})
    return {
        "date": game_date.isoformat(),
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "pairs": game_pairs,
    }


def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("date", nargs="?", type=date.fromisoformat)
    parser.add_argument("--force", action="store_true", help="replace a game that exists already")
    arguments = parser.parse_args()

    game_date = arguments.date or (datetime.now(timezone.utc).date() + timedelta(days=1))
    if storage.load_game(game_date) and not arguments.force:
        logger.info("The game for %s exists already. Use --force to replace it.", game_date)
        return
    storage.save_game(game_date, build_game(game_date))
    logger.info("Saved the game for %s", game_date)


if __name__ == "__main__":
    main()
