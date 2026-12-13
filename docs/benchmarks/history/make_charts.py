#!/usr/bin/env python3
"""Draw the four usage-history charts from weekly.csv and daily.csv in this folder.

Needs only `matplotlib` (pip install matplotlib). Reads nothing but the two CSVs next
to this script. Writes <name>_light.{svg,png} and <name>_dark.{svg,png} here.

    python3 make_charts.py
"""
import csv
import datetime as dt
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.patches import Patch
import matplotlib.dates as mdates

HERE = os.path.dirname(os.path.abspath(__file__))
matplotlib.rcParams["svg.fonttype"] = "none"
matplotlib.rcParams["font.size"] = 11

MILESTONES = [
    ("2026-11-07", "session refresh"),
    ("2026-11-13", "context caps + token-diet rules"),
    ("2026-11-18", "role agents / model routing"),
    ("2026-11-25", "token-saving-by-design rule"),
    ("2026-12-13", "cheat cards, watchdog, hard caps"),
]
TIERS = ["opus", "sonnet", "haiku", "fable", "other"]
THEMES = {
    "light": dict(bg="#ffffff", fg="#1f2328", mute="#6b7280", grid="#e5e7eb",
                  tier=dict(opus="#2f5fb3", sonnet="#e08a00", haiku="#14956b", fable="#b8508a", other="#8a8f98"),
                  c1="#2f5fb3", c2="#c2410c", comp=dict(output="#2f5fb3", cache_creation="#e08a00", input="#14956b", cache_read="#8a8f98")),
    "dark": dict(bg="#15181d", fg="#e8eaed", mute="#9aa0a6", grid="#2b3037",
                 tier=dict(opus="#6f9bf0", sonnet="#f2a93b", haiku="#3fc79a", fable="#e283b8", other="#9aa0a6"),
                 c1="#6f9bf0", c2="#f2a93b", comp=dict(output="#6f9bf0", cache_creation="#f2a93b", input="#3fc79a", cache_read="#7b828b")),
}


def read(name):
    with open(os.path.join(HERE, name)) as f:
        return list(csv.DictReader(f))


W = read("weekly.csv")
D = read("daily.csv")
for r in W:
    r["x"] = dt.datetime.fromisoformat(r["week_start"]) + dt.timedelta(days=3.5)  # week midpoint
    r["thin"] = r["thin"] == "1"
    r["partial"] = r["partial"] == "1"
f = lambda r, k: float(r[k]) if r[k] != "" else float("nan")


def style(ax, T):
    ax.set_facecolor(T["bg"])
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(T["grid"])
    ax.tick_params(colors=T["mute"])
    ax.yaxis.label.set_color(T["fg"]); ax.xaxis.label.set_color(T["fg"])
    ax.grid(axis="y", color=T["grid"], lw=0.8)
    ax.set_axisbelow(True)


def milestones(axes, T):
    ax0 = axes[0]
    for i, (d, _) in enumerate(MILESTONES, 1):
        x = dt.datetime.fromisoformat(d)
        for ax in axes:
            ax.axvline(x, color=T["mute"], lw=1, ls=(0, (4, 3)), zorder=1)
        ax0.annotate(str(i), (x, 1.0), xycoords=("data", "axes fraction"), xytext=(0, 9),
                     textcoords="offset points", ha="center", va="center", fontsize=9, color=T["bg"],
                     bbox=dict(boxstyle="circle,pad=0.25", fc=T["fg"], ec="none"), annotation_clip=False)


def key_text():
    parts = ["%d = %s (%s)" % (i, lab, d[5:]) for i, (d, lab) in enumerate(MILESTONES, 1)]
    return "Milestones: " + ";  ".join(parts[:3]) + ";\n" + ";  ".join(parts[3:])


def finish(fig, T, name, title, note):
    fig.suptitle(title, x=0.01, ha="left", fontsize=14, color=T["fg"], fontweight="bold")
    fig.text(0.01, 0.012, note, ha="left", va="bottom", fontsize=8.5, color=T["mute"], linespacing=1.45)
    for ext in ("svg", "png"):
        fig.savefig(os.path.join(HERE, "%s_%s.%s" % (name, T["name"], ext)), dpi=133, facecolor=T["bg"])
    plt.close(fig)


