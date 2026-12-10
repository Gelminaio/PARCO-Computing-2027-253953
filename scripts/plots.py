#!/usr/bin/env python3
#tables and figures of make bench, in the folder of each bench.csv: python3 scripts/plots.py [results/<host> ...]
#without arguments every folder of results/ that has a bench.csv; the figures are as wide as the IEEE columns

import csv
import math
import os
import statistics
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import ticker
from matplotlib.container import ErrorbarContainer

#the two smallest graphs count in a few milliseconds: tables only, no figures
SMALL = ["ego-Facebook", "ca-AstroPh"]
#one color and one marker per graph, or per series in the claim; markers and dashes for black and white printing
COLORS = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac", "#008a17"]
MARKERS = ["o", "s", "^", "D", "v", "P"]
DASHES = ["-", "--", "-."]
GRAPH = {"com-DBLP": 0, "roadNet-CA": 1, "com-Youtube": 2, "as-Skitter": 3, "com-LiveJournal": 4, "com-Orkut": 5}
GRAY = "#666666"
#inches: one IEEE column, both columns
COLUMN, PAGE = 3.5, 7.1

#DejaVu Sans comes with matplotlib, so the figures look the same on every machine
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 8, "axes.titlesize": 8, "axes.labelsize": 8, "legend.fontsize": 7,
    "xtick.labelsize": 7, "ytick.labelsize": 7, "pdf.fonttype": 42, "axes.edgecolor": "#c2c2c2", "axes.grid": True,
    "grid.color": "#e7e7e7", "grid.linewidth": 0.6, "lines.linewidth": 1.2, "lines.markersize": 4,
    "legend.frameon": False, "axes.titlepad": 3,
})


def pct(xs, q):
    #percentile with linear interpolation, like numpy.percentile: pct(xs, 0.9) is the 90th
    xs = sorted(xs)
    pos = q * (len(xs) - 1)
    i = int(pos)
    j = min(i + 1, len(xs) - 1)
    return xs[i] + (xs[j] - xs[i]) * (pos - i)


def rows(path):
    #csv lines, without the ones that start with #
    if not os.path.exists(path):
        return []
    with open(path) as f:
        return list(csv.reader(line for line in f if line.strip() and not line.startswith("#")))


def snap_triangles():
    t = {}
    for line in open("datasets.txt"):
        cols = line.split()
        if cols and not cols[0].startswith("#"):
            t[cols[0]] = int(cols[3])
    return t


def summarize(folder):
    #one entry per setting (graph, order, step, schedule, bind, threads), with the times of runs 1..RUNS
    times, imbalance, triangles = {}, {}, {}
    for graph, order, step, kind, chunk, bind, threads, run, seconds, lam, t in rows(folder + "/bench.csv"):
        schedule = kind if kind in ("-", "guided") or chunk == "0" else kind + "," + chunk
        key = (graph, order, step, schedule, bind, int(threads))
        if t != "-":
            triangles.setdefault(graph, set()).add(int(t))
        if run != "0":
            times.setdefault(key, []).append(float(seconds))
            if lam != "-":
                imbalance.setdefault(key, []).append(float(lam))

    #every run of every setting, warm-up included, must give SNAP's count
    snap = snap_triangles()
    for graph, ts in triangles.items():
        if ts != {snap.get(graph)}:
            sys.exit("%s: wrong triangle count %s, SNAP says %s" % (graph, sorted(ts), snap.get(graph)))

    s = {}
    for key, xs in times.items():
        s[key] = {"runs": len(xs), "median": statistics.median(xs), "p10": pct(xs, 0.1), "p90": pct(xs, 0.9),
                  "min": min(xs), "max": max(xs)}
        if key in imbalance:
            s[key]["imbalance"] = statistics.median(imbalance[key])
    #speedup over the sequential count of the same order; the p90 one uses the 90th percentile of the time
    for key, e in s.items():
        base = s.get(key[:2] + ("seq", "-", "-", 1))
        if key[2] == "omp" and base is not None:
            e["speedup"] = base["median"] / e["median"]
            e["speedup_p90"] = base["median"] / e["p90"]
            e["efficiency"] = e["speedup"] / key[5]
    return s, triangles


