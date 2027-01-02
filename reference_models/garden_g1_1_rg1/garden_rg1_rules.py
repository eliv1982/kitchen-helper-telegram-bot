"""R3: thin compatibility re-export.

There is NO separate declarative guard table here anymore.  The single set of
executable rules (`LOCAL_RULES`, guard + action) is defined in
`garden_rg1_model.py` and used directly by both the dispatcher and checker.
"""

from __future__ import annotations

from garden_rg1_model import (
    ExecutableRule, LOCAL_RULES, applicable_local_rules,
)


def applicable_rules(s, ev, candidates=None) -> list[str]:
    # Kept for callers that only need local rule ids.
    return [r.id for r in applicable_local_rules(s, ev, candidates)]
