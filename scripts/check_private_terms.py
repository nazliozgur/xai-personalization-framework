"""Look for names that must not enter the repository. Exits with 1 if any is found.

The list is not kept in the repository. It is read from PRIVATE_TERMS (comma separated)
or from a .private_terms file (one term per line), which is in .gitignore.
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
        print("The list is empty: set PRIVATE_TERMS or create .private_terms.")
        return 2
    pattern = re.compile("|".join(rf"(?<![^\W_]){re.escape(w)}(?![^\W_])" for w in words), re.IGNORECASE)
    files = subprocess.run(["git", "ls-files", "-co", "--exclude-standard", "-z"], capture_output=True, text=True, check=True).stdout.split("\0")
    hits = 0
    for name in filter(None, files):
        if pattern.search(name):
            hits += 1
            print(f"{name}: file name")
        for i, line in enumerate(Path(name).read_bytes().decode("utf-8", "ignore").splitlines(), 1) if Path(name).is_file() else ():
            if pattern.search(line):
                hits += 1
                print(f"{name}:{i}")
    print(f"{len(files) - 1} files, {hits} matches")
    return int(hits > 0)


if __name__ == "__main__":
    sys.exit(main())
