"""
PX4ExpertService: pure service for answering PX4 questions locally.

This module provides a simple, synchronous API that can be used by the MCP
server tool handler without introducing any network or MCP client recursion.
"""
from typing import Dict, Any


class PX4ExpertService:
    """Lightweight PX4 expert service.

    For now, this uses simple heuristics/lookup. It can be extended to
    consult local knowledge bases, docs, or structured data.
    """

    @staticmethod
    def answer(query: str, context: Dict[str, Any] | None = None) -> str:
        if not query:
            return "No query provided."

        q = query.lower().strip()

        # Minimal example: nav_state mapping
        if "nav_state" in q:
            # Basic mapping derived from PX4 navigator states (illustrative)
            nav_map = {
                0: "MANUAL",
                1: "ALTCTL",
                2: "POSCTL",
                3: "AUTO_MISSION",
                4: "AUTO_LOITER",
                5: "AUTO_RTL",
            }
            # Try to extract a number from the query
            import re
            m = re.search(r"nav_state\s*(=|:)?\s*(\d+)", q)
            if m:
                code = int(m.group(2))
                if code in nav_map:
                    return f"nav_state {code} means {nav_map[code]} in PX4."
                return f"nav_state {code} is not in the basic mapping used here."
            return "PX4 nav_state is an integer code for vehicle navigation state (e.g., MANUAL, ALTCTL, POSCTL)."

        # Generic fallback
        context_hint = " with provided context" if context else ""
        return f"PX4 expert service received your question{context_hint} and is available, but no specific handler was found for this query." 