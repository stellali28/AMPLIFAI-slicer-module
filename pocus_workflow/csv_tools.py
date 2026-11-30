"""
csv_tools.py: two tiny helpers so the other scripts can treat a CSV file as a
list of dictionaries (one dictionary per row). You can open every CSV in Excel
to check what the scripts did.
"""
import csv
from pathlib import Path


def read_rows(path):
    path = Path(path)
    if not path.exists():
        return []           # if the path doesn't exist, return nothing 
    with open(path, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


def write_rows(path, rows, columns):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=columns, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)