def write_summary(folder, s):
    #csv.writer puts "dynamic,64" in quotes
    with open(folder + "/summary.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["graph", "order", "step", "schedule", "bind", "threads", "runs", "median", "p10", "p90", "min",
                    "max", "speedup", "efficiency", "imbalance"])
        for key in sorted(s):
            e = s[key]
            w.writerow(list(key) + [e["runs"]] + ["%.6f" % e[k] for k in ("median", "p10", "p90", "min", "max")]
                       + ["%.3f" % e[k] if k in e else "" for k in ("speedup", "efficiency", "imbalance")])
    print("  " + folder + "/summary.csv")


def chunk_limits(folder, s):
    #limit of the speedup with dynamic,c: sequential count / heaviest chunk of c rows, chunks runs 3 times
    runs = {}
    for graph, order, c, first, last, heaviest, total, limit, t in rows(folder + "/chunks.csv"):
        runs.setdefault((graph, order, int(c)), []).append((float(heaviest), int(first), int(last)))
    lim = {}
    for (graph, order, c), xs in runs.items():
        base = s.get((graph, order, "seq", "-", "-", 1))
        if base is None or min(xs)[0] <= 0:
            continue
        #the run in the middle gives the limit and the rows, the other two the lowest and the highest limit
        xs.sort()
        heaviest, first, last = xs[(len(xs) - 1) // 2]
        lim[(graph, order, c)] = {"limit": base["median"] / heaviest, "low": base["median"] / xs[-1][0],
                                  "high": base["median"] / xs[0][0], "heaviest": heaviest, "first": first,
                                  "last": last, "same": len({x[1:] for x in xs}) == 1}
    return lim


def series(s, graph, order, schedule, bind):
    #threads, speedup and speedup of the p90 time of one setting, sorted by threads
    pts = sorted((k[5], e["speedup"], e["speedup_p90"]) for k, e in s.items()
                 if k[:5] == (graph, order, "omp", schedule, bind) and "speedup" in e)
    return [p[0] for p in pts], [p[1] for p in pts], [p[2] for p in pts]


def machine(folder):
    #cpu model, sockets and physical cores, from lscpu in sysinfo.txt
    info = {"model": "", "sockets": 0, "per_socket": 0}
    if os.path.exists(folder + "/sysinfo.txt"):
        for line in open(folder + "/sysinfo.txt"):
            if line.startswith("Model name:"):
                info["model"] = line.split(":", 1)[1].strip()
            elif line.startswith("Core(s) per socket:"):
                info["per_socket"] = int(line.split(":")[1])
            elif line.startswith("Socket(s):"):
                info["sockets"] = int(line.split(":")[1])
    info["cores"] = info["sockets"] * info["per_socket"]
    return info


def line(ax, x, y, y90, color, marker, label, dash="-"):
    #median with a bar down to the speedup of the p90 time
    ax.errorbar(x, y, yerr=[[a - b for a, b in zip(y, y90)], [0] * len(y)], color=color, marker=marker,
                linestyle=dash, label=label, capsize=1.5, elinewidth=0.7)


def threads_axis(ax, ticks, cores, width):
    #threads on a log2 scale, a tick at every count measured and a label where there is room
    #(width = inches of the axes; two labels at least 0.18 inches apart)
    ax.set_xscale("log", base=2)
    ax.set_xlim(min(ticks) / 1.2, max(ticks) * 1.2)
    ax.set_xticks(ticks)
    gap = 0.18 * max(math.log2(max(ticks) / min(ticks)), 1) / width
    shown = []
    for t in [max(ticks), min(ticks), cores, 2, 4, 8, 24, 48, 16, 32, 64, 12, 128, 6, 20]:
        if t in ticks and all(abs(math.log2(t / u)) >= gap for u in shown):
            shown.append(t)
    ax.set_xticklabels([str(t) if t in shown else "" for t in ticks])
    ax.xaxis.set_minor_locator(ticker.NullLocator())
    ax.set_xlabel("threads (log scale)")
    #with more threads than cores, a line where the cores end
    if 0 < cores < max(ticks):
        ax.axvline(cores, color=GRAY, linewidth=0.6)
        ax.text(cores * 1.05, 0.03, "%d cores" % cores, color=GRAY, va="bottom", ha="left", fontsize=6.5,
                transform=ax.get_xaxis_transform())


def log2_axis(ax, top):
    #speedup on a log2 scale, from 1 to top
    ax.set_yscale("log", base=2)
    ax.set_ylim(0.8, top)
    ax.set_yticks([2 ** i for i in range(8) if 2 ** i < top])
    ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, p: "%g" % v))
    ax.yaxis.set_minor_locator(ticker.NullLocator())


