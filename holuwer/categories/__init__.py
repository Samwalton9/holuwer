"""The registry of all categories that a game can use."""

from .global_actions import global_block_count, global_lock_count
from .logs import LogActionCount
from .manual import ManualFact
from .page_activity import AniRevisionCount, SandboxEditCount
from .site_stats import ActiveAdmins, ArticleCount
from .user_groups import GroupMemberCount
from .wiki_settings import EnabledEditFilterCount, ExpiringProtectionCount


def all_categories():
    return [
        ArticleCount(),
        ActiveAdmins(),
        GroupMemberCount("checkuser", "CheckUsers"),
        GroupMemberCount("suppress", "Oversighters"),
        LogActionCount("block", "block", "Blocks made on {wiki} in {year}"),
        LogActionCount("protect", "protect", "Pages protected on {wiki} in {year}"),
        LogActionCount("delete", "delete", "Pages deleted on {wiki} in {year}"),
        global_lock_count(),
        global_block_count(),
        AniRevisionCount(),
        SandboxEditCount(),
        EnabledEditFilterCount(),
        ExpiringProtectionCount(),
        ManualFact(),
    ]
