"""Check on 10,000 claims that the browser engine and the Python engine agree."""
import json
import subprocess
import tempfile
from dataclasses import asdict
from pathlib import Path

from src.claims.engine import decide
from src.claims.explain import explain
from src.claims.synthetic import make_claims

claims = make_claims(10000, 21)
rows = [{**asdict(c), "service_date": c.service_date.isoformat(), "policy_start": c.policy_start.isoformat()} for c in claims]
with tempfile.TemporaryDirectory() as t:
    Path(t, "c.json").write_text(json.dumps(rows), encoding="utf-8")
    src = Path("demo/data.js").read_text(encoding="utf-8") + Path("demo/engine.js").read_text(encoding="utf-8")
    Path(t, "e.js").write_text(src + f"""
const cs = JSON.parse(require('fs').readFileSync({json.dumps(str(Path(t, 'c.json')))}));
console.log(JSON.stringify(cs.map(c => {{ const d = decide(c), e = explainPath(c, d);
  return [d.outcome, d.reasons.map(r => r.text + r.action), d.eligible, d.copay, d.payable, e.path, e.after && e.after.payable]; }})));""", encoding="utf-8")
    js = json.loads(subprocess.run(["node", str(Path(t, "e.js"))], capture_output=True, text=True, check=True).stdout)
bad = []
for c, j in zip(claims, js):
    d = decide(c); e = explain(c, d)
    p = [d.outcome, [r.text + r.action for r in d.reasons], d.eligible, d.copay, d.payable, e["path"], e["after"] and e["after"].payable]
    if p[:2] != j[:2] or p[5] != j[5] or any(abs((a or 0) - (b or 0)) > 0.011 for a, b in zip(p[2:5] + p[6:], j[2:5] + j[6:])):
        bad.append((c.id, p, j))
print(f"{len(claims)} claims, {len(bad)} differences", bad[:2])
raise SystemExit(bool(bad))
