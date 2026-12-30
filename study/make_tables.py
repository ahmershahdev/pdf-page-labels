"""Typeset verified measurements. No document text, labels, or image keys are exported."""
import csv
import json
import statistics
import sys
from collections import Counter, defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from sensitivity import sensitivity, visual
SOURCE = HERE / "derived"
OUT = HERE / "generated"
FRAMES = {"nist": "NIST", "arxiv": "arXiv", "govinfo": "GovInfo"}
NAMES = {
    "pypdf": "pypdf",
    "pymupdf": "PyMuPDF",
    "pdfminer.six": "pdfminer.six",
    "pdfplumber": "pdfplumber",
    "langchain.PyPDFLoader": "LC PyPDF",
    "langchain.PyMuPDFLoader": "LC PyMuPDF",
    "langchain.PDFPlumberLoader": "LC PDFPlumber",
    "langchain.PDFMinerLoader": "LC PDFMiner",
    "llamaindex.PDFReader": "LI PDFReader",
    "haystack.PyPDFToDocument+DocumentSplitter(page)": "Haystack",
}
PRIMARY = ("langchain.PyMuPDFLoader", "llamaindex.PDFReader")


def fmt(number):
    if number is None:
        return "n/a"
    if type(number) is int:
        return f"{number:,}".replace(",", r"\,")
    return str(number)


def rate(value):
    if value is None:
        return "n/a"
    return f"{100 * value:.1f}".replace("-", r"\ensuremath{-}")


def interval(pair):
    return "[" + ", ".join(map(rate, pair)) + "]" if pair is not None else "n/a"


def frac(a, b):
    return f"{fmt(a)}/{fmt(b)}" if b else "n/a"


def rows(name, data):
    text = "\n".join(" & ".join(map(fmt, row)) + r" \\" for row in data)
    (OUT / f"{name}.tex").write_text(text + "\n", encoding="ascii")


def interfaces(data):
    weighted, failures, fidelity, resources, secondary = [], [], [], [], []
    association = []
    for key, name in NAMES.items():
        cells = [data["tables"][f]["paths"][key] for f in FRAMES]
        nist = cells[0]
        weighted.append([name, *[rate(c["page_weighted"]) for c in cells],
                         rate(nist["document_weighted"]), rate(nist["conditional"]),
                         rate(nist["empty"])])
        failures.append([name, *[c["counts"]["errors"] for c in cells],
                         *[rate(c["coverage"]) for c in cells]])
        separate = [data["evidence"][f]["placement"]["paths"][key] for f in FRAMES]
        association.append([name, *[rate(c["coverage"]) for c in separate],
                            *[rate(c["physical"]) for c in separate]])
        totals = [data["evidence"][f]["resources"][key] for f in FRAMES]
        resources.append([name, sum(v["retries"] for v in totals),
                          sum(v["cpu"]["missing"] for v in totals),
                          *[f"{v['cpu']['median']:.2f}" if v["cpu"]["median"] is not None
                            else "n/a" for v in totals],
                          round(max(v["monitor_peak_rss"]["maximum"] for v in totals) / 2**20)])
        report = data["citations"]["nist"]
        native, dual = (report["counts"][key + "/" + arm] for arm in ("native", "dual"))
        fidelity.append([name, native["matched"], native["c1"], dual["c1"],
                         native["c2"], dual["c2"], native["joint"], dual["joint"]])
        secondary.append([name, *[v for f in ("arxiv", "govinfo") for arm in ("native", "dual")
                                  for v in (data["citations"][f]["counts"][key + "/" + arm]["joint"],
                                            data["citations"][f]["counts"][key + "/" + arm]["c2"])]])
    for name, table in (("retention", weighted), ("coverage", failures), ("fidelity", fidelity),
                        ("association", association),
                        ("resources", resources), ("secondary", secondary)):
        rows(name, table)