def fmtax(ax):
    ax.xaxis.set_major_locator(mdates.MonthLocator())
    ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    ax.xaxis.set_minor_locator(mdates.WeekdayLocator(byweekday=0))


def draw_line(ax, rows, key, color, label, T, log=False):
    xs = [r["x"] for r in rows]; ys = [f(r, key) for r in rows]
    ax.plot(xs, ys, color=color, lw=1.8, alpha=0.9, zorder=3, label=label)
    for r, y in zip(rows, ys):
        hollow = r["thin"] or r["partial"]
        ax.plot([r["x"]], [y], "o", ms=7, mfc=T["bg"] if hollow else color, mec=color, mew=1.8,
                alpha=0.55 if r["thin"] else 1, zorder=4)
    if rows[-1]["partial"]:
        ax.plot(xs[-2:], ys[-2:], color=T["bg"], lw=1.2, ls=(0, (2, 2)), zorder=3.5)


def set_thin_note(rows):
    thin = [r["iso_week"][-3:] for r in rows if r["thin"]]
    s = ""
    if thin:
        s += "Hollow, faded markers: thin weeks (< 200 human prompts: %s). " % ", ".join(thin)
    s += "Hollow last marker: partial week (data end 2026-12-13)."
    return s


# 1. context per response ---------------------------------------------------
def chart_context(T):
    rows = [r for r in W if int(r["iso_week"][-2:]) >= 40]
    fig, ax = plt.subplots(figsize=(12, 6.6))
    fig.subplots_adjust(left=0.085, right=0.985, top=0.86, bottom=0.2)
    style(ax, T)
    draw_line(ax, rows, "ctx_p90_wmean_of_daily_p90", T["c2"], "p90 (count-weighted mean of daily p90)", T)
    draw_line(ax, rows, "ctx_central_wmean_of_daily_medians", T["c1"], "central (count-weighted mean of daily medians)", T)
    ax.set_ylabel("Context size per response (thousand tokens)")
    ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: "%d" % (v / 1000)))
    ax.set_ylim(0, None)
    fmtax(ax); milestones([ax], T)
    ax.legend(loc="lower left", frameon=False, labelcolor=T["fg"])
    finish(fig, T, "context_per_turn", "Main-session context per response, weekly (thousand tokens; input + cache creation + cache read)",
           key_text() + "\nWeekly values are count-weighted means of per-day, per-model medians (and p90s), not true weekly percentiles. " + set_thin_note(rows))


# 2. model mix --------------------------------------------------------------
def chart_mix(T):
    fig, ax = plt.subplots(figsize=(12, 6.6))
    fig.subplots_adjust(left=0.085, right=0.985, top=0.86, bottom=0.21)
    style(ax, T)
    wd = 6.0
    bottoms = [0.0] * len(W)
    for t in TIERS:
        vals = [100 * (f(r, "out_share_" + t) if r["out_share_" + t] != "" else 0) for r in W]
        for i, r in enumerate(W):
            ax.bar(r["x"], vals[i], bottom=bottoms[i], width=wd, color=T["tier"][t], edgecolor=T["bg"], lw=0.8,
                   alpha=0.35 if r["thin"] else 1, hatch="//" if r["partial"] else None, zorder=2)
            bottoms[i] += vals[i]
    ax.plot([r["x"] for r in W], [100 * f(r, "subagent_share") for r in W], color=T["fg"], lw=2, marker="o", ms=5,
            mfc=T["bg"], mec=T["fg"], zorder=5)
    ax.set_ylabel("Share (%)"); ax.set_ylim(0, 100)
    fmtax(ax); milestones([ax], T)
    h = [Patch(fc=T["tier"][t], label=t) for t in TIERS]
    h.append(Line2D([], [], color=T["fg"], lw=2, marker="o", mfc=T["bg"], label="sub-agent share (line)"))
    leg = ax.legend(handles=h, loc="upper center", bbox_to_anchor=(0.5, -0.09), ncol=6, frameon=False, fontsize=9.5)
    for tx in leg.get_texts():
        tx.set_color(T["fg"])
    finish(fig, T, "model_mix", "Share of output tokens by model tier, weekly (%), with sub-agent share of all tokens (%)",
           key_text() + "\nFaded bars: thin weeks (< 200 prompts). Hatched bar: partial last week. Sub-agent share is of all four token components.")


