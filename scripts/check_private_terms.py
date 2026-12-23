"""Depoya girmemesi gereken adları arar. Bulursa 1 koduyla çıkar.

Liste depoda tutulmaz. PRIVATE_TERMS değişkeninden (virgülle ayrılmış) ya da
.private_terms dosyasından (satır başına bir ifade) okunur; dosya .gitignore içindedir.
"""
import os
import re
import subprocess
import sys
from pathlib import Path


def terms() -> list:
    raw = os.environ.get("PRIVATE_TERMS", "").split(",")
    f = Path(".private_terms")
    if f.exists():
        raw += f.read_text(encoding="utf-8").splitlines()
    return [t.strip() for t in raw if t.strip()]


def main() -> int:
    words = terms()
    if not words:
        print("Liste boş: PRIVATE_TERMS veya .private_terms gerekli.")
        return 2
    pattern = re.compile("|".join(rf"(?<![^\W_]){re.escape(w)}(?![^\W_])" for w in words), re.IGNORECASE)
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True, text=True, check=True).stdout.split("\0")
    hits = 0
    for name in filter(None, files):
        if pattern.search(name):
            hits += 1
            print(f"{name}: dosya adı")
        for i, line in enumerate(Path(name).read_bytes().decode("utf-8", "ignore").splitlines(), 1) if Path(name).is_file() else ():
            if pattern.search(line):
                hits += 1
                print(f"{name}:{i}")
    print(f"{len(files) - 1} dosya, {hits} eşleşme")
    return int(hits > 0)


if __name__ == "__main__":
    sys.exit(main())
