"""Recompute the three primary contrasts using only the derived CSV tables."""
import csv
import hashlib
import json
import math
import random
import statistics
from collections import defaultdict
from pathlib import Path

DATA = Path(__file__).resolve().parent / "derived"
DIRECT = "pymupdf"
WRAPPER = "langchain.PyMuPDFLoader"
PAIR = {WRAPPER, "llamaindex.PDFReader"}


def read(name):
    with (DATA / name).open(encoding="utf8", newline="") as source:
        return list(csv.DictReader(source))


def check(condition, message):
    if not condition:
        raise ValueError(message)


def wilson(k, n):
    z = statistics.NormalDist().inv_cdf(.975)
    p = k/n
    radius = z * math.sqrt(n*p*(1-p) + z*z/4)
    return [(k + z*z/2 + s*radius) / (n + z*z) for s in (-1, 1)]


def catalog(groups):
    def counts(frame):
        x = groups[frame]
        return (sum(int(r["nonidentity"]) for r in x), len(x),
                sum(r["state"] not in {"valid", "absent"} for r in x))
    a, n, u = counts("nist")
    b, m, v = counts("arxiv")
    x, y = a/n, b/m
    left, right = wilson(a, n), wilson(b, m)
    return dict(nist=[a, n], arxiv=[b, m], estimate=x-y,
                interval=[x-y-math.hypot(x-left[0], right[1]-y),
                          x-y+math.hypot(left[1]-x, y-right[0])],
                bounds=[x-y-v/m, x-y+u/n], suspended=max(u/n, v/m) > .05)


def paired(effects, label):
    n = len(effects)
    if not n:
        return dict(n=0, estimate=None, interval=None, descriptive=True)
    seed = hashlib.sha256(f"20261219:heldout:nist:{label}".encode()).digest()
    rng = random.Random(int.from_bytes(seed, "big"))
    values = [statistics.fmean(rng.choices(effects, k=n)) for _ in range(10000)]
    q = statistics.quantiles(values, n=40, method="inclusive")
    return dict(n=n, estimate=statistics.fmean(effects), interval=[q[0], q[-1]], descriptive=n < 20)


def recompute():
    groups = defaultdict(list)
    for row in read("documents.csv"):
        groups[row["frame"]].append(row)
    check({k: len(v) for k, v in groups.items()} == dict(nist=100, arxiv=100, govinfo=100),
          "Incorrect frame sizes")
    paths = read("interfaces.csv")
    cells = {(r["frame"], r["document"], r["path"]): r for r in paths}
    check(len(cells) == len(paths) == 3000, "Incorrect interface grid")
    citations = defaultdict(dict)
    for row in read("citations.csv"):
        if row["frame"] != "nist" or row["path"] not in PAIR:
            continue
        cell = citations[row["document"]]
        key = row["anchor"], row["path"], row["policy"]
        check(key not in cell, "Duplicated citation case")
        cell[key] = row
    retention, gain, navigation = [], [], []
    pairs = 0
    for doc in groups["nist"]:
        i = doc["document"]
        if doc["state"] == "valid" and doc["nonidentity"] == "1":
            a, b = (cells["nist", i, p] for p in (DIRECT, WRAPPER))
            retention.append((int(a["retained"]) - int(b["retained"])) / int(doc["pages"]))
        scores = citations[i]
        movement, joint = [], []
        for anchor in sorted({k[0] for k in scores}):
            cases = [scores[anchor, path, arm] for path in sorted(PAIR) for arm in ("native", "dual")]
            if all(r["c1"] == "" for r in cases):
                continue
            check(all(r["c1"] in ("0", "1") for r in cases), "Inconsistent eligibility")
            for a, b in zip(cases[::2], cases[1::2]):
                joint.append(int(b["c1"])*int(b["c2"]) - int(a["c1"])*int(a["c2"]))
                movement.append(int(b["c2"]) - int(a["c2"]))
        if joint:
            pairs += len(joint)
            gain.append(statistics.fmean(joint))
            navigation.append(statistics.fmean(movement))
    contrast = paired(gain, "joint")
    safeguard = paired(navigation, "navigation")
    support = None if contrast["descriptive"] else (
        contrast["interval"][0] > 0 and safeguard["estimate"] >= 0)
    return dict(h1=catalog(groups), h2=paired(retention, "retention"),
                h3=dict(joint_difference=contrast, navigation_difference=safeguard,
                        eligible_pairs=pairs, support=support))


def compare(actual, expected, path="primary"):
    if isinstance(actual, dict):
        for k, v in actual.items():
            compare(v, expected[k], path + "." + k)
    elif isinstance(actual, list):
        check(len(actual) == len(expected), path)
        for a, b in zip(actual, expected):
            compare(a, b, path)
    elif isinstance(actual, float):
        check(math.isclose(actual, expected, rel_tol=0, abs_tol=1e-12), path)
    else:
        check(actual == expected, path)


if __name__ == "__main__":
    results = recompute()
    compare(results, json.loads((DATA / "summary.json").read_bytes())["primary"])
    print(json.dumps(results, indent=2))
    print("MATCH. Suspended or descriptive contrasts do not establish support.")