def save(fig, folder, name, ncol, order=(), inside=None):
    #one legend entry per label, in the given order, with the line of an errorbar but not its bars;
    #the legend goes in the upper left corner of the axes inside, or under the axes but still in the figure,
    #so that the pdf keeps the width and height asked
    entries = {}
    for ax in fig.axes:
        for h, l in zip(*ax.get_legend_handles_labels()):
            entries.setdefault(l, h[0] if isinstance(h, ErrorbarContainer) else h)
    labels = [l for l in order if l in entries] + [l for l in entries if l not in order]
    handles = [entries[l] for l in labels]
    if inside is not None:
        inside.legend(handles, labels, loc="upper left", ncol=ncol, columnspacing=1.0, handlelength=2.0,
                      frameon=True, framealpha=1, facecolor="white", edgecolor="none")
        fig.tight_layout(pad=0.3)
    else:
        rows = math.ceil(len(labels) / ncol)
        fig.tight_layout(pad=0.3, rect=(0, (0.05 + 0.15 * rows) / fig.get_figheight(), 1, 1))
        fig.legend(handles, labels, loc="lower center", ncol=ncol, bbox_to_anchor=(0.5, 0), borderaxespad=0.2,
                   columnspacing=1.2, handlelength=2.4)
    fig.savefig(folder + "/" + name)
    plt.close(fig)
    print("  " + folder + "/" + name)


def fig_scaling(folder, s, graphs):
    #1 strong scaling, degree order, dynamic,64, close: speedup and efficiency
    graphs = [g for g in graphs if series(s, g, "degree", "dynamic,64", "close")[0]]
    if not graphs:
        return
    fig, (top, bottom) = plt.subplots(2, 1, figsize=(COLUMN, 3.0), sharex=True,
                                      gridspec_kw={"height_ratios": [3, 2]})
    ticks, emax = [], 1.0
    for g in graphs:
        x, y, y90 = series(s, g, "degree", "dynamic,64", "close")
        c, m = COLORS[GRAPH.get(g, 0)], MARKERS[GRAPH.get(g, 0)]
        line(top, x, y, y90, c, m, g)
        bottom.plot(x, [a / b for a, b in zip(y, x)], color=c, marker=m)
        ticks = sorted(set(ticks) | set(x))
        emax = max([emax] + [a / b for a, b in zip(y, x)])
    top.plot(ticks, ticks, color=GRAY, linestyle=(0, (3, 2)), linewidth=0.8, label="ideal")
    top.set_ylim(0, max(ticks) * 1.05)
    top.set_ylabel("speedup over the\nsequential count")
    bottom.set_ylim(0, emax * 1.08)
    bottom.set_ylabel("efficiency")
    cores = machine(folder)["cores"]
    threads_axis(top, ticks, cores, COLUMN - 0.6)
    threads_axis(bottom, ticks, cores, COLUMN - 0.6)
    top.set_xlabel("")
    save(fig, folder, "fig-scaling.pdf", 2, graphs + ["ideal"], top)


