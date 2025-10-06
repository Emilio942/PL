#!/usr/bin/env bash
set -euo pipefail

# End-to-end pipeline: ProductSpec -> Analysis -> Process -> Layout -> Sim -> Validation -> Loss report
# Usage: scripts/run_e2e.sh [configs/mvp.yaml]

CONF_PATH=${1:-configs/mvp.yaml}

REPO_DIR=$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)
cd "$REPO_DIR"

if [[ ! -f "$CONF_PATH" ]]; then
  echo "Config not found: $CONF_PATH" >&2
  exit 2
fi

timestamp=$(date -u +%Y%m%d_%H%M%SZ)
run_id="run_${timestamp}"
RUN_DIR="runs/${run_id}"
mkdir -p "$RUN_DIR"

readarray -t CFG < <(python3 - "$CONF_PATH" << 'PY'
import sys, json
from pathlib import Path
conf_path = Path(sys.argv[1])
text = conf_path.read_text()
try:
    import yaml  # type: ignore
    cfg = yaml.safe_load(text)
except Exception:
    import json
    cfg = json.loads(text)
def g(k, d):
    v = cfg.get(k, d)
    print(f"{k}={v}")
PY
)

declare -A CFG_MAP
for line in "${CFG[@]}"; do
  key=${line%%=*}
  val=${line#*=}
  CFG_MAP[$key]="$val"
done

PRODUCT_SPEC=${CFG_MAP[product_spec]:-examples/product_A/spec.json}
CAPS=${CFG_MAP[capabilities]:-configs/plan/capabilities.json}
CATALOG=${CFG_MAP[catalog]:-configs/machines/machine_catalog.json}
CRIT=${CFG_MAP[validation_criteria]:-examples/validation/criteria.json}
LOSS=${CFG_MAP[loss_config]:-configs/loss/global.yaml}
RUN_NAME=${CFG_MAP[run_name]:-run}

echo "[E2E] Run ID: $run_id"
echo "[E2E] Using config: $CONF_PATH"

# 1) Analysis
python3 scripts/fabanal run "$PRODUCT_SPEC" -o "$RUN_DIR/analysis"

# 2) Process planning
python3 scripts/fabplan build "$RUN_DIR/analysis/features.json" -o "$RUN_DIR/process" --capabilities "$CAPS" --catalog "$CATALOG"

# 3) Layout
python3 scripts/fabscene layout "$RUN_DIR/process/graph.json" -o "$RUN_DIR/scene"

# 4) Synthesize asset (optional) from graph params for conveyors
mkdir -p "$RUN_DIR/assets"
python3 - "$RUN_DIR/process/graph.json" "$RUN_DIR/assets/synth.request.json" << 'PY'
import json, sys
from pathlib import Path
graph = json.loads(Path(sys.argv[1]).read_text())
nodes = graph.get("nodes", [])
reqs = []
for n in nodes:
    if n.get("capability") == "transport.surface":
        p = n.get("params", {})
        reqs.append({
            "type": "conveyor",
            "params": {"length_m": float(p.get("length_m", 2.0)), "width_m": float(p.get("width_m", 0.6)), "speed_mps": float(p.get("speed_mps", 0.8))},
            "semantic_tags": ["transport.surface", "io.in", "io.out"],
            "materials": {"frame": "steel", "belt": "pu"},
            "seed": 1337
        })
if not reqs:
    sys.exit(0)
Path(sys.argv[2]).write_text(json.dumps(reqs[0], indent=2))
PY
if [[ -f "$RUN_DIR/assets/synth.request.json" ]]; then
  python3 scripts/fabgen synth --request "$RUN_DIR/assets/synth.request.json" -o "$RUN_DIR/assets" > "$RUN_DIR/assets/synth.response.json" || true
fi

# 5) Simulation
python3 scripts/fabsim run "$RUN_DIR/scene/scene.json" "$RUN_DIR/process/graph.json" -o "$RUN_DIR/sim"

# 6) Validation
set +e
python3 scripts/fabval check --sim "$RUN_DIR/sim" --scene "$RUN_DIR/scene/scene.json" --criteria "$CRIT" -o "$RUN_DIR/validation"
VALID_RC=$?
set -e

# 7) Loss aggregation
python3 scripts/fabopt cross "$RUN_DIR/scene/scene.json" "$RUN_DIR/process/graph.json" "$RUN_DIR/sim/metrics.json" -o "$RUN_DIR/opt/cross.loss.jsonl"
python3 scripts/fabopt report -o "$RUN_DIR/opt" --config "$LOSS" \
  "$RUN_DIR/analysis/loss.jsonl" \
  "$RUN_DIR/process/loss.jsonl" \
  "$RUN_DIR/scene/loss.jsonl" \
  "$RUN_DIR/sim/loss.jsonl" "$RUN_DIR/opt/cross.loss.jsonl" \
  "$RUN_DIR/validation/loss.jsonl"

# 8) Audit manifest
python3 - "$RUN_DIR" "$CONF_PATH" "$PRODUCT_SPEC" "$CAPS" "$CATALOG" "$CRIT" "$LOSS" "$RUN_NAME" "$run_id" << 'PY'
import json, sys, hashlib
from pathlib import Path

run_dir, conf, spec, caps, catalog, crit, loss, run_name, run_id = sys.argv[1:]
def sha256(p):
    try:
        return hashlib.sha256(Path(p).read_bytes()).hexdigest()
    except Exception:
        return None

manifest = {
    "run_id": run_id,
    "run_name": run_name,
    "timestamp_utc": Path(run_dir).name.replace("run_", ""),
    "inputs": {
        "config": {"path": conf, "sha256": sha256(conf)},
        "product_spec": {"path": spec, "sha256": sha256(spec)},
        "capabilities": {"path": caps, "sha256": sha256(caps)},
        "catalog": {"path": catalog, "sha256": sha256(catalog)},
        "validation_criteria": {"path": crit, "sha256": sha256(crit)},
        "loss_config": {"path": loss, "sha256": sha256(loss)}
    },
    "outputs": {
        "analysis": {"features": f"{run_dir}/analysis/features.json", "report": f"{run_dir}/analysis/report.json", "loss": f"{run_dir}/analysis/loss.jsonl"},
        "process": {"candidates": f"{run_dir}/process/candidates.json", "graph": f"{run_dir}/process/graph.json", "schedule": f"{run_dir}/process/schedule.json", "loss": f"{run_dir}/process/loss.jsonl"},
        "scene": {"scene": f"{run_dir}/scene/scene.json", "routes": f"{run_dir}/scene/routes.json", "placed": f"{run_dir}/scene/placed.json", "loss": f"{run_dir}/scene/loss.jsonl"},
        "sim": {"metrics": f"{run_dir}/sim/metrics.json", "events": f"{run_dir}/sim/events.jsonl", "trace": f"{run_dir}/sim/trace.csv", "loss": f"{run_dir}/sim/loss.jsonl"},
        "validation": {"report": f"{run_dir}/validation/report.json", "loss": f"{run_dir}/validation/loss.jsonl"},
        "loss": {"report": f"{run_dir}/opt/loss_report.json"}
    }
}

# capture key metrics
try:
    import json as _json
    mets = _json.loads(Path(f"{run_dir}/sim/metrics.json").read_text())
    vrep = _json.loads(Path(f"{run_dir}/validation/report.json").read_text())
    lrep = _json.loads(Path(f"{run_dir}/opt/loss_report.json").read_text())
    manifest["summary"] = {
        "sim_completed": mets.get("completed"),
        "cycle_time_s": mets.get("cycle_time_s", mets.get("sim_time_s")),
        "validation_pass": vrep.get("pass"),
        "global_loss": lrep.get("total")
    }
except Exception:
    pass

Path(f"{run_dir}/audit.json").write_text(json.dumps(manifest, indent=2))
print(f"[E2E] Audit -> {run_dir}/audit.json")
PY

# 9) HTML report
mkdir -p reports
python3 scripts/fabreport make "$RUN_DIR" -o "$RUN_DIR/report.html"
cp "$RUN_DIR/report.html" "reports/${run_id}.html"
echo "[E2E] Report -> $RUN_DIR/report.html (copy: reports/${run_id}.html)"

echo "[E2E] Done. Run directory: $RUN_DIR"
exit $VALID_RC
