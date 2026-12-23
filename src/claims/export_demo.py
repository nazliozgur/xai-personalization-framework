"""Demo sayfasının kullandığı katsayıları ve sonuçları demo/data.js dosyasına yazar."""
import json
from pathlib import Path

from src.claims.engine import PLAN
from src.claims.evaluate import evaluate_amounts, evaluate_explanations
from src.claims.synthetic import make_claims

if __name__ == "__main__":
    model, amounts = evaluate_amounts()
    data = {"plan": {k: {"limit": v[0], "wait": v[1], "rin": v[2], "rout": v[3], "docs": v[4]} for k, v in PLAN.items()},
            "model": model.export(), "amounts": amounts, "test": evaluate_explanations(make_claims())}
    Path("demo").mkdir(exist_ok=True)
    Path("demo/data.js").write_text("const DATA = " + json.dumps(data, ensure_ascii=False, indent=1) + ";\n", encoding="utf-8")
    print(json.dumps({"amounts": amounts, "test": data["test"], "model": data["model"]}, ensure_ascii=False))
