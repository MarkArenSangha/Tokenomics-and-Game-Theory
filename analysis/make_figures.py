"""Draw the figures for every simulation and data result in results/ and data/.

Run from the repo root after the other scripts (or straight away: it only reads
the files already committed in results/ and data/):

    python3 analysis/make_figures.py

Writes PNGs to figures/. Style matches the paper's figures: Old Standard TT
(falls back to a serif font if it is not installed), boxed axes, inward ticks,
and the colours #0072BD / #D95319 / #7E2F8E with markers o / s / ^.
"""
import csv
import json
import os

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
RES = os.path.join(ROOT, "results")
DATA = os.path.join(ROOT, "data")
OUT = os.path.join(ROOT, "figures")
os.makedirs(OUT, exist_ok=True)

BLUE, ORANGE, PURPLE, GREY = "#0072BD", "#D95319", "#7E2F8E", "#7F7F7F"
# Regime colours used in every figure: A blue, B orange, C purple
REG = {
    "A": dict(c=BLUE, m="o", ls="-", label="A: fixed cap + halvings"),
    "B": dict(c=ORANGE, m="s", ls="--", label="B: cap + 1% burn + 10% rewards"),
    "C": dict(c=PURPLE, m="^", ls="-.", label="C: square-root issuance + fee burn"),
}

families = {f.name for f in font_manager.fontManager.ttflist}
plt.rcParams.update({
    "font.family": "serif",
    "font.serif": (["Old Standard TT"] if "Old Standard TT" in families else []) + ["DejaVu Serif"],
    "font.size": 11,
    "axes.linewidth": 0.9,
    "axes.edgecolor": "black",
    "axes.spines.top": True,
    "axes.spines.right": True,
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.top": True,
    "ytick.right": True,
    "legend.frameon": True,
    "legend.edgecolor": "black",
    "legend.fancybox": False,
    "legend.framealpha": 1.0,
    "savefig.dpi": 200,
    "savefig.bbox": "tight",
})


def load_json(path):
    with open(path) as f:
        return json.load(f)


def load_csv(path):
    with open(path) as f:
        return list(csv.DictReader(f))


def pct(ax, axis="y"):
    fmt = matplotlib.ticker.PercentFormatter(xmax=100, decimals=0)
    (ax.yaxis if axis == "y" else ax.xaxis).set_major_formatter(fmt)


def save(fig, name):
    fig.savefig(os.path.join(OUT, name))
    plt.close(fig)
    print("wrote figures/" + name)


results = load_json(os.path.join(RES, "results.json"))
abm = load_json(os.path.join(RES, "abm_results.json"))

# 1. Cap cliff: staking yield by month in the contract simulation (scripts/simulate.js)
fig, ax = plt.subplots(figsize=(6.4, 3.8))
style = {"capped": ("A: fixed cap, no burn", BLUE, "o", "-"),
         "capped_burn": ("B: fixed cap + 1% transfer burn", ORANGE, "s", "--"),
         "uncapped": ("Uncapped emissions", PURPLE, "^", "-.")}
for reg in results["regimes"]:
    lab, c, m, ls = style[reg["key"]]
    months = [r["month"] for r in reg["monthly"]]
    yld = [100 * (r["aprEmission"] + r["aprFees"]) for r in reg["monthly"]]
    ax.plot(months, yld, color=c, marker=m, ls=ls, ms=5, lw=1.6, label=lab)
ax.set_xlabel("Month")
ax.set_ylabel("Staking yield, % a year")
ax.set_xticks(range(1, 13))
ax.set_ylim(0, 15)
pct(ax)
ax.legend(loc="lower left")
ax.set_title("Cap cliff: yield collapses once emissions hit the cap", fontsize=11)
save(fig, "fig_cap_cliff.png")

