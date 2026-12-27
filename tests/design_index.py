# ABOUTME: Checks the designs' index, and every dated document a tracked file names, against
# ABOUTME: the folder that holds them. The gate runs it, since no test reads docs/.
import re
import subprocess
import sys
from pathlib import Path

INDEX = "README.md"
# A row of the index: its first cell links one document of the folder.
ROW = re.compile(r"^\| \[[^\]]+\]\((?P<file>[^)/]+\.md)\) \|")
# A document of the folder, as any file names it: a date, a name, `.md`.
NAMED = re.compile(r"\b\d{4}-\d{2}-\d{2}-[a-z0-9-]+\.md\b")


def index_problems(folder: Path) -> list[str]:
    """What is wrong between the index and the folder's designs, one sentence each."""
    index = folder / INDEX
    if not index.is_file():
        return [f"{index.as_posix()} is missing"]
    rows = [
        match.group("file")
        for line in index.read_text(encoding="utf-8").splitlines()
        if (match := ROW.match(line))
    ]
    designs = sorted(path.name for path in folder.glob("*-design.md"))
    problems = [f"{name} has no row in the index" for name in designs if name not in rows]
    problems += [
        f"{name} has {rows.count(name)} rows in the index"
        for name in sorted(set(rows))
        if rows.count(name) > 1
    ]
    problems += [
        f"the index has a row for {name}, which is not in the folder"
        for name in sorted(set(rows))
        if not (folder / name).is_file()
    ]
    return problems


def dangling(folder: Path, files: list[Path]) -> list[str]:
    """Each dated document a file names that the folder does not hold, as `file: name`."""
    held = {path.name for path in folder.glob("*.md")}
    found = []
    for file in files:
        try:
            text = file.read_text(encoding="utf-8")
        except (UnicodeDecodeError, OSError):
            continue
        for name in sorted(set(NAMED.findall(text)) - held):
            found.append(f"{file.as_posix()} names {name}, which is not in {folder.as_posix()}")
    return found


def tracked_files() -> list[Path]:
    listed = subprocess.run(
        ["git", "ls-files", "-z"], capture_output=True, check=True
    ).stdout.decode("utf-8")
    return [Path(name) for name in listed.split("\0") if name]


if __name__ == "__main__":
    plans = Path(sys.argv[1])
    wrong = index_problems(plans) + dangling(plans, tracked_files())
    for sentence in wrong:
        print(sentence)
    if wrong:
        sys.exit(f"{len(wrong)} problems with the documents under {plans.as_posix()}")
    print(f"the index and every document named under {plans.as_posix()} agree with the folder")
