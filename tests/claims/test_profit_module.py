"""The draft profitability module is written in JavaScript, so it is tested with Node."""
import json
import shutil
import subprocess

import pytest

JS = """
const p = require('./drafts/profitability.js'); const cs = p.profitSample(3000, 11); let bad = 0;
for (const c of cs) { const d = p.decideProfit(c), sum = Object.values(d.lines).reduce((a, b) => a + b, 0);
  if (Math.abs(sum - d.net) > 1 || d.blocked !== d.net < 0 || d.blocked !== d.reasons.length > 0) bad++;
  if (d.blocked && d.reasons.every(r => r.fixable)) for (const r of d.reasons) if (p.followProfit(c, [r.code]).net < d.net) bad++; }
console.log(JSON.stringify({ bad, m: p.measureProfit() }));
"""


@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js is not installed")
def test_profit_module():
    out = json.loads(subprocess.run(["node", "-e", JS], capture_output=True, text=True, check=True).stdout)
    assert out["bad"] == 0
    m = out["m"]
    assert m["unfixable"] + m["solved"] + m["notEnough"] == m["loss"]
    assert (m["loss"], m["solved"], m["firstFails"], m["notEnough"], m["unfixable"]) == (3360, 2350, 658, 838, 172)
