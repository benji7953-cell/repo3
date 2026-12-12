"""Phase 2A connector guard: which PriceLabs tools ZRI may call in shadow mode.

The same list is enforced by `.claude/settings.json` (permissions.deny) at the
repository root. This module lets scripts and tests check it deterministically.
"""
from __future__ import annotations

# Named by Benji, 12 Dec 2026: blocked in shadow mode.
BLOCKED_BY_POLICY = {
    "update_listing_date_overrides", "update_customizations", "accept_nudge",
    "refresh_listing_pricing", "update_listing_data", "update_group_date_overrides",
}
BLOCKED_PREFIXES = ("delete_",)
# Other PriceLabs tools that change account state. Blocked too, as writes.
BLOCKED_WRITES = {
    "sync_now", "map_listings", "unmap_listings", "create_group",
    "save_customization_profile", "set_neighborhood_data_source", "pricelabs_feedback",
}
# What ZRI uses PriceLabs for: rates, rules, overrides, nudges, health,
# Report Builder, market/neighbourhood data.
ALLOWED_READS = {
    "get_listings", "get_listing_data", "get_listing_prices", "get_listing_date_overrides",
    "get_group_date_overrides", "get_customizations", "get_customization_profiles",
    "get_customization_schema", "get_groups", "get_group_listings", "get_available_nudges",
    "get_listing_health_and_recommendations", "get_listing_performance_metrics",
    "get_listing_rate_plans", "get_report_builder_templates", "get_report_builder_data",
    "poll_report_builder_data", "get_neighbourhood_data", "get_listing_neighborhood_market",
    "get_neighborhood_data_sources", "market_research", "get_str_index",
    "get_account_review_report", "get_bookings_report", "get_pms_reservations",
    "get_listing_optimizer_ranking", "get_listing_optimizer_report",
    "get_listing_optimizer_summary", "get_md_report_compsets", "diagnose_no_bookings",
    "get_actions", "get_user_logs", "get_knowledge", "pricelabs_help", "get_me",
}
# PriceLabs is NOT the source of truth for these. Use the named system.
NOT_SOURCE_OF_TRUTH = {
    "property_identity": "Mother Tracker / Hostaway (via Besty pms_id)",
    "owner_floor": "Owner agreement (Mother Tracker links) - PriceLabs 'min' is a setting, not the owner floor",
    "commercial_terms": "Owner agreement / FEE STRUCTURE BREAKDOWN",
    "reservations": "Hostaway via Besty export_reservations",
}


def short_name(tool: str) -> str:
    """'mcp__Claude__get_listings' -> 'get_listings'."""
    return tool.rsplit("__", 1)[-1]


def is_allowed(tool: str) -> bool:
    n = short_name(tool)
    if n in BLOCKED_BY_POLICY or n in BLOCKED_WRITES or n.startswith(BLOCKED_PREFIXES):
        return False
    return n in ALLOWED_READS


def blocked_reason(tool: str) -> str | None:
    n = short_name(tool)
    if n in BLOCKED_BY_POLICY:
        return "blocked in shadow mode (Benji, 12 Dec 2026)"
    if n.startswith(BLOCKED_PREFIXES):
        return "delete_* tools blocked in shadow mode"
    if n in BLOCKED_WRITES:
        return "write tool: blocked in shadow mode"
    if n not in ALLOWED_READS:
        return "not on the ZRI read allow-list: review before use"
    return None
