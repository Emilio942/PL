#!/usr/bin/env python3
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

def main() -> int:
    try:
        import uvicorn  # type: ignore
    except Exception:
        print("[ERR] uvicorn not installed. Install with: pip install fastapi uvicorn", file=sys.stderr)
        return 2
    uvicorn.run("api.server:app", host="127.0.0.1", port=8000, reload=False)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

