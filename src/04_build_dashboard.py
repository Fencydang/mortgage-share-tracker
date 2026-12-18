"""
Build the static dashboard docs/index.html from the CSV files in data/output/.

The page has three views (Overview, Bank profile, Rate phases) and ends with
three recommendations for the persona, a strategy analyst at Bendigo and
Adelaide Bank. Every number in the text is computed from the data here, so the
page stays correct when the data is refreshed.

It is one HTML file with Plotly charts, so GitHub Pages can serve it with no server.

Run from the project root, after src/03_run_analysis.py:
    python src/04_build_dashboard.py
"""

import html
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import plotly.offline
from plotly.subplots import make_subplots

PROJECT_DIR = Path(__file__).resolve().parent.parent
OUTPUT_DIR = PROJECT_DIR / "data" / "output"
DASHBOARD_FILE = PROJECT_DIR / "docs" / "index.html"
# The Plotly library is saved next to the page instead of loaded from a CDN,
# so the dashboard also works offline and on networks that block CDNs.
PLOTLY_JS_FILE = PROJECT_DIR / "docs" / "plotly.min.js"
REPO_URL = "https://github.com/Fencydang/mortgage-share-tracker"

PERSONA_ABN = "11068049178"    # Bendigo and Adelaide Bank
MACQUARIE_ABN = "46008583542"
WESTPAC_ABN = "33007457141"

# Short names for chart labels, by ABN. Other banks use their full name.
SHORT_NAMES = {
    "48123123124": "CBA",
    "33007457141": "Westpac",
    "12004044937": "NAB",
    "11005357522": "ANZ",
    "46008583542": "Macquarie",
    "24000893292": "ING",
    "11068049178": "Bendigo",
    "66010831722": "Norfina (ex-Suncorp Bank)",
    "32009656740": "BOQ",
    "48006434162": "HSBC",
    "11087651125": "Heritage and People's Choice",
    "15081596009": "AMP Bank",
}

PRODUCT_LABELS = {
    "owner_occupied": "Owner-occupied housing",
    "investment": "Investment housing",
    "household_deposits": "Household deposits",
    "housing_total": "Total housing",
}

# Colours from a colour-blind-checked reference palette. The first three are
# safe together; orange and aqua are light, so those lines get direct labels.
BLUE, ORANGE, AQUA, RED = "#257de0", "#f47230", "#00b894", "#ec4647"
GREY_LINE = "#bdbdbd"
INK, INK_2 = "#191919", "#666666"        # text colours (never the series colour)
GRID, AXIS = "#e7e7e7", "#c2c2c2"
HIGHLIGHT = {MACQUARIE_ABN: BLUE, WESTPAC_ABN: ORANGE, PERSONA_ABN: AQUA}
# Phases are shaded in grey and named in text, so they never compete with
# the gain/loss colours.
PHASE_SHADE = {"cutting": "rgba(0,0,0,0.05)", "hiking": "rgba(0,0,0,0.11)"}
FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif"


# ---------- Load and small helpers ----------

def load_outputs():
    """Read the four analysis CSVs. Views have no fixed row order, so sort here."""
    ms = pd.read_csv(OUTPUT_DIR / "01_market_share.csv", dtype={"abn": str}, parse_dates=["month_end"])
    months = pd.read_csv(OUTPUT_DIR / "02_rate_phases.csv", parse_dates=["month_end"]).sort_values("month_end")
    change = pd.read_csv(OUTPUT_DIR / "03_share_change_by_phase.csv", dtype={"abn": str})
    ltd = pd.read_csv(OUTPUT_DIR / "04_loan_to_deposit.csv", dtype={"abn": str}, parse_dates=["month_end"])
    return ms.sort_values("month_end"), months, change, ltd.sort_values("month_end")


def short_name(abn, full_name):
    return SHORT_NAMES.get(abn, full_name.replace(" Limited", "").replace(" Ltd", ""))


def share(ms, abn, product, month):
    """Share (%) of one bank, product and month; 0 if the bank did not report."""
    row = ms[(ms["abn"] == abn) & (ms["product"] == product) & (ms["month_end"] == month)]
    return float(row["share_pct"].iloc[0]) if len(row) else 0.0