def fig_claim(folder, s, lim):
    #3 the id order against the degree order, and the limits of chunks of 64 and of 1 rows: dotted line at the
    #median of the chunks runs, band from their min to their max, value on the right
    runs = [("degree", "dynamic,64"), ("id", "dynamic,64"), ("id", "dynamic,1")]
    graphs = [g for g in ("com-Youtube", "as-Skitter", "com-LiveJournal")
              if series(s, g, "id", "dynamic,64", "close")[0]]
    if not graphs:
        return
    fig, axes = plt.subplots(1, len(graphs), figsize=(PAGE, 2.2), squeeze=False)
    for ax, g in zip(axes[0], graphs):
        ticks = []
        for i, (order, schedule) in enumerate(runs):
            x, y, y90 = series(s, g, order, schedule, "close")
            if x:
                line(ax, x, y, y90, COLORS[i], MARKERS[i], "%s order, %s" % (order, schedule), DASHES[i])
                ticks = sorted(set(ticks) | set(x))
        ax.plot(ticks, ticks, color=GRAY, linestyle=(0, (3, 2)), linewidth=0.8, label="ideal")
        limits = sorted((lim[(g, "id", c)]["limit"], i, c) for i, c in ((1, 64), (2, 1)) if (g, "id", c) in lim)
        for value, i, c in limits:
            e = lim[(g, "id", c)]
            ax.axhspan(e["low"], e["high"], color=COLORS[i], alpha=0.2, linewidth=0)
            ax.axhline(value, color=COLORS[i], linestyle=":", linewidth=1.1, label="limit, chunks of %d" % c)
        #two values less than 25% apart would overlap: one label if they round the same, else one above, one below
        texts = ["%.1f" % v for v, i, c in limits]
        if len(limits) == 2 and limits[1][0] < limits[0][0] * 1.25:
            if texts[0] == texts[1]:
                labels = [(math.sqrt(limits[0][0] * limits[1][0]), texts[0], "center")]
            else:
                labels = [(limits[0][0], texts[0], "top"), (limits[1][0], texts[1], "bottom")]
        else:
            labels = [(v, t, "center") for (v, i, c), t in zip(limits, texts)]
        for value, text, va in labels:
            ax.text(1.01, value, text, va=va, ha="left", fontsize=6.5, transform=ax.get_yaxis_transform())
        ax.set_title(g)
        log2_axis(ax, max([max(ticks)] + [v for v, i, c in limits]) * 1.4)
        threads_axis(ax, ticks, machine(folder)["cores"], PAGE / len(graphs) - 0.5)
    axes[0][0].set_ylabel("speedup over the sequential\ncount of the same order")
    save(fig, folder, "fig-claim.pdf", 3, ["degree order, dynamic,64", "ideal", "id order, dynamic,64",
                                           "limit, chunks of 64", "id order, dynamic,1", "limit, chunks of 1"])


def fig_schedules(folder, s, lim):
    #4 every schedule with all the threads: count time of both orders, and for dynamic,c its lower bound,
    #the larger of sequential time / threads and the heaviest chunk
    names = ["static", "guided", "dynamic,1", "dynamic,16", "dynamic,64", "dynamic,256", "dynamic,1024"]
    keys = [k for k in s if k[2] == "omp" and k[4] == "close" and k[3] == "static"]
    if not keys:
        return
    pmax = max(k[5] for k in keys)
    graphs = [g for g in ("roadNet-CA", "com-Youtube", "as-Skitter", "com-LiveJournal")
              if (g, "degree", "omp", "static", "close", pmax) in s]
    fig, axes = plt.subplots(1, len(graphs), figsize=(PAGE, 2.3), squeeze=False)
    for ax, g in zip(axes[0], graphs):
        for i, order in enumerate(("degree", "id")):
            x, y, y90, bx, by = [], [], [], [], []
            base = s.get((g, order, "seq", "-", "-", 1))
            for j, n in enumerate(names):
                e = s.get((g, order, "omp", n, "close", pmax))
                if e:
                    x.append(j + (i - 0.5) * 0.3)
                    y.append(e["median"] * 1000)
                    y90.append(e["p90"] * 1000)
                c = int(n.split(",")[1]) if n.startswith("dynamic") else 0
                if base and (g, order, c) in lim:
                    bx.append(j + (i - 0.5) * 0.3)
                    by.append(max(base["median"] / pmax, lim[(g, order, c)]["heaviest"]) * 1000)
            ax.errorbar(x, y, yerr=[[0] * len(y), [b - a for a, b in zip(y, y90)]], color=COLORS[i],
                        marker=MARKERS[i], linestyle="none", label=order + " order", capsize=1.5, elinewidth=0.7)
            ax.plot(bx, by, color="#191919", marker="_", markersize=7, markeredgewidth=1.2, linestyle="none",
                    label="lower bound")
        ax.set_yscale("log")
        ax.yaxis.set_major_formatter(ticker.FuncFormatter(lambda v, p: "%g" % v))
        ax.yaxis.set_minor_formatter(ticker.NullFormatter())
        ax.set_xticks(range(len(names)))
        ax.set_xticklabels([n.replace("dynamic,", "dyn ") for n in names], rotation=50, ha="right",
                           rotation_mode="anchor")
        ax.set_xlim(-0.6, len(names) - 0.4)
        ax.xaxis.set_minor_locator(ticker.NullLocator())
        ax.set_title(g)
    axes[0][0].set_ylabel("count time with %d\nthreads (ms, log scale)" % pmax)
    save(fig, folder, "fig-schedules.pdf", 3, ["degree order", "id order", "lower bound"])


