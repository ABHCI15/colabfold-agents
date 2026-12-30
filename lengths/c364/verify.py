"""Verify OpenBind-0 C364 lengths from the exported calls. Python 3.9+."""
import csv
import json
import math
import re
from pathlib import Path
from statistics import fmean, geometric_mean

ROOT = Path(__file__).resolve().parent
RUN = json.loads((ROOT / "run.json").read_text())


def read(name, count):
    with (ROOT / (name + ".csv")).open(newline="") as stream:
        rows = list(csv.DictReader(stream))
    assert len(rows) == count, name
    return rows


def check(x, y):
    assert math.isclose(float(x), float(y), abs_tol=6e-7), (x, y)


def group(records, **params):
    return [r for r in records if all(r[k] == str(v) for k, v in params.items())]


def calls(records, repeats, warm_flags=None):
    by_run = {}
    for row in records:
        run = by_run.setdefault(row.get("process", "1"), {})
        c = int(row["call"])
        assert c not in run and float(row["total_ms"]) > 0
        run[c] = float(row["total_ms"])
        if warm_flags is not None:
            assert row["warm"] == warm_flags[int(c in (2, 3))]
    assert len(by_run) == repeats
    assert all(set(vals) == {1, 2, 3} for vals in by_run.values())
    return [fmean(v[i] for v in by_run.values()) for i in (1, 2, 3)]


def digest(r, key):
    assert re.fullmatch("[a-f0-9]{64}", r[key])
    return r[key]


def outputs(records, bits, n, actual):
    records = group(records, precision_bits=bits, tokens=n)

    def files(mode, call):
        rows = group(records, attention=mode, call=call)
        out = {x["file_suffix"]: digest(x, "sha256") for x in rows}
        assert len(out) == len(rows) == 19
        return out

    a = files("default", 1)
    assert a == files("default", 2) == files("default", 3)
    assert all(r["best_pdb_sha256"] == a[".pdb"] for r in actual)
    b = files("dense", 1)
    assert a.keys() == b.keys()
    return sum(a[k] != b[k] for k in a)


def trend(row, src, comp):
    lo, hi, n = (int(comp[k]) for k in ("lower", "upper", "tokens"))
    assert lo < n < hi and hi - lo == 200 and lo % 200 == 0
    w = math.log(n / lo) / math.log(hi / lo)
    check(comp["weight_upper"], w)
    for col in ("stock_ms", "c234_ms", "c364_ms", "trunk_ms", "diffusion_ms", "confidence_ms"):
        ref = float(src[lo][col]) ** (1-w) * float(src[hi][col]) ** w
        check(comp[col + "_trend"], ref)
        check(comp[col + "_ratio"], float(row[col]) / ref)
    for k, slow, fast in (("c364", "stock", "c364"), ("c234", "stock", "c234"),
                          ("relative", "c234", "c364")):
        check(comp[k + "_ratio"], float(comp[slow + "_ms_ratio"]) / float(comp[fast + "_ms_ratio"]))
    check(comp["c364_trend"], float(comp["stock_ms_trend"]) / float(comp["c364_ms_trend"]))
    check(comp["c364_measured"], row["c364_speedup"])
    check(comp["c364_change_pct"], 100 * (float(comp["c364_ratio"]) - 1))


def side_measurements():
    logs = read("gh200-calls", 16)
    samples = read("gh200-samples", 614)
    mem = read("gh200-memory", 8)
    summary = read("gh200-boundary", 4)
    seen = set()
    for row in mem:
        key = {k: row[k] for k in ("source", "input", "bits", "tokens", "seed", "pad_max")}
        name = tuple(key.values())
        assert name not in seen
        seen.add(name)
        pair = group(logs, **key)
        trace = group(samples, **key)
        assert [int(t["index"]) for t in trace] == list(range(int(row["samples"])))
        assert int(row["peak_card_MiB"]) == max(int(v["used_MiB"]) for v in trace)
        assert int(row["peak_card_MiB"]) <= int(row["card_MiB"])
        assert row["first_MiB"] == trace[0]["used_MiB"]
        digest(row, "mem_sha256")
        assert [v["call"] for v in pair] == ["1", "2"]
        assert len({digest(v, "log_sha256") for v in pair}) == 1
        for k, v in zip(("cold", "warm"), pair):
            assert (v["recycles"], v["samples"], v["steps"]) == ("10", "5", "200")
            check(row[k + "_diffusion_ms"], v["diffusion_ms"])
            assert abs(float(v["total_ms"]) - sum(float(v[s + "_ms"])
                       for s in ("trunk", "diffusion", "confidence"))) < 20
        if row["source"] == "w1249":
            v, = group(summary, source="w1249", tokens=row["tokens"], bits=row["bits"])
            assert v["peak_card_MiB"] == row["peak_card_MiB"]
            assert all(v[k] == pair[1][k] for k in v.keys() & pair[1].keys())
    for b in (8, 16):
        a, c = group(summary, bits=b)
        assert (a["tokens"], c["tokens"]) == ("2048", "2049")
        print(f"GH200 {b:2}-bit, 2049 / 2048 time ratio {float(c['total_ms']) / float(a['total_ms']):.3f}x")
    a, c = group(logs, input="8wt6", call=2)
    assert [(v["pad_max"], v["sparse_trace"], v["dense_trace"]) for v in (a, c)] == [
        ("1408", "0", "520"), ("2048", "500", "20")]
    print(f"GH200 8wt6, warm time saved {100 * (1-float(c['total_ms']) / float(a['total_ms'])):.2f}%")
    other = read("faster", 9)
    base, = group(other, tokens=4000, mode="stock")
    for b in (8, 16):
        warm, = group(other, tokens=4000, mode=f"{b}-bit")
        print(f"faster {b:2}-bit, 4000 tokens {float(base['seconds']) / float(warm['seconds']):.3f}x")