def phase_table(months):
    """One row per rate phase: type, first and last month, length, cash rate at the end."""
    phases = months.groupby(["phase_id", "phase"]).agg(
        start=("month_end", "min"), end=("month_end", "max"),
        months=("month_end", "size"), rate_end=("cash_rate_target", "last"),
    ).reset_index()
    phases["label"] = [
        f"Phase {p.phase_id}: {p.phase}, {p.start:%b %Y} to {p.end:%b %Y}" for p in phases.itertuples()
    ]
    return phases


def spread(values, min_gap):
    """Move end-of-line label positions apart so they do not overlap (order is kept)."""
    order = sorted(range(len(values)), key=lambda i: values[i])
    out = list(values)
    for prev, cur in zip(order, order[1:]):
        if out[cur] - out[prev] < min_gap:
            out[cur] = out[prev] + min_gap
    return out


def time_range(ms):
    """Same date range on every time chart, so the charts line up vertically."""
    return [ms["month_end"].min() - pd.Timedelta(days=20), ms["month_end"].max() + pd.Timedelta(days=20)]


def padded_range(values, pad=0.35):
    """Bar chart axis range with room on both sides for the value labels."""
    low, high = min(min(values), 0), max(max(values), 0)
    width = (high - low) or 1
    return [low - pad * width, high + pad * width]


def style(fig, title, y_title, height=360):
    """Shared look: thin marks, hairline grid, one unified hover tooltip per month."""
    fig.update_layout(
        template="simple_white", height=height, showlegend=False, hovermode="x unified",
        title=dict(text=title, x=0, xanchor="left", font=dict(size=15, color=INK)),
        font=dict(family=FONT, size=12, color=INK_2),
        margin=dict(l=60, r=210, t=60, b=40), paper_bgcolor="white", plot_bgcolor="white",
    )
    fig.update_xaxes(showgrid=False, linecolor=AXIS, tickcolor=AXIS)
    fig.update_yaxes(title_text=y_title, showgrid=True, gridcolor=GRID, linecolor=AXIS, tickcolor=AXIS, zeroline=False)


def add_phase_shading(fig, phases, label=True):
    """Shade cutting and hiking phases in grey, and name the longer ones."""
    for p in phases.itertuples():
        if p.phase not in PHASE_SHADE:
            continue  # holding phases are left white
        fig.add_vrect(
            x0=p.start - pd.offsets.MonthBegin(1), x1=p.end, fillcolor=PHASE_SHADE[p.phase],
            line_width=0, layer="below",
            annotation_text=p.phase.capitalize() if label and p.months >= 6 else "",
            annotation_position="top left", annotation_font=dict(size=11, color=INK_2),
        )


def end_label(fig, x, y, text, bold=False, yref="y"):
    fig.add_annotation(
        x=x, y=y, xref="x", yref=yref, text=f"<b>{text}</b>" if bold else text, showarrow=False,
        xanchor="left", xshift=6, font=dict(size=11, color=INK if bold else INK_2),
    )


# ---------- View 1: Overview ----------

def fig_system_housing(ms, phases):
    total = ms[ms["product"] == "housing_total"].groupby("month_end")["amount_m"].sum() / 1000
    fig = go.Figure(go.Scatter(
        x=total.index, y=total.values, mode="lines", line=dict(color=BLUE, width=2),
        name="ADI housing loans", hovertemplate="AUD %{y:,.0f} bn<extra></extra>",
    ))
    add_phase_shading(fig, phases)
    style(fig, "ADI housing loans (owner-occupied + investment), AUD billion", "AUD billion", height=320)
    fig.update_yaxes(range=[0, total.max() * 1.15])  # headroom so phase names do not touch the line
    fig.update_xaxes(range=time_range(ms))
    end_label(fig, total.index[-1], total.iloc[-1], f"AUD {total.iloc[-1]:,.0f} bn")
    return fig


