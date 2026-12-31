"""python3 playground/build.py [folder]     puts the playground together (into playground/dist)."""

import json
import shutil
import sys
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
EXAMPLES = {"coffee_shop.hn": ["coffee_shop.hn"], "market.hn": ["market.hn", "market_rules.hn"]}


def build(out=HERE / "dist"):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name in ("index.html", "worker.js", "vercel.json", "_headers"):
        shutil.copy(HERE / name, out / name)
    shutil.copy(ROOT / "highnative" / "editor" / "helper.js", out / "helper.js")
    shutil.copy(ROOT / "assets" / "icons" / "leaf_background.png", out / "leaf.png")
    shutil.copy(ROOT / "assets" / "icons" / "mark.png", out / "mark.png")
    sys.path.insert(0, str(ROOT))
    from highnative import helper
    (out / "words.json").write_text(json.dumps(helper.words()), encoding="utf-8")
    with zipfile.ZipFile(out / "highnative.zip", "w", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted((ROOT / "highnative").glob("*.py")):
            archive.write(path, f"highnative/{path.name}")
        archive.write(ROOT / "highnative" / "grammar.lark", "highnative/grammar.lark")
        archive.write(HERE / "runner.py", "runner.py")
    examples = {main: {f: (ROOT / "examples" / f).read_text(encoding="utf-8") for f in files}
                for main, files in EXAMPLES.items()}
    (out / "examples.json").write_text(json.dumps(examples), encoding="utf-8")
    return out


if __name__ == "__main__":
    print(build(*sys.argv[1:2]))