# 2. Gas under Glamsterdam: Sepolia vs mainnet (scripts/live_probe.js)
live = load_json(os.path.join(RES, "live_results.json"))
dep = live["estimateGas_deploy"]
ops = live["inCallGas_ops"]
labels = live["inCallGas_ops_labels"]
idx = {k: i for i, k in enumerate(labels)}
rows = [
    ("Set up the token", dep["mainnet"]["deployToken"], dep["sepolia"]["deployToken"]),
    ("Set up the staking pool", dep["mainnet"]["deployStakingPool"], dep["sepolia"]["deployStakingPool"]),
    ("Set up the voting system", dep["mainnet"]["deployGovernor"], dep["sepolia"]["deployGovernor"]),
    ("First delegation", ops["mainnet"]["noBurn"][idx["delegateFirst"]], ops["sepolia"]["noBurn"][idx["delegateFirst"]]),
    ("First stake", ops["mainnet"]["noBurn"][idx["stakeFirst"]], ops["sepolia"]["noBurn"][idx["stakeFirst"]]),
    ("Create a proposal", ops["mainnet"]["noBurn"][idx["propose"]], ops["sepolia"]["noBurn"][idx["propose"]]),
    ("Transfer with 1% burn", ops["mainnet"]["burn1pct"][idx["transferDelegated"]], ops["sepolia"]["burn1pct"][idx["transferDelegated"]]),
    ("Transfer between holders", ops["mainnet"]["noBurn"][idx["transferDelegated"]], ops["sepolia"]["noBurn"][idx["transferDelegated"]]),
]
fig, ax = plt.subplots(figsize=(6.4, 4.0))
ratios = [s / m for _, m, s in rows]
y = list(range(len(rows)))[::-1]
ax.barh(y, ratios, color=ORANGE, edgecolor="black", linewidth=0.6, height=0.6)
for yi, r in zip(y, ratios):
    ax.text(r + 0.1, yi, f"{r:.1f}×", va="center", fontsize=10)
ax.axvline(1, color="black", lw=0.8, ls=":")
ax.set_yticks(y)
ax.set_yticklabels([r[0] for r in rows])
ax.set_xlim(0, 8.2)
ax.set_xlabel("Gas on Sepolia (Glamsterdam) ÷ gas on mainnet today")
ax.set_title("Glamsterdam makes creating state 3–7× dearer", fontsize=11)
save(fig, "fig_gas_glamsterdam.png")

# 3. Staking equilibrium: closed form D* = (k/r)^2 and the agent model's outside-yield runs
k, supply = 166.3, 122.15e6
rs = [1.5 + 0.05 * i for i in range(151)]
share = [min(100, (k / (r / 100)) ** 2 / supply * 100) for r in rs]
oy = abm["outside_yield"]
fig, ax = plt.subplots(figsize=(6.4, 3.8))
ax.plot(rs, share, color=BLUE, lw=1.6, label="Closed form: D* = (k / r)², k = 166.3")
ax.plot([100 * r["outside_yield"] for r in oy], [100 * r["median_staking_ratio_y15"] for r in oy],
        color=ORANGE, marker="s", ls="--", ms=6, lw=1.4, label="Agent model, regime C, median at year 15")
ax.plot([2.5], [36.1], marker="*", color=PURPLE, ms=13, ls="none", label="Observed for ether: 36.1% (Oct 2026)")
ax.set_xlabel("Return on other investments, % a year")
ax.set_ylabel("Share of supply staked")
ax.set_xlim(1.5, 9)
ax.set_ylim(0, 100)
pct(ax)
ax.xaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%g%%"))
ax.legend(loc="upper right", fontsize=9.5)
ax.set_title("Staking equilibrium: higher outside yields drain stake", fontsize=11)
save(fig, "fig_staking_equilibrium.png")

# 4. Critical mass by dilution illusion (paper Fig. 1) and by regime
ill = abm["illusion"]
xs = [100 * r["illusion"] for r in ill]
fig, ax = plt.subplots(figsize=(6.4, 3.8))
for key, col in (("B", "B_reference_cap_burn_APR10"), ("A", "A_fixed_cap_halving"), ("C", "C_sqrt_issuance_feeburn")):
    s = REG[key]
    ax.plot(xs, [100 * r[col] for r in ill], color=s["c"], marker=s["m"], ls=s["ls"], ms=6, lw=1.6, label=s["label"])
