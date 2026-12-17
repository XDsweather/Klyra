"""Vision alerts are local observations, not permission to change inventory."""

from .. import config as cfg
from .base import Result, SubAgent

LABELS = {
    "no_helmet": "Kaska aniqlanmadi",
    "no_vest": "Himoya jileti aniqlanmadi",
    "restricted_zone": "Cheklangan hududda odam",
    "after_hours": "Ish vaqtidan tashqari harakat",
}


class Vision(SubAgent):
    name = "vision"
    description = "Observe local safety and zone events"

    async def run(self, t):
        kind = t.extra["kind"]
        return Result(
            ("DEMO · " if t.extra.get("simulated") else "") + LABELS[kind] + " · Ombor",
            {"kind": kind, "snapshot": t.extra["snapshot"]},
        )

    def check(self, t, r):
        valid = r.data["kind"] in cfg.RULES and (cfg.SNAPSHOTS / r.data["snapshot"]).is_file()
        return "" if valid else "Missing evidence"