# 3. tokens per prompt ------------------------------------------------------
def chart_tpp(T):
    fig, axes = plt.subplots(2, 1, figsize=(12, 8.2), sharex=True)
    fig.subplots_adjust(left=0.1, right=0.985, top=0.88, bottom=0.17, hspace=0.18)
    for ax, key, col, lab in ((axes[0], "new_per_prompt", T["c1"], "new tokens per prompt (input + output + cache creation)"),
                              (axes[1], "total_per_prompt", T["c2"], "total tokens per prompt (all four components)")):
        style(ax, T)
        draw_line(ax, W, key, col, lab, T)
        ax.set_yscale("log")
        ax.yaxis.set_major_locator(matplotlib.ticker.LogLocator(base=10, subs=(1, 3)))
        ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(
            lambda v, _: ("%gM" % (v / 1e6)) if v >= 1e6 else ("%gk" % (v / 1e3))))
        ax.yaxis.set_minor_formatter(matplotlib.ticker.NullFormatter()); ax.minorticks_off()
        ax.set_ylabel("Tokens per prompt (log scale)")
        ax.set_title(lab, loc="left", fontsize=10.5, color=T["fg"])
    fmtax(axes[1]); milestones(axes, T)
    finish(fig, T, "tokens_per_prompt", "Tokens per human prompt, weekly (tokens; log scale)",
           key_text() + "\nThe prompt count includes automated prompts, so these are lower bounds per typed prompt.\n" + set_thin_note(W).replace(". Hollow last", ".\nHollow last"))


# 4. tokens per day ---------------------------------------------------------
def chart_day(T):
    d0 = dt.date.fromisoformat(D[0]["date"]); d1 = dt.date.fromisoformat(D[-1]["date"])
    by = {r["date"]: r for r in D}
    days = [d0 + dt.timedelta(days=i) for i in range((d1 - d0).days + 1)]
    g = lambda d, k: float(by[d.isoformat()][k]) if d.isoformat() in by else 0.0
    xs = [dt.datetime.combine(d, dt.time()) + dt.timedelta(hours=12) for d in days]
    def mean7(vals):
        return [sum(vals[max(0, i - 6):i + 1]) / len(vals[max(0, i - 6):i + 1]) for i in range(len(vals))]
    fig, axes = plt.subplots(2, 1, figsize=(12, 8.6), sharex=True)
    fig.subplots_adjust(left=0.1, right=0.985, top=0.88, bottom=0.17, hspace=0.2)
    C = T["comp"]
    panels = ((axes[0], ["cache_read", "cache_creation", "output", "input"], "All four components (cache reads dominate)", 1e9, "billion"),
              (axes[1], ["cache_creation", "output", "input"], "Without cache reads (input is too small to see)", 1e6, "million"))
    for ax, comps, ttl, unit, un in panels:
        style(ax, T)
        series = [[g(d, c) / unit for d in days] for c in comps]
        ax.stackplot(xs, *series, colors=[C[c] for c in comps], labels=[c.replace("_", " ") for c in comps],
                     edgecolor=T["bg"], linewidth=0.4, zorder=2)
        tot = [sum(s[i] for s in series) for i in range(len(xs))]
        ax.plot(xs, mean7(tot), color=T["fg"], lw=2, zorder=5, label="7-day mean of the stack")
        ax.set_ylabel("Tokens per day (%s)" % un); ax.set_ylim(0, None)
        ax.set_title(ttl, loc="left", fontsize=10.5, color=T["fg"])
        leg = ax.legend(loc="upper left", frameon=False, fontsize=9, ncol=3)
        for tx in leg.get_texts():
            tx.set_color(T["fg"])
    fmtax(axes[1]); milestones(axes, T)
    finish(fig, T, "tokens_per_day", "Tokens per day by component (billions in the top panel, millions in the bottom)",
           key_text() + "\nTop: all components, one scale. Bottom: same days without cache reads so the others stay visible. Days with no data count as 0\nin the 7-day mean. The last day (2026-12-13) is partial.")


for name in ("light", "dark"):
    T = dict(THEMES[name]); T["name"] = name
    for fn in (chart_context, chart_mix, chart_tpp, chart_day):
        fn(T)
print("done")
