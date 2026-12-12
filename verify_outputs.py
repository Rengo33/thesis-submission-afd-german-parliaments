"""Compare output filenames and exact table text with the reference run."""
from pathlib import Path

from config import OUT, ROOT


def verify(out=OUT, reference=ROOT / "results"):
    failures = []
    for folder, suffix in (("figures", ".pdf"), ("tables", ".txt")):
        expected = {p.name for p in (reference / folder).glob("*" + suffix)}
        found = {p.name for p in (out / folder).glob("*" + suffix)}
        if not expected:
            failures.append(f"No references in {reference / folder}")
        for name in sorted(expected - found):
            failures.append(f"Missing {folder}/{name}")
        for name in sorted(found - expected):
            print(f"Not in the reference run (left over from an earlier run?): {folder}/{name}")
        for name in sorted(expected & found):
            path = out / folder / name
            if folder == "tables" and path.read_bytes() != (reference / folder / name).read_bytes():
                failures.append(f"Text differs in {name}")
            if folder == "figures":
                with path.open("rb") as f:
                    if f.read(5) != b"%PDF-":
                        failures.append(f"Missing PDF header in {name}")
        print(f"{folder}: {len(found)} files, {len(expected)} expected")
    if failures:
        raise SystemExit("\n".join(failures))
    print("Filenames, PDF headers and table text match. Figure content requires a separate check.")


if __name__ == "__main__":
    verify()