def fig_top8_share(ms, phases):
    last = ms["month_end"].max()
    housing = ms[ms["product"] == "housing_total"]
    top8 = housing[housing["month_end"] == last].nlargest(8, "amount_m")
    fig = go.Figure()
    # Grey lines first, so the three highlighted banks are drawn on top.
    ordered = sorted(top8.itertuples(), key=lambda r: r.abn in HIGHLIGHT)
    for r in ordered:
        series = housing[housing["abn"] == r.abn]
        fig.add_trace(go.Scatter(
            x=series["month_end"], y=series["share_pct"], mode="lines",
            name=short_name(r.abn, r.bank_name),
            line=dict(color=HIGHLIGHT.get(r.abn, GREY_LINE), width=2.5 if r.abn in HIGHLIGHT else 1.5),
            hovertemplate="%{y:.2f}%",
        ))
    label_y = spread([r.share_pct for r in ordered], min_gap=1.1)
    for r, y in zip(ordered, label_y):
        end_label(fig, last, y, f"{short_name(r.abn, r.bank_name)} {r.share_pct:.1f}%", bold=r.abn in HIGHLIGHT)
    add_phase_shading(fig, phases, label=False)
    style(fig, f"Share of ADI housing loans, eight largest lenders in {last:%b %Y} (%)", "Share, %", height=420)
    fig.update_yaxes(rangemode="tozero")
    fig.update_xaxes(range=time_range(ms))
    return fig


def fig_cash_rate(months, phases):
    fig = go.Figure(go.Scatter(
        x=months["month_end"], y=months["cash_rate_target"], mode="lines", line_shape="hv",
        line=dict(color=INK, width=2), name="Cash rate target", hovertemplate="%{y:.2f}%<extra></extra>",
    ))
    add_phase_shading(fig, phases)
    style(fig, "RBA cash rate target at month end (%), with rate phases", "Cash rate, %", height=300)
    fig.update_yaxes(rangemode="tozero")
    fig.update_xaxes(range=time_range(months))
    return fig


# ---------- View 2: Bank profile ----------

def fig_bank_profile(ms, ltd):
    """Share in three segments and loan-to-deposit ratio, with a menu to pick a bank."""
    last = ms["month_end"].max()
    housing_last = ms[(ms["product"] == "housing_total") & (ms["month_end"] == last)]
    banks = housing_last.nlargest(12, "amount_m")[["abn", "bank_name"]].values.tolist()

    fig = make_subplots(
        rows=2, cols=1, shared_xaxes=True, row_heights=[0.62, 0.38], vertical_spacing=0.12,
        subplot_titles=("Share of ADI total, %", "Loan-to-deposit ratio (resident loans / resident deposits)"),
    )
    base_annotations = list(fig.layout.annotations)  # the two subplot titles
    colours = {"owner_occupied": BLUE, "investment": ORANGE, "household_deposits": AQUA}
    buttons, per_bank_labels = [], []
    traces_per_bank = len(colours) + 1

    for i, (abn, name) in enumerate(banks):
        visible = abn == PERSONA_ABN
        labels, label_values = [], []
        for product, colour in colours.items():
            s = ms[(ms["abn"] == abn) & (ms["product"] == product)]
            fig.add_trace(go.Scatter(
                x=s["month_end"], y=s["share_pct"], mode="lines", name=PRODUCT_LABELS[product],
                line=dict(color=colour, width=2), visible=visible, hovertemplate="%{y:.2f}%",
            ), row=1, col=1)
            labels.append(PRODUCT_LABELS[product])
            label_values.append(float(s["share_pct"].iloc[-1]))
        r = ltd[ltd["abn"] == abn]
        fig.add_trace(go.Scatter(
            x=r["month_end"], y=r["loan_to_deposit"], mode="lines", name="Loan-to-deposit",
            line=dict(color=INK_2, width=2), visible=visible, hovertemplate="%{y:.2f}",
        ), row=2, col=1)

        # Direct labels at the end of each line (text in ink, not in the line colour).
        gap = max(label_values) * 0.08
        annotations = [
            dict(x=last, y=y, xref="x", yref="y", text=f"{lab} {v:.2f}%", showarrow=False,
                 xanchor="left", xshift=6, font=dict(size=11, color=INK))
            for lab, v, y in zip(labels, label_values, spread(label_values, gap))
        ]
        annotations.append(dict(
            x=last, y=float(r["loan_to_deposit"].iloc[-1]), xref="x2", yref="y2",
            text=f"{r['loan_to_deposit'].iloc[-1]:.2f}", showarrow=False, xanchor="left", xshift=6,
            font=dict(size=11, color=INK),
        ))
        per_bank_labels.append(annotations)

        visibility = [False] * (len(banks) * traces_per_bank)
        visibility[i * traces_per_bank:(i + 1) * traces_per_bank] = [True] * traces_per_bank
        buttons.append(dict(
            label=short_name(abn, name), method="update",
            args=[{"visible": visibility}, {"annotations": base_annotations + annotations}],
        ))

    persona_index = [abn for abn, _ in banks].index(PERSONA_ABN)
    fig.update_layout(annotations=base_annotations + per_bank_labels[persona_index])
    fig.add_hline(y=1, line=dict(color=AXIS, width=1), row=2, col=1)  # 1 = loans equal deposits
    style(fig, "", "", height=560)
    fig.update_layout(
        margin=dict(l=60, r=190, t=90, b=40),
        updatemenus=[dict(
            buttons=buttons, active=persona_index, x=0, y=1.16, xanchor="left", yanchor="top",
            bgcolor="white", bordercolor=AXIS, font=dict(size=12, color=INK),
        )],
    )
    fig.update_yaxes(rangemode="tozero", row=1, col=1)
    fig.update_xaxes(range=time_range(ms))
    return fig


