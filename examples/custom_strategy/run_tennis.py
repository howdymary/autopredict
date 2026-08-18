"""Run the observe-only tennis event-market walkthrough.

See ``tennis_agent.py`` for the full vendor note. Live Tennis API
(https://livetennisapi.com) is a live-tennis DATA provider, not a venue; this
script only prints a neutral no-edge forecast and a HOLD decision.
"""

from __future__ import annotations

import sys
from pathlib import Path

# Add repository root to path for imports.
sys.path.insert(0, str(Path(__file__).parent.parent.parent))

from examples.custom_strategy.tennis_agent import run_walkthrough

if __name__ == "__main__":
    run_walkthrough()
