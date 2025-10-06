from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, Optional


@dataclass
class LossPacket:
    scope: str       # analysis|process|layout|sim|valid|cross|global
    name: str        # e.g., unknown_values, makespan_s
    value: float     # numeric magnitude (to be weighted)
    weight: float = 1.0  # default before global config
    context_ref: Optional[str] = None
    meta: Optional[Dict[str, Any]] = None


class LossEmitter:
    def __init__(self, sink: Path):
        self.sink = sink
        self.sink.parent.mkdir(parents=True, exist_ok=True)

    def emit(self, packet: LossPacket) -> None:
        line = json.dumps(asdict(packet)) + "\n"
        with self.sink.open("a") as f:
            f.write(line)