# ---------- View 3: Rate phases ----------

def fig_phase_movers(change, phases, top_n=5):
    """Top gainers and losers (percentage points) in each phase, with a menu to pick the phase."""
    products = ["housing_total", "household_deposits"]
    fig = make_subplots(rows=1, cols=2, horizontal_spacing=0.28,
                        subplot_titles=("Housing loans, change in share (pp)", "Household deposits, change in share (pp)"))
    buttons, ranges = [], {}
    default_phase = int(phases["phase_id"].max())
    for i, p in enumerate(phases.itertuples()):
        axis_ranges = {}
        for col, product in enumerate(products, start=1):
            c = change[(change["phase_id"] == p.phase_id) & (change["product"] == product)]
            movers = pd.concat([c.nlargest(top_n, "change_pp"), c.nsmallest(top_n, "change_pp")])
            movers = movers.drop_duplicates("abn").sort_values("change_pp")
            names = [short_name(a, n) for a, n in zip(movers["abn"], movers["bank_name"])]
            fig.add_trace(go.Bar(
                x=movers["change_pp"], y=names, orientation="h", visible=p.phase_id == default_phase,
                marker=dict(color=[BLUE if v >= 0 else RED for v in movers["change_pp"]], line_width=0),
                text=[f"{v:+.2f}" for v in movers["change_pp"]], textposition="outside",
                textfont=dict(color=INK, size=11), cliponaxis=False,
                hovertemplate="%{y}: %{x:+.2f} pp<extra></extra>", name=PRODUCT_LABELS[product],
            ), row=1, col=col)
            axis_ranges["xaxis.range" if col == 1 else "xaxis2.range"] = padded_range(list(movers["change_pp"]))
        ranges[p.phase_id] = axis_ranges
        visibility = [False] * (len(phases) * len(products))
        visibility[i * len(products):(i + 1) * len(products)] = [True] * len(products)
        # Each phase gets its own axis range, so the value labels always fit.
        buttons.append(dict(label=p.label, method="update", args=[{"visible": visibility}, axis_ranges]))

    style(fig, "", "", height=460)
    fig.update_layout(
        hovermode="closest", bargap=0.35, margin=dict(l=180, r=60, t=90, b=40),
        updatemenus=[dict(
            buttons=buttons, active=default_phase - 1, x=0, y=1.2, xanchor="left", yanchor="top",
            bgcolor="white", bordercolor=AXIS, font=dict(size=12, color=INK),
        )],
    )
    fig.update_xaxes(showgrid=True, gridcolor=GRID, zeroline=True, zerolinecolor=AXIS)
    fig.update_xaxes(range=ranges[default_phase]["xaxis.range"], row=1, col=1)
    fig.update_xaxes(range=ranges[default_phase]["xaxis2.range"], row=1, col=2)
    fig.update_yaxes(showgrid=False, title_text="")
    return fig


# ---------- Numbers for the text ----------

