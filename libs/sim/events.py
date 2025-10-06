from __future__ import annotations

import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any, Dict, List


@dataclass
class Event:
    t_s: float
    type: str
    data: Dict[str, Any]


class EventBus:
    def __init__(self) -> None:
        self._events: List[Event] = []
        self._sinks: List[Path] = []

    def attach_jsonl(self, path: Path) -> None:
        path.parent.mkdir(parents=True, exist_ok=True)
        self._sinks.append(path)
        # touch
        path.write_text("")

    def publish(self, ev: Event) -> None:
        self._events.append(ev)
        line = json.dumps(asdict(ev)) + "\n"
        for sink in self._sinks:
            with sink.open("a") as f:
                f.write(line)

    @property
    def events(self) -> List[Event]:
        return list(self._events)

