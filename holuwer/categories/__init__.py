"""The registry of all categories that a game can use."""

from .logs import LogActionCount
from .manual import ManualFact
from .site_stats import ActiveAdmins, ArticleCount
from .user_groups import GroupMemberCount


def all_categories():
    return [
        ArticleCount(),
        ActiveAdmins(),
        GroupMemberCount("checkuser", "CheckUsers"),
        GroupMemberCount("suppress", "Oversighters"),
        LogActionCount("block", "block", "Blocks made on {wiki} in {year}"),
        LogActionCount("protect", "protect", "Pages protected on {wiki} in {year}"),
        LogActionCount("delete", "delete", "Pages deleted on {wiki} in {year}"),
        ManualFact(),
    ]