def facts(ms, change, phases):
    """Compute every number quoted in the page text."""
    first, last = ms["month_end"].min(), ms["month_end"].max()
    housing = ms[ms["product"] == "housing_total"]
    total = housing.groupby("month_end")["amount_m"].sum() / 1000
    major = housing[housing["bank_group"] == "Major"].groupby("month_end")["share_pct"].sum()

    persona = housing[housing["abn"] == PERSONA_ABN].set_index("month_end")["share_pct"]
    peak = persona.idxmax()

    last_rows = ms[ms["month_end"] == last].pivot_table(index="abn", columns="product", values="amount_m")
    top8 = last_rows.nlargest(8, "housing_total")
    deposit_cover = (top8["household_deposits"] / top8["housing_total"]).sort_values(ascending=False)

    def rank(product):
        r = ms[(ms["month_end"] == last) & (ms["product"] == product)].sort_values("share_pct", ascending=False)
        return list(r["abn"]).index(PERSONA_ABN) + 1

    housing_change = change[change["product"] == "housing_total"]
    persona_inv = change[(change["abn"] == PERSONA_ABN) & (change["product"] == "investment")].set_index("phase_id")["change_pp"]
    persona_inv_lost = [phases.set_index("phase_id").loc[i] for i in persona_inv[persona_inv < 0].index]

    # Institutions that stopped reporting with a notable share: usually mergers.
    last_month_by_abn = housing.groupby("abn")["month_end"].max()
    exits = []
    for abn, m in last_month_by_abn[last_month_by_abn < last].items():
        row = housing[(housing["abn"] == abn) & (housing["month_end"] == m)].iloc[0]
        if row["share_pct"] > 0.2:
            exits.append((row["bank_name"], m, row["share_pct"]))
    exits.sort(key=lambda e: e[1])  # in date order

    return {
        "first": first, "last": last, "peak": peak, "n_phases": len(phases),
        "total_first": total.iloc[0], "total_last": total.iloc[-1],
        "major_first": major.iloc[0], "major_last": major.iloc[-1],
        "mq_first": share(ms, MACQUARIE_ABN, "housing_total", first),
        "mq_last": share(ms, MACQUARIE_ABN, "housing_total", last),
        "mq_dep_peak": share(ms, MACQUARIE_ABN, "household_deposits", peak),
        "mq_dep_last": share(ms, MACQUARIE_ABN, "household_deposits", last),
        "mq_gain_phases": int((housing_change[housing_change["abn"] == MACQUARIE_ABN]["change_pp"] > 0).sum()),
        "wbc_loss_phases": int((housing_change[housing_change["abn"] == WESTPAC_ABN]["change_pp"] < 0).sum()),
        "p": {prod: (share(ms, PERSONA_ABN, prod, peak), share(ms, PERSONA_ABN, prod, last)) for prod in PRODUCT_LABELS},
        "p_oo_mix": 100 * last_rows.loc[PERSONA_ABN, "owner_occupied"] / last_rows.loc[PERSONA_ABN, "housing_total"],
        "p_inv_mix": 100 * last_rows.loc[PERSONA_ABN, "investment"] / last_rows.loc[PERSONA_ABN, "housing_total"],
        "sys_inv_mix": 100 * last_rows["investment"].sum() / last_rows["housing_total"].sum(),
        "p_cover": deposit_cover[PERSONA_ABN],
        "p_cover_rank": list(deposit_cover.index).index(PERSONA_ABN) + 1,
        "p_rank_oo": rank("owner_occupied"), "p_rank_dep": rank("household_deposits"),
        "p_inv_lost": persona_inv_lost, "exits": exits,
    }


# ---------- Page ----------

def ordinal_rank(n):
    return "the highest" if n == 1 else f"number {n}"


def build_page(figs, f, phases):
    pct = lambda prod, i: f["p"][prod][i]  # noqa: E731  (persona share at peak (0) or last month (1))
    growth = 100 * (f["total_last"] / f["total_first"] - 1)
    lost_types = sorted({p.phase for p in f["p_inv_lost"]})
    lost_types_text = ", ".join(lost_types[:-1]) + " and " + lost_types[-1] if len(lost_types) > 1 else lost_types[0]

    # The first chart loads docs/plotly.min.js (saved next to the page); the others reuse it.
    chart = {}
    for i, (key, fig) in enumerate(figs.items()):
        chart[key] = fig.to_html(full_html=False, include_plotlyjs="directory" if i == 0 else False,
                                 config={"displaylogo": False, "responsive": True})

    exits_html = "".join(
        f"<li>{html.escape(name)} stopped reporting after {m:%b %Y} with {s:.2f}% of ADI housing loans.</li>"
        for name, m, s in f["exits"]
    )
    phase_rows = "".join(
        f"<tr><td>{p.phase_id}</td><td>{p.phase}</td><td>{p.start:%b %Y} to {p.end:%b %Y}</td>"
        f"<td>{p.months}</td><td>{p.rate_end:.2f}%</td></tr>" for p in phases.itertuples()
    )

    return f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Mortgage Share Tracker: who gains ADI housing loan share when the RBA moves?</title>
