"""Facts about global actions by stewards this year, from the Meta-Wiki logs."""

import logging

from .. import replicas
from .base import Category, Fact

logger = logging.getLogger(__name__)

META_DBNAME = "metawiki"


class GlobalLogCount(Category):
    max_per_game = 1
    pool_size = 1

    def __init__(self, key, label_template, log_type, log_actions, params_pattern=None):
        self.key = key
        self.label_template = label_template
        self.log_type = log_type
        self.log_actions = log_actions
        # A LIKE pattern for log_params, for actions that differ only in their parameters.
        self.params_pattern = params_pattern

    def sample(self, context):
        if not replicas.is_available():
            return None
        sql = (
            "SELECT COUNT(*) FROM logging_logindex WHERE log_type = %s"
            f" AND log_action IN ({', '.join(['%s'] * len(self.log_actions))})"
            " AND log_timestamp >= %s"
        )
        params = [self.log_type, *self.log_actions, f"{context.year}0101000000"]
        if self.params_pattern:
            sql += " AND log_params LIKE %s"
            params.append(self.params_pattern)
        entry_count = replicas.query_scalar(META_DBNAME, sql, params)
        if entry_count == 0:
            # Stewards make these actions every day, so a zero means that the query is wrong.
            logger.warning("%s: the query found no log entries", self.key)
            return None
        return Fact(
            category=self.key,
            label=self.label_template.format(year=context.year),
            value=entry_count,
            source_url=f"https://meta.wikimedia.org/wiki/Special:Log/{self.log_type}",
        )


def global_lock_count():
    # A lock is a "setstatus" entry that has "locked" in the list of added
    # statuses. The PHP-serialized parameters put "added" before "removed".
    return GlobalLogCount(
        "global_locks",
        "Global locks made by stewards in {year}",
        "globalauth",
        ["setstatus"],
        params_pattern='%added";%"locked"%removed";%',
    )


def global_block_count():
    return GlobalLogCount(
        "global_blocks",
        "Global blocks made by stewards in {year}",
        "gblblock",
        ["gblock", "gblock2"],
    )