def fig_mapping(folder, s):
    #5 close against spread, degree order, dynamic,64: time with close / time with spread, above 1 spread is faster
    graphs = [g for g in ("com-Youtube", "as-Skitter", "com-LiveJournal", "com-Orkut")
              if series(s, g, "degree", "dynamic,64", "spread")[0]]
    if not graphs:
        return
    fig, ax = plt.subplots(figsize=(COLUMN, 2.2))
    ticks = []
    for g in graphs:
        pts = []
        for k, e in sorted(s.items()):
            close = s.get(k[:4] + ("close", k[5]))
            if k[:5] == (g, "degree", "omp", "dynamic,64", "spread") and close:
                pts.append((k[5], close["median"] / e["median"]))
        ax.plot([p[0] for p in pts], [p[1] for p in pts], color=COLORS[GRAPH.get(g, 0)],
                marker=MARKERS[GRAPH.get(g, 0)], label=g)
        ticks = sorted(set(ticks) | {p[0] for p in pts})
    ax.axhline(1, color=GRAY, linewidth=0.8)
    ax.set_ylabel("close time / spread time\n(above 1 spread is faster)")
    threads_axis(ax, ticks, machine(folder)["cores"], COLUMN - 0.6)
    save(fig, folder, "fig-mapping.pdf", 2, graphs)


