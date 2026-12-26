"""Diagnose broken CSV files and write a normalized copy."""
import argparse
import codecs
import csv
import io
import re
import sys
from collections import Counter
from pathlib import Path


def decode(data, encoding=None):
    """Return (text, encoding name)."""
    if encoding:
        return data.decode(encoding), encoding
    if data.startswith((codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)):
        return data.decode("utf-16"), "utf-16"
    if data.startswith(codecs.BOM_UTF8):
        return data.decode("utf-8-sig"), "utf-8-sig"
    return data.decode("utf-8"), "utf-8"


def read_rows(text, delimiter):
    return list(csv.reader(io.StringIO(text, newline=""), delimiter=delimiter))


def detect_delimiter(text):
    """Pick the delimiter that gives the most consistent number of columns."""
    best, best_score = ",", (0, 0)
    for d in ",;\t|":
        rows = [r for r in read_rows(text, d) if r][:200]
        if not rows:
            continue
        width, hits = Counter(map(len, rows)).most_common(1)[0]
        # When every comma sits between digits (1,5;2,5) they are probably decimals.
        decimals = d == "," and not re.search(r"(?<!\d),|,(?!\d)", text)
        score = (hits / len(rows), 0 if decimals else width)
        if width > 1 and score > best_score:
            best, best_score = d, score
    return best


def diagnose(rows):
    """Return a list of (row number or None, message). Rows are numbered from 1."""
    if not any(rows):
        return [(None, "file has no data")]
    first = next(i for i, r in enumerate(rows) if r)
    header, issues = rows[first], []
    for i, name in enumerate(header, 1):
        if not name.strip():
            issues.append((first + 1, f"column {i} has no name"))
    for name, n in Counter(h.strip().lower() for h in header if h.strip()).items():
        if n > 1:
            issues.append((first + 1, f"column name '{name}' appears {n} times"))
    seen = {}
    for number, row in enumerate(rows[first + 1:], first + 2):
        if not any(c.strip() for c in row):
            issues.append((number, "blank row"))
            continue
        if len(row) != len(header):
            issues.append((number, f"{len(row)} columns, header has {len(header)}"))
        key = tuple(row)
        if key in seen:
            issues.append((number, f"duplicate of row {seen[key]}"))
        else:
            seen[key] = number
        padded = sum(c != c.strip() for c in row)
        if padded:
            issues.append((number, f"extra spaces around {padded} value(s)"))
    return issues


def normalize(rows):
    """Trim values and drop blank rows. Ragged and duplicate rows are kept."""
    out = io.StringIO(newline="")
    csv.writer(out, lineterminator="\n").writerows(
        [c.strip() for c in r] for r in rows if any(c.strip() for c in r)
    )
    return out.getvalue()


def main(argv=None):
    p = argparse.ArgumentParser(prog="csvdoctor", description="Diagnose broken CSV files.")
    p.add_argument("file", type=Path)
    p.add_argument("--fix", type=Path, metavar="OUTPUT", help="write a trimmed, comma-separated UTF-8 copy")
    p.add_argument("--encoding", help="input encoding, for example cp1251")
    p.add_argument("--limit", type=int, default=20, help="issues to print (default 20)")
    a = p.parse_args(argv)
    try:
        text, encoding = decode(a.file.read_bytes(), a.encoding)
    except UnicodeDecodeError:
        p.error("could not decode the file; try --encoding cp1251 or --encoding cp1252")
    except (OSError, LookupError) as e:
        p.error(str(e))
    try:
        delimiter = detect_delimiter(text)
        rows = read_rows(text, delimiter)
    except csv.Error as e:
        p.error(str(e))
    issues = diagnose(rows)
    name = {",": "comma", ";": "semicolon", "\t": "tab", "|": "pipe"}[delimiter]
    print(f"{a.file}: {len(rows)} rows, {name}-separated, {encoding}")
    for number, message in issues[:max(0, a.limit)]:
        print(f"  row {number}: {message}" if number else f"  {message}")
    if len(issues) > a.limit:
        print(f"  … and {len(issues) - max(0, a.limit)} more")
    print(f"{len(issues)} issue(s)")
    if a.fix:
        try:
            with open(a.fix, "x", encoding="utf-8", newline="") as f:
                f.write(normalize(rows))
        except OSError as e:
            p.error(f"cannot write the copy: {e}")
        print(f"wrote {a.fix}")
    return 1 if issues else 0


if __name__ == "__main__":
    sys.exit(main())
