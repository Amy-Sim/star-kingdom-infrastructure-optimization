import argparse
import csv
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPLAY = ROOT / "results/frozen_order_replay.json"


def sha256(path):
    if not path.is_file():
        raise ValueError(f"Required input is missing or is not a file: {path}")
    return hashlib.sha256(path.read_bytes()).hexdigest()


def verify_hash(path, *allowed):
    actual = sha256(path)
    if actual not in allowed:
        raise ValueError(f"SHA-256 mismatch for {path.name}: got {actual}; expected {' or '.join(allowed)}")
    return actual


def require_columns(path, columns):
    with path.open(newline="", encoding="utf-8-sig") as stream:
        header = next(csv.reader(stream), [])
    missing = set(columns) - set(header)
    if missing or len(set(header)) != len(header):
        raise ValueError(f"Invalid CSV header in {path.name}; missing columns: {', '.join(sorted(missing))}")


def verify_raw(data_dir):
    specs = {
        "pipes.csv": ("Pipe ID", "Material", "Surface", "GPS x1", "GPS y1", "GPS x2", "GPS y2"),
        "train.csv": ("Pipe ID", "Date", "Cost"),
    }
    expected = json.loads(REPLAY.read_bytes())["input_sha256"]
    verified = {}
    for name, columns in specs.items():
        path = data_dir / name
        verified[name] = verify_hash(path, expected[f"data/{name}"])
        require_columns(path, columns)
    return verified


def fresh_directory(path):
    try:
        path.mkdir(parents=True, exist_ok=False)
    except FileExistsError as exc:
        raise ValueError(f"Output must be a fresh directory: {path}") from exc


def write_receipt(path, data):
    with path.open("x", encoding="utf-8", newline="\n") as stream:
        json.dump(data, stream, indent=2)
        stream.write("\n")


def parser_for(description):
    parser = argparse.ArgumentParser(description=description)
    parser.add_argument("--output-dir", type=Path, required=True)
    return parser