def tables(folder, s, triangles, lim, graphs):
    out = []
    info, name = {}, None
    for l in open(folder + "/graphs.txt") if os.path.exists(folder + "/graphs.txt") else []:
        w = l.split()
        if l.startswith("== "):
            name = w[1]
        elif name and w and w[0] in ("n", "m"):
            info[(name, w[0])] = w[1]
        elif name and w and w[0] == "degree":
            info[(name, "degree")] = l.split(None, 1)[1].strip()
    pmax = max([k[5] for k in s if k[2] == "omp"] or [1])
    m = machine(folder)
    out.append("machine: %s, %d sockets x %d cores; up to %d threads" % (m["model"], m["sockets"], m["per_socket"],
               pmax))

    out.append("")
    out.append("graphs: vertices, edges and degrees (graphinfo), triangles (every run, equal to SNAP)")
    for g in graphs:
        out.append("  %-16s %10s %11s  %-30s %11s" % (g, info.get((g, "n"), "-"), info.get((g, "m"), "-"),
                   info.get((g, "degree"), "-"), " ".join(str(t) for t in sorted(triangles[g]))))

    def med(g, order, step, schedule="-", bind="-", threads=1):
        e = s.get((g, order, step, schedule, bind, threads))
        return "%8.4f" % e["median"] if e else "%8s" % "-"
    out.append("")
    out.append("median seconds: load, orient and sequential count in both orders, count with %d threads "
               "(dynamic,64, close) and its speedup, median [p90]" % pmax)
    out.append("  %-16s %8s %8s %8s %8s %8s %8s %8s  %s" % ("graph", "load", "or.deg", "or.id", "seq.deg", "seq.id",
               "P.deg", "P.id", "speedup"))
    speedups = []
    for g in graphs:
        e = s.get((g, "degree", "omp", "dynamic,64", "close", pmax), {})
        if "speedup" in e:
            speedups.append(e["speedup"])
        out.append("  %-16s %s %s %s %s %s %s %s  %s" % (g, med(g, "degree", "load"), med(g, "degree", "orient"),
                   med(g, "id", "orient"), med(g, "degree", "seq"), med(g, "id", "seq"),
                   med(g, "degree", "omp", "dynamic,64", "close", pmax),
                   med(g, "id", "omp", "dynamic,64", "close", pmax),
                   "%.1f [%.1f]" % (e["speedup"], e["speedup_p90"]) if "speedup" in e else "-"))
    if speedups:
        out.append("  geometric mean of the speedups with %d threads: %.1f" % (
                   pmax, math.exp(sum(math.log(x) for x in speedups) / len(speedups))))

    out.append("")
    out.append("strong scaling, degree order, dynamic,64, close: speedup (efficiency) by threads")
    for g in graphs:
        x, y, y90 = series(s, g, "degree", "dynamic,64", "close")
        if x:
            out.append("  %-16s %s" % (g, "  ".join("%d:%.1f(%.2f)" % (p, v, v / p) for p, v in zip(x, y))))

    out.append("")
    out.append("the claim: limit = sequential count / heaviest chunk, median [min-max] of the chunks runs, "
               "and the best speedup measured with dynamic,c")
    for (g, order, c), e in sorted(lim.items()):
        best = max([(f["speedup"], k[5]) for k, f in s.items()
                    if k[:5] == (g, order, "omp", "dynamic,%d" % c, "close") and "speedup" in f] or [(0, 0)])
        out.append("  %-16s %-6s chunk %-4d rows %8d-%-8d%s %9.6f s  limit %7.1f [%.1f-%.1f]  %s" % (
                   g, order, c, e["first"], e["last"], " " if e["same"] else "*", e["heaviest"], e["limit"], e["low"],
                   e["high"], "measured %.1f with %d threads" % best if best[1] else "not measured"))
    out.append("  (* the heaviest chunk was not the same in every run: rows of the median run)")

    out.append("")
    out.append("schedules with %d threads, close: median count time (s), p90, imbalance, speedup" % pmax)
    for k in sorted(k for k in s if k[2] == "omp" and k[5] == pmax and k[4] == "close"):
        e = s[k]
        out.append("  %-16s %-6s %-13s %9.5f %9.5f  %5.2f  %s" % (k[0], k[1], k[3], e["median"], e["p90"],
                   e.get("imbalance", 0), "%.1f" % e["speedup"] if "speedup" in e else "-"))

    out.append("")
    out.append("mapping, degree order, dynamic,64: median count time (s) with close and with spread, close / spread")
    for k in sorted(k for k in s if k[2:5] == ("omp", "dynamic,64", "spread") and k[1] == "degree"):
        close = s.get(k[:4] + ("close", k[5]))
        if close:
            out.append("  %-16s %3d threads %9.5f %9.5f  %.3f" % (k[0], k[5], close["median"], s[k]["median"],
                       close["median"] / s[k]["median"]))

    with open(folder + "/tables.txt", "w") as f:
        f.write("\n".join(out) + "\n")
    print("  " + folder + "/tables.txt")


def main():
    folders = sys.argv[1:]
    if not folders and os.path.isdir("results"):
        folders = sorted("results/" + d for d in os.listdir("results") if os.path.exists("results/%s/bench.csv" % d))
    if not folders:
        sys.exit("no results/<host>/bench.csv: run make bench first")
    for folder in folders:
        print("==", folder)
        s, triangles = summarize(folder)
        write_summary(folder, s)
        graphs = [g for g in snap_triangles() if g in triangles]
        lim = chunk_limits(folder, s)
        fig_scaling(folder, s, [g for g in graphs if g not in SMALL])
        fig_claim(folder, s, lim)
        fig_schedules(folder, s, lim)
        fig_mapping(folder, s)
        tables(folder, s, triangles, lim, graphs)


main()
