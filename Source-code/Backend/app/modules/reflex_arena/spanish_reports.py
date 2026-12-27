"""Standard-library helpers shared by offline Spanish reports."""
import csv
import json
from unicodedata import normalize


def norm(value):
    return " ".join(normalize("NFC", value).casefold().split())


def export(path, rows):
    fields = list(rows[0])
    with path.open("x", encoding="utf-8-sig", newline="") as out:
        writer = csv.writer(out)
        writer.writerow(fields)
        for row in rows:
            values = []
            for field in fields:
                v = row[field]
                if isinstance(v, list):
                    v = json.dumps(v, ensure_ascii=False)
                if isinstance(v, str) and v.lstrip().startswith(("=", "+", "-", "@")):
                    v = "'" + v
                values.append(v)
            writer.writerow(values)