<style>
  :root {{ color-scheme: light; --ink: {INK}; --ink-2: {INK_2}; --rule: {GRID}; --page: #f9f9f9; }}
  body {{ margin: 0; background: var(--page); color: var(--ink); font-family: {FONT}; line-height: 1.5; }}
  main {{ max-width: 1080px; margin: 0 auto; padding: 32px 20px 48px; }}
  h1 {{ font-size: 28px; line-height: 1.25; margin: 0 0 8px; }}
  h2 {{ font-size: 21px; margin: 40px 0 6px; }}
  .lead {{ color: var(--ink-2); margin: 0 0 8px; max-width: 820px; }}
  .insight {{ font-size: 17px; margin: 4px 0 16px; max-width: 860px; }}
  .card {{ background: #fff; border: 1px solid rgba(11,11,11,0.10); border-radius: 8px; padding: 12px 12px 4px; margin: 12px 0; }}
  .note {{ color: var(--ink-2); font-size: 14px; }}
  nav a {{ margin-right: 16px; color: var(--ink); }}
  table {{ border-collapse: collapse; font-size: 14px; font-variant-numeric: tabular-nums; }}
  th, td {{ text-align: left; padding: 4px 14px 4px 0; border-bottom: 1px solid var(--rule); }}
  ol.recs li {{ margin-bottom: 14px; }}
  ol.recs .evidence {{ color: var(--ink-2); display: block; }}
  footer {{ margin-top: 48px; padding-top: 16px; border-top: 1px solid var(--rule); color: var(--ink-2); font-size: 13px; }}
  a {{ color: #1b64be; }}
</style>
</head>
<body>
<main>
<h1>Who gains ADI housing loan share when the RBA moves?</h1>
<p class="lead">Monthly shares of ADI housing loans and household deposits for Australian authorised
deposit-taking institutions (ADIs), {f["first"]:%B %Y} to {f["last"]:%B %Y}, compared with RBA cash rate phases.
Written for a strategy analyst at Bendigo and Adelaide Bank deciding which segment to defend or target next.</p>
<nav class="note"><a href="#overview">Overview</a><a href="#profile">Bank profile</a><a href="#phases">Rate phases</a><a href="#recommendations">Recommendations</a></nav>

<h2 id="overview">1. Overview</h2>
<p class="insight">ADI housing loans grew {growth:.0f}% to AUD {f["total_last"]:,.0f} billion, while the four major banks'
share fell from {f["major_first"]:.1f}% to {f["major_last"]:.1f}% and Macquarie's rose from {f["mq_first"]:.1f}% to {f["mq_last"]:.1f}%.</p>
<div class="card">{chart["system"]}</div>
<div class="card">{chart["top8"]}</div>
<div class="card">{chart["rate"]}</div>
<p class="note">Grey bands: darker = hiking, lighter = cutting, white = holding (6 months or more with no change).
Phases are derived from the RBA decisions, not set by hand.</p>

<h2 id="profile">2. Bank profile</h2>
<p class="insight">Bendigo's share of ADI housing loans peaked at {pct("housing_total", 0):.2f}% in {f["peak"]:%B %Y};
since then its investment share fell fastest, from {pct("investment", 0):.2f}% to {pct("investment", 1):.2f}%.</p>
<p class="note">Use the menu to pick one of the twelve largest housing lenders. A loan-to-deposit ratio above 1 means
the bank lends more than its resident deposits and uses other funding.</p>
<div class="card">{chart["profile"]}</div>

<h2 id="phases">3. Rate phases</h2>
<p class="insight">Macquarie gained housing loan share in {f["mq_gain_phases"]} of {f["n_phases"]} rate phases and
Westpac lost share in {f["wbc_loss_phases"]}: who gained and who lost did not follow the direction of the cash rate.</p>
<p class="note">Use the menu to pick a phase. Each phase is measured from the end of the previous phase, so the
phases add up to the change over the whole period. Very short phases (2 to 3 months) show small moves only.</p>
<div class="card">{chart["phases"]}</div>
<p class="note">Some large moves are mergers rather than customers switching banks:</p>
<ul class="note">{exits_html}</ul>
<details class="note"><summary>Rate phase table</summary>
<table><tr><th>Phase</th><th>Type</th><th>Months</th><th>Length</th><th>Cash rate at end</th></tr>{phase_rows}</table>
</details>

<h2 id="recommendations">Recommendations for Bendigo and Adelaide Bank</h2>
<p class="note">Based on shares of ADI balances only. They describe where the data points, not what caused the moves.</p>
<ol class="recs">
  <li><b>Defend owner-occupied housing first.</b>
    <span class="evidence">Owner-occupied loans are {f["p_oo_mix"]:.0f}% of Bendigo's housing book. Its share is
    {pct("owner_occupied", 1):.2f}% (rank {f["p_rank_oo"]} among ADIs), down {pct("owner_occupied", 0) - pct("owner_occupied", 1):.2f} pp
    since {f["peak"]:%b %Y}, a smaller fall than in investment lending ({pct("investment", 0) - pct("investment", 1):.2f} pp).</span></li>
  <li><b>Protect the household deposit base that funds it.</b>
    <span class="evidence">Bendigo's household deposits equal {f["p_cover"]:.2f} times its housing loans,
    {ordinal_rank(f["p_cover_rank"])} among the eight largest housing lenders. Its deposit share still fell from
    {pct("household_deposits", 0):.2f}% to {pct("household_deposits", 1):.2f}% since {f["peak"]:%b %Y}, while Macquarie's rose
    from {f["mq_dep_peak"]:.2f}% to {f["mq_dep_last"]:.2f}%.</span></li>
  <li><b>Treat investment lending as a selective target, not a bet on the rate cycle.</b>
    <span class="evidence">Investment loans are {f["p_inv_mix"]:.0f}% of Bendigo's housing book against {f["sys_inv_mix"]:.0f}%
    for all ADIs. Its investment share fell in {len(f["p_inv_lost"])} of {f["n_phases"]} phases, in {lost_types_text} phases
    alike. Across banks, share gains did not follow the rate direction, so a move into investment lending needs evidence
    this data does not cover, such as pricing, credit risk and distribution.</span></li>
</ol>

<footer>
<p><b>Data.</b> Australian Prudential Regulation Authority (APRA), Monthly Authorised Deposit-taking Institution
Statistics, back-series {f["first"]:%B %Y} to {f["last"]:%B %Y}, licensed under
<a href="https://creativecommons.org/licenses/by/3.0/au/">Creative Commons Attribution 3.0 Australia</a>.
APRA does not endorse this project. Reserve Bank of Australia, cash rate target.</p>
<p><b>Latest data month:</b> {f["last"]:%B %Y}. Shares are of ADI domestic books only and exclude non-bank lenders,
so they are not shares of the whole mortgage market. Norfina (former Suncorp Bank) is shown separately from ANZ.
APRA revises past figures, so later editions can differ slightly.</p>
<p><b>Code and data tables:</b> <a href="{REPO_URL}">{REPO_URL.replace("https://", "")}</a>
(<a href="{REPO_URL}/tree/main/data/output">result tables</a>,
<a href="{REPO_URL}/blob/main/docs/methodology.md">methodology</a>).</p>
</footer>
</main>
</body>
</html>
"""


def main():
    ms, months, change, ltd = load_outputs()
    phases = phase_table(months)
    figs = {
        "system": fig_system_housing(ms, phases),
        "top8": fig_top8_share(ms, phases),
        "rate": fig_cash_rate(months, phases),
        "profile": fig_bank_profile(ms, ltd),
        "phases": fig_phase_movers(change, phases),
    }
    DASHBOARD_FILE.parent.mkdir(parents=True, exist_ok=True)
    PLOTLY_JS_FILE.write_text(plotly.offline.get_plotlyjs(), encoding="utf-8")
    DASHBOARD_FILE.write_text(build_page(figs, facts(ms, change, phases), phases), encoding="utf-8")
    print(f"Saved {DASHBOARD_FILE.relative_to(PROJECT_DIR)} ({DASHBOARD_FILE.stat().st_size / 1e6:.1f} MB)")


if __name__ == "__main__":
    main()