def frames(data):
    catalog, printed, checks, selection, matched, screen = [], [], [], [], [], []
    for f, name in FRAMES.items():
        frame = data["frames"][f]
        c = Counter(frame["catalog"])
        p = frame["printed"]
        a = p["agreement"]
        extra = data["additional"][f]
        s = Counter(data["citations"][f]["selection"])
        t = data["tables"][f]
        conflicts = Counter(frame["label_folio_conflicts"])
        catalog.append([name, t["screen"]["pages"], c["absent"], c["malformed"], c["valid"],
                        c["nonidentity"], c["nonempty_nonidentity"], c["empty"], c["duplicate"]])
        printed.append([name, p["pages"], p["status"].get("absent", 0),
                        frac(p["nonidentity_pages"], p["single_pages"]),
                        frac(p["nonidentity_documents"], p["documents"]), interval(p["wilson95"]),
                        frac(conflicts["different"], conflicts["eligible"])])
        checks.append([name, frac(*a["status"]), frac(*a["exact"]), frac(*a["joint"]),
                       frac(extra["status"], extra["total"]), frac(extra["exact"], extra["comparable"]),
                       frac(extra["joint"], extra["total"])])
        path = data["citations"][f]["counts"][PRIMARY[0] + "/native"]
        selection.append([name, s["scheduled"], s["no_reference_text"], s["no_unique_text_span"],
                          s["eligible"], s["no_anchor_documents"], s["selected"], path["c1_eligible"]])
        for k in PRIMARY:
            scores = data["citations"][f]["counts"]
            n, d = (scores[k + "/" + arm] for arm in ("native", "dual"))
            matched.append([name, NAMES[k], frac(n["eligible_matched"], n["c1_eligible"]),
                            frac(n["matched_joint"], n["eligible_matched"]),
                            frac(d["matched_joint"], d["eligible_matched"]),
                            d.get("adapter_uncertain_provenance", 0)])
        h = Counter(t["against_images"]["amended"])
        screen.append([name, t["screen"]["amended_positive"], h["presence_fp"], h["presence_fn"],
                       frac(h["literal_correct"], h["literal_eligible"]),
                       frac(h["document_tp"], h["document_tp"] + h["document_fn"]),
                       frac(h["document_tn"], h["document_tn"] + h["document_fp"])])
    for name, table in (("catalog", catalog), ("printed", printed), ("agreement", checks),
                        ("selection", selection), ("matched", matched), ("screen", screen)):
        rows(name, table)