def main():
    if not __debug__:
        raise RuntimeError("Run with Python assertions enabled")
    assert (RUN["recycles"], RUN["samples"], RUN["steps"], RUN["approx"]) == (10, 5, 200, 2)
    assert RUN["warm_calls"] == [2, 3] and RUN["redos"] == 0
    timing = read("timings", 28)
    extra = read("calls", 42)
    bench = read("benchmark-calls", 42)
    refs = read("reference-calls", 168)
    files = read("output-digests", 1064)
    dense = read("benchmark-attention", 14)
    dense_log = ROOT.parent.parent / "benchmarks" / "ob0-dense-calls.csv"
    controls = None
    if dense_log.is_file():
        with dense_log.open(newline="") as f:
            controls = group(csv.DictReader(f), commit="C364")
        assert len(controls) == 42
    trends = read("trends", 14)
    summary = read("summary", 4)
    jobs = {}
    for b in (8, 16):
        src = {}
        for panel, ns in (("standard", range(200, 1401, 200)), ("additional", RUN["tokens"])):
            std = panel == "standard"
            scores, previous, second, third, changes = [], [], [], [], []
            for n in ns:
                row, = group(timing, tokens=n, precision_bits=b, panel=panel)
                assert (int(row["tiles64"]), int(row["tail64"])) == ((n+63)//64, (n-1)%64+1)
                sha = digest(row, "job_sha256")
                assert jobs.setdefault(n, sha) == sha
                r = group(refs, panel=panel, tokens=n)
                stock = fmean(calls(group(r, arm="stock", precision_bits="default"), 1)[1:])
                old = fmean(calls(group(r, arm="C234", precision_bits=b), 1 if std else 2)[1:])
                check(row["stock_ms"], stock)
                check(row["c234_ms"], old)
                if std:
                    actual = group(bench, tokens=n, precision_bits=b)
                    ctrl, = group(dense, tokens=n, precision_bits=b)
                    assert all(v["sha"] == RUN["code"] and v["level"] == "2" for v in actual)
                    assert ctrl["sha"] == RUN["code"]
                    changed = int(ctrl["output_files_changed"])
                    check(ctrl["sparse_ms"], row["c364_ms"])
                    check(ctrl["stock_ms"], stock)
                    baseline = float(ctrl["dense_ms"])
                    assert 0 < baseline < math.inf
                    saved = baseline - float(ctrl["sparse_ms"])
                    check(ctrl["saved_ms"], saved)
                    check(ctrl["time_saved_pct"], 100 * saved / baseline)
                    if controls is not None:
                        run = group(controls, tokens=n, precision_bits=b)
                        for v in run:
                            assert v["sha"] == RUN["code"] and v["job_sha256"] == sha
                            assert v["binary_sha256"] == RUN["executable_sha256"]
                            assert (v["attention"], v["af3_fl_sp_mode"]) == ("dense", "0")
                            assert (v["token_merging"], v["level"]) == ("off", "2")
                            check(v["stock_ms"], stock)
                        check(baseline, fmean(calls(run, 1, ("no", "yes"))[1:]))
                    src[n] = row
                else:
                    actual = group(extra, tokens=n, bits=b)
                    changed = outputs(files, b, n, actual)
                    cmp, = group(trends, tokens=n, precision_bits=b)
                    trend(row, src, cmp)
                assert len({digest(z, "log_sha256") for z in actual}) == 1
                cold, x, y = calls(actual, 1, ("0", "1"))
                for key, v in zip(("first_ms", "warm2_ms", "warm3_ms"), (cold, x, y)):
                    check(row[key], v)
                elapsed = (x+y)/2
                check(row["c364_ms"], elapsed)
                for key in ("trunk_ms", "diffusion_ms", "confidence_ms"):
                    stage = fmean(float(u[key]) for u in actual if u["warm"] == "1")
                    check(row[key], stage)
                check(row["remainder_ms"], elapsed - sum(float(row[k + "_ms"])
                      for k in ("trunk", "diffusion", "confidence")))
                check(row["c364_speedup"], stock / elapsed)
                check(row["c234_speedup"], stock / old)
                check(row["relative_speedup"], old / elapsed)
                assert int(row["changed_files_vs_dense"]) == changed
                scores.append(stock / elapsed)
                previous.append(stock / old)
                second.append(stock / x)
                third.append(stock / y)
                changes.append(changed > 0)
            s, = group(summary, panel=panel, precision_bits=b)
            assert int(s["n"]) == len(ns) == len(set(ns)) == 7
            check(s["mean_tokens"], round(fmean(ns), 1))
            assert int(s["changed_from_dense"]) == sum(changes)
            new, old = geometric_mean(scores), geometric_mean(previous)
            check(s["c364"], new)
            check(s["c234"], old)
            check(s["warm2"], geometric_mean(second))
            check(s["warm3"], geometric_mean(third))
            check(s["gain_pct"], (new / old - 1)*100)
            check(s["time_saved_pct"], (1 - old / new)*100)
            print(f"{b:2}-bit {panel:10} {old:.6f}x -> {new:.6f}x")
    assert len(set(jobs.values())) == len(jobs) == 14
    original = ROOT.parent / "c234" / "inputs.csv"
    if original.is_file():
        with original.open() as f:
            existing = {int(r["tokens"]): r["json"] for r in csv.DictReader(f)}
        assert all(jobs[n] == existing[n] for n in RUN["tokens"])
    print("Verified 28 H100 results from 252 calls and 1,064 additional output digests.")


if __name__ == "__main__":
    main()
    side_measurements()