ax.axvline(50, color="black", lw=0.8, ls=":")
ax.set_xticks(xs)
ax.set_xlabel("Share of users who ignore dilution")
ax.set_ylabel("Runs reaching critical mass")
ax.set_ylim(0, 105)
pct(ax)
pct(ax, "x")
ax.legend(loc="upper left", fontsize=9.5)
ax.set_title("Subsidies work through illusion (paper Fig. 1; dotted: base case)", fontsize=11)
save(fig, "fig_critical_mass_illusion.png")

# 5. Subsidy runway: regime B's staking ratio and supply growth (median path)
mp = abm["medpaths"]["B_reference_cap_burn_APR10"]
years = [i / 4 for i in range(len(mp["stake"]))]
fig, ax = plt.subplots(figsize=(6.4, 3.8))
ax.plot(years, [100 * v for v in mp["stake"]], color=BLUE, lw=1.8, label="Staking ratio (left)")
ax.set_ylabel("Share of supply staked")
ax.set_ylim(0, 100)
pct(ax)
ax2 = ax.twinx()
ax2.plot(years, [100 * v for v in mp["inflation"]], color=ORANGE, lw=1.8, ls="--", label="Net supply growth, % a year (right)")
ax2.set_ylim(0, 20)
ax2.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%g%%"))
ax2.tick_params(direction="in")
ax.set_xlabel("Years")
h1, l1 = ax.get_legend_handles_labels()
h2, l2 = ax2.get_legend_handles_labels()
ax.legend(h1 + h2, l1 + l2, loc="upper right", fontsize=9.5)
ax.set_title("Regime B: the 10% reward reserve runs dry after about three years", fontsize=11)
save(fig, "fig_subsidy_runway.png")

# 6. Reward-rate sensitivity for regime B
sens = abm["sensitivity"]
fig, ax = plt.subplots(figsize=(6.4, 3.8))
apr = [100 * r["apr_target"] for r in sens]
ax.plot(apr, [100 * r["p_reached_critical_mass"] for r in sens], color=ORANGE, marker="s", ls="--", ms=6, lw=1.6, label="Runs reaching critical mass")
ax.plot(apr, [100 * r["median_staking_ratio_y15"] for r in sens], color=BLUE, marker="o", ms=6, lw=1.6, label="Median staking ratio, year 15")
ax.set_xlabel("Staking reward promised by regime B, % a year")
ax.set_ylabel("Share")
ax.set_ylim(0, 105)
pct(ax)
ax.xaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%g%%"))
ax.legend(loc="upper left", fontsize=9.5)
ax.set_title("Higher promised rewards buy faster adoption", fontsize=11)
save(fig, "fig_reward_sensitivity.png")

# 7. Governance concentration in Uniswap (paper Fig. 2)
gov = [r for r in load_csv(os.path.join(DATA, "uniswap_per_proposal.csv")) if int(r["proposal"]) >= 65]
import datetime as dt
dates = [dt.date.fromisoformat(r["date"]) for r in gov]
fig, (a1, a2) = plt.subplots(1, 2, figsize=(8.4, 3.6))
a1.plot(dates, [int(r["nakamoto"]) for r in gov], color=BLUE, marker="o", ms=4, lw=1.3)
a1.set_ylabel("Voters needed for a majority")
a1.set_ylim(0, 9)
a2.plot(dates, [100 * float(r["top1"]) for r in gov], color=ORANGE, marker="s", ms=4, lw=1.3, ls="--")
a2.set_ylabel("Largest voter’s share of votes")
a2.set_ylim(0, 35)
pct(a2)
for a in (a1, a2):
    a.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b\n%Y"))
    a.xaxis.set_major_locator(matplotlib.dates.MonthLocator(bymonth=(1, 7)))
