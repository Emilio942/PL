from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any, Dict, List, Tuple


CAS_ROOT = Path("data/cache/mesh")


def _canonical_json(obj: Any) -> bytes:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode("utf-8")


def request_hash(request: Dict[str, Any]) -> str:
    canon = _canonical_json(request)
    return hashlib.sha256(canon).hexdigest()


def capabilities() -> Dict[str, Any]:
    return {
        "types": ["conveyor"],
        "params": {
            "conveyor": {
                "length_m": {"min": 0.5, "max": 10.0},
                "width_m": {"min": 0.2, "max": 2.0},
                "speed_mps": {"min": 0.05, "max": 3.0},
            }
        },
    }


def _ensure_dir(p: Path) -> None:
    p.mkdir(parents=True, exist_ok=True)


def _box_vertices(length: float, width: float, height: float) -> List[Tuple[float, float, float]]:
    lx = length / 2.0
    wy = width / 2.0
    hz = height / 2.0
    # 8 corners of a rectangular prism centered at origin
    return [
        (-lx, -wy, -hz),
        ( lx, -wy, -hz),
        ( lx,  wy, -hz),
        (-lx,  wy, -hz),
        (-lx, -wy,  hz),
        ( lx, -wy,  hz),
        ( lx,  wy,  hz),
        (-lx,  wy,  hz),
    ]


def _box_indices() -> List[int]:
    # 12 triangles, two per face
    return [
        0, 1, 2, 2, 3, 0,  # bottom
        4, 5, 6, 6, 7, 4,  # top
        0, 4, 5, 5, 1, 0,  # -y
        1, 5, 6, 6, 2, 1,  # +x
        2, 6, 7, 7, 3, 2,  # +y
        3, 7, 4, 4, 0, 3,  # -x
    ]


def _write_gltf_box(out_dir: Path, name: str, length: float, width: float, height: float) -> Path:
    """Write a minimal glTF (.gltf + .bin) representing a box. Returns .gltf path."""
    _ensure_dir(out_dir)
    gltf_path = out_dir / f"{name}.gltf"
    bin_path = out_dir / f"{name}.bin"

    vertices = _box_vertices(length, width, height)
    indices = _box_indices()

    # pack positions (float32) then indices (uint16)
    import struct

    pos_bytes = b"".join(struct.pack("<fff", *v) for v in vertices)
    # compute min/max per axis for accessor
    xs, ys, zs = zip(*vertices)
    pos_min = [min(xs), min(ys), min(zs)]
    pos_max = [max(xs), max(ys), max(zs)]

    idx_bytes = b"".join(struct.pack("<H", i) for i in indices)

    # 4-byte align indices start
    def pad4(b: bytes) -> bytes:
        pad = (4 - (len(b) % 4)) % 4
        return b + (b"\x00" * pad)

    pos_bytes_padded = pad4(pos_bytes)
    idx_offset = len(pos_bytes_padded)
    combined = pos_bytes_padded + idx_bytes

    with open(bin_path, "wb") as f:
        f.write(combined)

    gltf = {
        "asset": {"version": "2.0", "generator": "fabgen-stub"},
        "scenes": [{"nodes": [0]}],
        "nodes": [{"mesh": 0, "name": name}],
        "meshes": [
            {
                "name": name,
                "primitives": [
                    {
                        "attributes": {"POSITION": 0},
                        "indices": 1,
                    }
                ],
            }
        ],
        "buffers": [
            {
                "byteLength": len(combined),
                "uri": f"{name}.bin",
            }
        ],
        "bufferViews": [
            {"buffer": 0, "byteOffset": 0, "byteLength": len(pos_bytes_padded), "target": 34962},  # ARRAY_BUFFER
            {"buffer": 0, "byteOffset": idx_offset, "byteLength": len(idx_bytes), "target": 34963},  # ELEMENT_ARRAY_BUFFER
        ],
        "accessors": [
            {
                "bufferView": 0,
                "byteOffset": 0,
                "componentType": 5126,  # FLOAT
                "count": len(vertices),
                "type": "VEC3",
                "min": pos_min,
                "max": pos_max,
            },
            {
                "bufferView": 1,
                "byteOffset": 0,
                "componentType": 5123,  # UNSIGNED_SHORT
                "count": len(indices),
                "type": "SCALAR",
            },
        ],
    }
    gltf_path.write_text(json.dumps(gltf, indent=2))
    return gltf_path


def _synthesize_conveyor(req: Dict[str, Any], target_dir: Path) -> Dict[str, Any]:
    params = req["params"]
    length = float(params["length_m"])  # m
    width = float(params["width_m"])    # m

    # Minimal thickness for a conveyor body (heuristic)
    height = 0.2

    name = "conveyor"
    gltf_path = _write_gltf_box(target_dir, name=name, length=length, width=width, height=height)

    # Semantics: IO ports at each end on centerline
    meta = {
        "io_ports": [
            {"name": "in", "pose": {"position_m": [0.0 - length / 2.0, 0.0, 0.0]}},
            {"name": "out", "pose": {"position_m": [0.0 + length / 2.0, 0.0, 0.0]}},
        ],
        "mount_points": [
            {"name": "motor_left", "pose": {"position_m": [-length * 0.45, width * 0.35, 0.0]}},
            {"name": "motor_right", "pose": {"position_m": [-length * 0.45, -width * 0.35, 0.0]}},
        ],
    }

    qc_flags = {
        "self_intersection": False,
        "thin_walls": False,
    }

    return {
        "mesh_uri": f"cas://mesh/{target_dir.name}/{gltf_path.name}",
        "meta": meta,
        "qc_flags": qc_flags,
    }


def synthesize(request: Dict[str, Any], out_dir: Path | None = None) -> Dict[str, Any]:
    """
    Synthesize component according to the request. Uses CAS cache by content hash.

    Returns a SynthesisResponse dict.
    """
    # Validate minimal fields (lightweight; full validation via schema script)
    if "type" not in request or "params" not in request:
        raise ValueError("Invalid request: missing 'type' or 'params'")

    rhash = request_hash(request)
    target_dir = (out_dir or CAS_ROOT) / rhash
    _ensure_dir(target_dir)

    manifest_path = target_dir / "manifest.json"
    if manifest_path.exists():
        try:
            existing = json.loads(manifest_path.read_text())
            # Quick structural check
            if isinstance(existing, dict) and "response" in existing:
                return existing["response"]
        except Exception:
            pass

    ctype = request["type"]
    if ctype == "conveyor":
        resp = _synthesize_conveyor(request, target_dir)
    else:
        raise ValueError(f"Unsupported type: {ctype}")

    # Write manifest for repeatable cache hits
    manifest = {"request": request, "response": resp}
    manifest_path.write_text(json.dumps(manifest, indent=2))
    return resp
