"""Secondary analysis using new literal readings with the same pages, matches and links."""
import json
import statistics
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from recalculate import DATA, PAIR, check, read


def joint(rows, field):
    pairs = defaultdict(dict)
    all_links = defaultdict(list)
    for r in rows:
        if r["path"] in PAIR and r["policy"] in ("dual", "native"):
            key = (r["document"], r["anchor"], r["path"])
            check(r["policy"] not in pairs[key], "Duplicate sensitivity condition")
            pairs[key][r["policy"]] = (int(r[field]) * int(r["c2"]) if r[field] else None, int(r["c2"]))
    groups = defaultdict(list)
    for (doc, anchor, path), pair in pairs.items():
        check(all((doc, anchor, p) in pairs for p in PAIR), "Missing paired path")
        check((pair["native"][0] is None) == (pair["dual"][0] is None), "Eligibility changed")
        all_links[doc].append(pair["dual"][1] - pair["native"][1])
        if pair["native"][0] is None:
            continue
        groups[doc].append([a - b for a, b in zip(pair["dual"], pair["native"], strict=True)])
    def mean(k):
        return statistics.fmean(statistics.fmean(x[k] for x in values)
                                for values in groups.values()) if groups else None
    return dict(documents=len(groups), pairs=sum(map(len, groups.values())),
                gain=mean(0), navigation=mean(1), all_documents=len(all_links),
                all_navigation=statistics.fmean(statistics.fmean(x) for x in all_links.values()))


def visual(data):
    cases = read("citations.csv")
    groups = json.loads((DATA / "visual.json").read_bytes())
    output = {}
    for frame, flags in groups.items():
        rows = [r for r in cases if r["frame"] == frame]
        all_ids = {int(r["target"]) for r in rows}
        check(all_ids == set(range(1, data["citations"][frame]["selected_anchors"] + 1)), frame)
        excluded = set()
        result = {}
        for name in ("unverifiable", "additional"):
            current = set(flags[name])
            check(len(current) == len(flags[name]) and current <= all_ids and not current & excluded, frame)
            excluded.update(current)
            subset = [row for row in rows if int(row["target"]) not in excluded]
            result[name] = dict(retained=len(all_ids - excluded), **joint(subset, "c1"))
        output[frame] = result
    check(output.keys() == data["frames"].keys(), "Missing visual review")
    return output


def compare_readings(pages, rows, frame, data):
    agreement = data["additional"][frame]
    original = data["frames"][frame]
    check(len(pages) == agreement["total"] == agreement["status"], frame)
    singles = [r for r in pages if r["single"] == "1"]
    check(len(singles) == agreement["comparable"], frame)
    check(sum(int(r["exact"]) for r in singles) == agreement["exact"], frame)
    results = {}
    for variant, field in (("first", "c1"), ("extra", "extra_c1")):
        different = [r for r in singles if r[variant + "_diff"] == "1"]
        conflicts = [r for r in singles if r[variant + "_conflict"] == "1"]
        results[variant] = dict(pages=len(different), documents=len({r["document"] for r in different}),
                                conflicts=len(conflicts), joint=joint(rows, field))
    recorded = original["printed"]
    check(results["first"]["pages"] == recorded["nonidentity_pages"], frame)
    check(results["first"]["documents"] == recorded["nonidentity_documents"], frame)
    check(results["first"]["conflicts"] == original["label_folio_conflicts"].get("different", 0), frame)
    for name in ("first", "extra"):
        effect = results[name]["joint"]
        check(effect["pairs"] == data["citations"][frame]["eligible_pairs"], frame)
        check(effect["documents"] == data["citations"][frame]["joint_difference"]["n"], frame)
    baseline = data["citations"][frame]["joint_difference"]["estimate"]
    if baseline is not None:
        check(abs(results["first"]["joint"]["gain"] - baseline) < 1e-12, frame)
    return results


def sensitivity(data):
    pages, rows = read("readings.csv"), read("citations.csv")
    check(len(pages) == 603, "Unexpected reading schedule")
    return {f: compare_readings([r for r in pages if r["frame"] == f],
                                [r for r in rows if r["frame"] == f], f, data)
            for f in data["frames"]}


if __name__ == "__main__":
    summary = json.loads((DATA / "summary.json").read_bytes())
    print(json.dumps(dict(transcription=sensitivity(summary), visual=visual(summary)), indent=2))