def secondary_checks(data):
    alternate = sensitivity(data)
    inspection = visual(data)
    filtered = []
    for f, name in FRAMES.items():
        for key, subset in inspection[f].items():
            filtered.append([name, "Narrow" if key == "unverifiable" else "Broad", subset["retained"],
                             subset["pairs"] // 2, subset["documents"], rate(subset["gain"]),
                             rate(subset["navigation"]), rate(subset["all_navigation"])])
    rows("filtered", filtered)
    totals, link, controls, ambiguity = [], [], [], []
    for f, name in FRAMES.items():
        a = data["citations"][f]
        v = a["counts"]
        totals.append([name, a["joint_difference"]["n"], a["eligible_pairs"] // 2,
                       rate(a["joint_difference"]["estimate"]), interval(a["joint_difference"]["interval"]),
                       rate(a["navigation_difference"]["estimate"]), interval(a["navigation_difference"]["interval"])])
        for path in PRIMARY:
            observations = [v[path + "/" + arm] for arm in ("native", "dual", "physical_only", "label_only")]
            controls.append([name, NAMES[path], *[value for entry in observations
                                                   for value in (entry["joint"], entry["c2"])]])
            link.append([name, NAMES[path], *[value for entry in observations[:2]
                                              for value in (entry["joint"], entry["c2"],
                                                            rate(entry["joint_document_rate"]))]])
        reader = v[PRIMARY[1] + "/native"]
        ambiguity.append([name, *[a["ambiguity"].get(PRIMARY[1] + "/" + key, {}).get("exposed", 0)
                                  for key in ("empty", "duplicate")],
                          frac(reader.get("naive_correct", 0), reader.get("naive_eligible", 0)),
                          reader.get("naive_invalid", 0), reader.get("naive_wrong_target", 0),
                          reader.get("naive_verification_failed", 0)])
    rows("effects", totals)
    rows("policy", link)
    rows("controls", controls)
    rows("ambiguity", ambiguity)
    bars = []
    for f, name in FRAMES.items():
        v = data["citations"][f]["counts"]
        for path in PRIMARY:
            before, after = (v[path + "/" + arm] for arm in ("native", "dual"))
            n = before["attempted"]
            bars.append([name, NAMES[path],
                         *(rf"\scorebar{{{color}}}{{{x['c2']/n:.6f}}}{{{x['c2']}/{n}}}"
                           for color,x in (("ocean",before),("brick",after)))])
    rows("navigation", bars)
    rows("normalized", [[name, NAMES[k], *[value for arm in ("native", "dual")
                                          for c in [data["citations"][f]["counts"][k + "/" + arm]]
                                          for value in (c["c1"], c["normalized"], c["physical_correct"])]]
                        for f,name in FRAMES.items() for k in PRIMARY])
    display, movement, risks, times = [], [], [], []
    with (SOURCE / "citations.csv").open(encoding="utf8", newline="") as source:
        cases = defaultdict(dict)
        for r in csv.DictReader(source):
            if r["policy"] in {"native", "dual"}:
                cases[r["frame"], r["path"], r["document"], r["anchor"]][r["policy"]] = r
    for f, name in FRAMES.items():
        first, extra = alternate[f]["first"], alternate[f]["extra"]
        display.append([name, *[v[k] for k in ("pages", "documents", "conflicts") for v in (first, extra)],
                        rate(first["joint"]["gain"]), rate(extra["joint"]["gain"])])
        for path in PRIMARY:
            pairs = [(arms["native"], arms["dual"]) for (frame, p, _, _), arms in cases.items()
                     if frame == f and p == path]
            def changes(field):
                outcomes = Counter((a[field], b[field]) for a, b in pairs)
                return (outcomes["0", "1"], outcomes["1", "0"])
            def joint(r):
                return r["c1"] == "1" and r["c2"] == "1"
            movements = Counter((joint(a), joint(b)) for a, b in pairs)
            lost = Counter(b["adapter"] for a, b in pairs if a["c2"] == "1" and b["c2"] == "0")
            movement.append([name, NAMES[path], *changes("c1"), *changes("c2"),
                             movements[False, True], movements[True, False]])
            risks.append([name, NAMES[path],
                          sum(a["c1"] == "0" and a["c2"] == "1" for a, _ in pairs),
                          sum(a["c1"] == "1" and a["c2"] == "0" for a, _ in pairs),
                          lost["uncertain_provenance"], sum(lost.values()),
                          sum(b["adapter"] == "uncertain_provenance" for _, b in pairs)])
    for key, name in NAMES.items():
        totals = [data["evidence"][f]["resources"][key] for f in FRAMES]
        times.append([name, *[f"{v['elapsed']['median']:.2f}" for v in totals],
                      *[f"{v['cpu']['median']:.2f}" if v["cpu"]["median"] is not None
                        else "n/a" for v in totals],
                      round(max(v["monitor_peak_rss"]["maximum"] for v in totals) / 2**20)])
    for name, table in (("transcription", display), ("movement", movement),
                        ("risks", risks), ("times", times)):
        rows(name, table)