fig.suptitle("Uniswap governance, proposals 65–102 (paper Fig. 2)", fontsize=11)
fig.tight_layout()
save(fig, "fig_governance_concentration.png")

# 8. Rational voting: share of votes below the stake at which voting pays (analysis/governance_game.py)
gg = load_json(os.path.join(RES, "governance_game.json"))
share_lt1 = [100 * float(r["share_lt1"]) for r in gov]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
ax.plot(dates, share_lt1, color=PURPLE, marker="^", ms=5, lw=1.3, ls="-.", label="Votes carrying less than 1 UNI")
ax.axhline(100 * gg["share_voters_below_wstar_B0.01_p0.01"], color=ORANGE, ls="--", lw=1.4,
           label=f"Below the rational threshold ({gg['wstar_UNI_B0.01_p0.01']:.0f} UNI), proposal {gg['proposal']}")
ax.set_ylabel("Share of votes cast")
ax.set_ylim(0, 100)
pct(ax)
ax.xaxis.set_major_formatter(matplotlib.dates.DateFormatter("%b\n%Y"))
ax.xaxis.set_major_locator(matplotlib.dates.MonthLocator(bymonth=(1, 7)))
ax.legend(loc="lower right", fontsize=9.5)
ax.set_title("Small holders vote although gas outweighs their influence", fontsize=11)
save(fig, "fig_rational_voting.png")

# 9. Flash-loan attack: naive vs snapshot governor (contracts/VoteAttacker.sol)
att = results["attack"]
fig, ax = plt.subplots(figsize=(6.4, 3.4))
honest = att["naive"]["honestAgainst"] / 1e6
cats = ["Naive governor\n(current balances)", "Snapshot governor\n(balances before the vote)"]
ax.bar([0 - 0.18, 1 - 0.18], [honest, honest], width=0.34, color=BLUE, edgecolor="black", lw=0.6, label="Honest votes against")
ax.bar([0 + 0.18, 1 + 0.18], [att["naive"]["attackerFor"] / 1e6, att["snapshot"]["attackerWeight"] / 1e6], width=0.34,
       color=ORANGE, edgecolor="black", lw=0.6, hatch="//", label="Attacker’s borrowed votes")
ax.text(0, 21.2, "proposal passed", ha="center", fontsize=10)
ax.text(1, 15.0, "attacker has zero weight", ha="center", fontsize=10)
ax.set_xticks([0, 1])
ax.set_xticklabels(cats)
ax.set_ylabel("Votes, millions of tokens")
ax.set_ylim(0, 24)
ax.legend(loc="upper right", fontsize=9.5)
ax.set_title("Flash-loan attack with 20M borrowed tokens", fontsize=11)
save(fig, "fig_flash_loan_attack.png")

# 10. Bitcoin fee gap: fee or price growth needed to hold the security budget
btc = abm["btc"]
fig, ax = plt.subplots(figsize=(6.4, 3.6))
yrs = [r["year"] for r in btc][1:]
ax.plot(yrs, [r["fee_multiplier_to_hold_budget"] for r in btc][1:], color=ORANGE, marker="s", ls="--", ms=6, lw=1.6, label="Fee multiple needed (price flat)")
ax.plot(yrs, [r["price_multiplier_if_fees_flat"] for r in btc][1:], color=BLUE, marker="o", ms=6, lw=1.6, label="Price multiple needed (fees flat)")
ax.set_yscale("log")
ax.set_xticks(yrs)
ax.set_xlabel("Halving year")
ax.set_ylabel("Multiple of 2026 level (log scale)")
ax.yaxis.set_major_formatter(matplotlib.ticker.FormatStrFormatter("%g×"))
ax.legend(loc="lower right", fontsize=9.5)
ax.set_title("Bitcoin’s fee gap widens with every halving", fontsize=11)
save(fig, "fig_bitcoin_fee_gap.png")