def numbers(data):
    p = data["primary"]
    frames = list(data["frames"].values())
    n = data["frames"]["nist"]
    printed = [f["printed"] for f in frames]
    extra = sum((Counter(v) for v in data["additional"].values()), Counter())
    def total(key):
        return [sum(r["agreement"][key][i] for r in printed) for i in (0, 1)]
    source = list(csv.DictReader((SOURCE / "interfaces.csv").read_text().splitlines()))
    failed = Counter(r["outcome"] for r in source if r["outcome"] != "ok")
    with (SOURCE / "citations.csv").open(encoding="utf8", newline="") as stream:
        paired = defaultdict(dict)
        for r in csv.DictReader(stream):
            if r["path"] in PRIMARY and r["policy"] in {"native", "dual"}:
                key = (r["frame"], r["document"], r["target"], r["path"])
                paired[key][r["policy"]] = r
    stats = dict(
        documents=sum(f["catalog"]["documents"] for f in frames),
        each=n["catalog"]["documents"], pages=sum(t["screen"]["pages"] for t in data["tables"].values()),
        paths=len(NAMES), reviewed=sum(r["documents"] for r in printed), perreview=n["printed"]["documents"],
        scheduled=sum(r["pages"] for r in printed), singles=sum(r["single_pages"] for r in printed),
        repeat=frac(*total("joint")), repeatstatus=frac(*total("status")), repeatexact=frac(*total("exact")),
        extra=frac(extra["joint"], extra["total"]), differences=extra["total"]-extra["joint"],
        extraexact=frac(extra["exact"], extra["comparable"]),
        extrastatus=frac(extra["status"], extra["total"]),
        runs=len(source), errors=failed.total(), timeouts=failed["timeout"], memory=failed["memory_limit"],
        encodings=failed["UnicodeEncodeError"], worker=failed["worker_failed"],
        limits=failed["LimitReachedError"], attempts=sum(sum(x.values()) for x in data["attempts"].values()),
        nistpositive=frac(*p["h1"]["nist"]), arxivpositive=frac(*p["h1"]["arxiv"]),
        malformed=n["catalog"].get("malformed", 0), contrast=interval(p["h1"]["bounds"]),
        nistvalid=n["catalog"]["valid"], htwoN=p["h2"]["n"],
        htwo=rate(p["h2"]["estimate"]), htwoCI=interval(p["h2"]["interval"]),
        pairedpages=data["evidence"]["nist"]["placement"]["h2"]["pages"],
        hthreeN=p["h3"]["joint_difference"]["n"], hthree=rate(p["h3"]["joint_difference"]["estimate"]),
        hthreeCI=interval(p["h3"]["joint_difference"]["interval"]),
        nav=rate(p["h3"]["navigation_difference"]["estimate"]),
        navCI=interval(p["h3"]["navigation_difference"]["interval"]), pairs=p["h3"]["eligible_pairs"],
        eligible=p["h3"]["eligible_pairs"] // len(PRIMARY),
        nistanchors=data["citations"]["nist"]["selected_anchors"],
        anchors=sum(c["selected_anchors"] for c in data["citations"].values()),
        auditcases=sum(v["manual_cases"] for v in data["evidence"].values()),
        seedcases=sum(min(10, c["selected_anchors"] * len(NAMES)) for c in data["citations"].values()),
        nistdraw=data["acquisition"]["nist"]["ranks"], govdraw=data["acquisition"]["govinfo"]["ranks"],
        govexcluded=data["acquisition"]["govinfo"]["ranks"]-data["acquisition"]["govinfo"]["retained"],
        nisteligible=data["acquisition"]["nist"]["eligible"],
    )
    for frame, prefix in zip(FRAMES, ("nist", "arxiv", "gov")):
        result = data["frames"][frame]
        d = result["printed"]
        stats[prefix + "incidence"] = frac(d["nonidentity_documents"], d["documents"])
        stats[prefix + "single"] = frac(d["nonidentity_pages"], d["single_pages"])
        stats[prefix + "selected"] = data["citations"][frame]["selected_anchors"]
        stats[prefix + "covered"] = data["citations"][frame]["counts"][PRIMARY[0]+"/native"]["c1_eligible"]
        stats[prefix + "validpages"] = data["tables"][frame]["paths"]["pymupdf"]["counts"]["eligible"]
        stats[prefix + "pos"] = result["catalog"].get("nonidentity", 0)
        stats[prefix + "errors"] = sum(r["outcome"] != "ok" for r in source if r["frame"] == frame)
        stats[prefix + "changes"] = data["evidence"][frame]["regressions"]
        stats[prefix + "subset"] = data["citations"][frame]["joint_difference"]["n"]
        stats[prefix + "nosingle"] = d["documents_without_single"]
        stats[prefix + "wilson"] = interval(result["wilson95"])
        stats[prefix + "bounds"] = interval(result["bounds"])
        stats[prefix + "comparable"] = frac(result["label_folio_conflicts"].get("different",0),
                                             result["label_folio_conflicts"].get("eligible",0))
        stats[prefix + "short"] = data["evidence"][frame]["placement"]["haystack_vs_pypdf"].get("short_documents",0)
        stats[prefix + "excess"] = data["evidence"][frame]["placement"]["haystack_vs_pypdf"].get("excess_documents",0)
        stats[prefix + "joint"] = rate(data["citations"][frame]["joint_difference"]["estimate"])
        stats[prefix + "loss"] = rate(-data["citations"][frame]["joint_difference"]["estimate"])
        stats[prefix + "nav"] = rate(data["citations"][frame]["navigation_difference"]["estimate"])
        links = defaultdict(list)
        gains = defaultdict(list)
        for (f, doc, target, path), arms in paired.items():
            if f != frame:
                continue
            a, b = arms["native"], arms["dual"]
            links[doc].append(int(b["c2"]) - int(a["c2"]))
            if a["c1"]:
                gains[doc].append(int(b["c1"]) * int(b["c2"]) - int(a["c1"]) * int(a["c2"]))
        stats[prefix + "allnav"] = rate(statistics.fmean(statistics.fmean(x) for x in links.values()))
        stats[prefix + "affected"] = sum(sum(z) != 0 for z in gains.values())
        stats[prefix + "fixed"] = sum(z == 1 for x in gains.values() for z in x)
        stats[prefix + "lost"] = sum(z == -1 for x in gains.values() for z in x)
        for arm in ("native", "dual"):
            items = [arms[arm] for (f, _, _, _), arms in paired.items() if f == frame]
            eligible = [r for r in items if r["c1"]]
            stats[prefix + arm + "joint"] = frac(sum(int(r["c1"]) * int(r["c2"]) for r in eligible), len(eligible))
            stats[prefix + arm + "nav"] = frac(sum(int(r["c2"]) for r in eligible), len(eligible))
            stats[prefix + arm + "all"] = frac(sum(int(r["c2"]) for r in items), len(items))
    stats["endpoints"] = sum(v["regressions"] for v in data["evidence"].values())
    stats["orphan"] = sum(v["unmatched_logs"] for v in data["evidence"].values())
    stats["archived"] = len(data["reruns"])
    stats["retries"] = stats["attempts"] - stats["runs"]
    stats["checkloss"] = sum(len(v["unverifiable"]) for v in json.loads((SOURCE / "visual.json").read_bytes()).values())
    stats["hbound"] = interval(data["evidence"]["nist"]["placement"]["h2"]["direct_minus_loader_bounds"])
    nist = data["evidence"]["nist"]
    caveats = nist["catalog"]["documents_by_issue"]
    stats["outofrange"] = caveats["out_of_range"]
    stats["nozero"] = caveats["missing_zero"]
    stats["missinglabels"] = nist["catalog"]["counts"]["pypdf_unrecovered"]
    stats["allvalid"] = sum(t["screen"]["pages_valid"] for t in data["tables"].values())
    stats["allabsent"] = sum(t["screen"]["pages_absent"] for t in data["tables"].values())
    stats["timemissing"] = sum(x["elapsed"]["missing"] for e in data["evidence"].values()
                               for x in e["resources"].values())
    stats["shortmatch"] = nist["placement"]["haystack_vs_pypdf"]["one_short_matching_prefix"]
    stats["excess"] = sum(e["placement"]["haystack_vs_pypdf"]["excess_documents"]
                          for e in data["evidence"].values())
    stats["excessunits"] = sum(e["placement"]["haystack_vs_pypdf"]["excess_units"]
                               for e in data["evidence"].values())
    stats["joined"] = sum(e["placement"]["haystack_vs_pypdf"]["joined_text_equal"]
                          for e in data["evidence"].values())
    stats["wrong"] = sum(c.get("failure_wrong_target",0) for a in data["citations"].values()
                         for path,c in a["counts"].items() if path.endswith("/native"))
    stats["exposed"] = sum(c["exposed"] for a in data["citations"].values() for c in a["ambiguity"].values())
    stats["policies"] = len(data["citations"]["nist"]["counts"]) // len(NAMES)
    stats.update({"shift" + k: v for k, v in data["shift"].items()})
    stats["cases"] = stats["anchors"] * stats["paths"]
    stats["scores"] = stats["cases"] * stats["policies"]
    stats["year"] = "2025"
    stats["congress"] = "118th"
    stats["snapshot"] = "November 2026"
    stats["freeze"] = "18 December 2026"
    stats["batch"] = "December 2026"
    stats["software"] = "3.14.6"
    stats["margin"] = 8
    stats["threshold"] = 90
    stats["model"] = "gpt-6.2-sol"
    stats["client"] = "0.177.4"
    stats["empty"] = nist["catalog"]["counts"]["pymupdf_explicit_mismatch"]
    stats["nistexplicitempty"] = data["tables"]["nist"]["paths"]["pymupdf"]["counts"]["explicit_empty_expected"]
    stats["directretained"] = nist["placement"]["paths"]["pymupdf"]["valid_nonidentity"]["exact_bounds"][0]
    stats["loaderretained"] = nist["placement"]["paths"][PRIMARY[0]]["valid_nonidentity"]["exact_bounds"][0]
    stats["totalempty"] = data["frames"]["nist"]["catalog"]["empty"]
    stats["nistnonempty"] = data["frames"]["nist"]["catalog"]["nonempty_nonidentity"]
    stats["emptyonly"] = data["frames"]["nist"]["catalog"]["nonidentity"] - stats["nistnonempty"]
    stats["govscreen"] = data["tables"]["govinfo"]["screen"]["amended_positive"]
    heuristic = data["tables"]["govinfo"]["against_images"]["amended"]
    stats["govliteral"] = frac(heuristic["literal_correct"], heuristic["literal_eligible"])
    stats["govfp"] = heuristic["document_fp"]
    stats["ntargets"] = stats["nistanchors"] * len(PRIMARY)
    stats["nisthay"] = data["tables"]["nist"]["paths"][list(NAMES)[-1]]["counts"]["covered"]
    stats["nisthayind"] = nist["placement"]["paths"][list(NAMES)[-1]]["counts"]["unique_pages"]
    stats["focal"] = len(PRIMARY)
    stats["active"] = stats["runs"] - stats["errors"]
    stats["unverified"] = sum(d["status"].get(k,0) for d in printed for k in ("unreadable", "ambiguous"))
    stats["eligdiagram"] = nist["placement"]["h2"]["documents"]
    stats["nistmalpages"] = data["tables"]["nist"]["screen"]["pages_malformed"]
    for k in ("some", "all", "none"):
        cohort = data["strata"]["nist"]["text_" + k]
        stats["group" + k] = frac(cohort["positive"], cohort["documents"])
    stats["arinvalid"] = data["citations"]["arxiv"]["counts"][PRIMARY[0]+"/native"]["failure_content_mismatch"]
    stats["armissing"] = data["citations"]["arxiv"]["counts"][PRIMARY[0]+"/dual"]["adapter_uncertain_provenance"]
    stats["gdecline"] = data["citations"]["govinfo"]["counts"][PRIMARY[0]+"/dual"]["adapter_uncertain_provenance"]
    stats["otherchanges"] = stats["encodings"] - 1
    stats["nistprintedloss"] = sum(e["c1"] == "0" and e["c2"] == "1" for (f, _, _, path), arms in paired.items()
                                    for e in [arms["native"]] if f == "nist" and path == PRIMARY[0])
    stats["nistexactlinks"] = data["citations"]["nist"]["counts"][PRIMARY[0]+"/native"]["c2"]
    stats["nistduallinks"] = data["citations"]["nist"]["counts"][PRIMARY[0]+"/dual"]["c2"]
    stats["nistlilinks"] = data["citations"]["nist"]["counts"][PRIMARY[1]+"/native"]["c2"]
    stats["nistlidual"] = data["citations"]["nist"]["counts"][PRIMARY[1]+"/dual"]["c2"]
    for key, value in data["packages"].items():
        stats["version" + key.replace("-", "").replace(".", "")] = value
    stats.update(confidence=95, replicates=10000, minimum=20, limit=5, timeout=300, memorycap=2,
                 seed="20261219", first=5, dpi=150, maxspan=12, minspan=3, perdoc=2,
                 maxsize=100, maxpages=2000, repeatfraction=20, groups=9, pergroup=67)
    return stats


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    data = json.loads((SOURCE / "summary.json").read_bytes())
    interfaces(data)
    frames(data)
    secondary_checks(data)
    values = numbers(data)
    (OUT / "numbers.tex").write_text("".join(
        rf"\expandafter\def\csname stat@{key}\endcsname{{{fmt(value)}}}" + "\n"
        for key, value in values.items()), encoding="ascii")
