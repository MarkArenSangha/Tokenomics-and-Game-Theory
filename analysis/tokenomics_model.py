# =============================================================================
# Tokenomics & Game Theory — agent-based Monte Carlo of three supply regimes
# Token supply, incentives, network effects, governance, economic sustainability
# =============================================================================
import json
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

rng = np.random.default_rng(7)
OUT = "results/"

# ----------------------------------------------------------------------------
# Calibration (sources in README / paper)
# ----------------------------------------------------------------------------
MONTHS      = 180          # 15-year horizon
RUNS        = 2000         # Monte Carlo paths per regime
SIGMA_M     = 0.51 / np.sqrt(12)   # monthly vol from ETH 1-yr annualised vol 51% (Wolfram|Alpha, Nov 2026)
R_ALT       = 0.04         # outside yield a staker gives up (DeFi lending / T-bills), per year
BETA        = 1.0          # network-effect strength: payoff of joining rises with adoption share n
COST        = 0.20         # private cost of joining -> critical mass n* = COST/BETA = 0.20 (absent other terms)
KAPPA       = 0.15         # replicator speed (monthly)
SPEC        = 0.4          # weight of past-12m price momentum (reflexive / speculative demand)
YIELD_W     = 2.0          # weight of staking yield in the joining payoff
ILLUSION    = 0.5          # share of users who see nominal APR and ignore dilution ("yield illusion")
N0          = 0.15         # starting adoption (just below critical mass: a coordination problem)
Q_USER      = 1.0          # annual on-chain activity per unit of adoption (normalised)
VELOCITY    = 8.0          # token velocity (equation of exchange MV = PQ)
FEE_RATE    = 0.004        # protocol fee as share of activity -> fee yield ~1% of market cap (ETH-like)
ATTACK_BEN  = 0.01         # value an attacker can extract = 1% of annual activity (Budish-style)
S0          = 100.0        # initial circulating supply (normalised, e.g. 100M tokens)


def run_regime(name, params, runs=RUNS, months=MONTHS, keep_paths=False):
    """One regime, many paths. Returns summary and (optionally) median paths."""
    out = dict(survive=[], users=[], price=[], supply=[], stake=[], secratio=[], tip=[], collapse=[])
    paths = {k: np.zeros((runs, months)) for k in ["n", "price", "supply", "stake", "apr", "secratio", "inflation"]}
    for r in range(runs):
        n, S, s = N0, S0, 0.30             # adoption share, supply, staking ratio
        reserve = params["reserve0"]
        hist_p, hold = [], 3.0             # price history, speculative premium over transactional value
        alive, tipped = True, False
        for t in range(months):
            year = t / 12
            activity = Q_USER * n                       # annualised activity (USD-normalised)
            # --- price via equation of exchange + speculative holding ----------
            mcap = (activity / VELOCITY) * hold + 0.02          # +floor: residual option value
            price = mcap / S
            fees = FEE_RATE * activity / 12                     # USD per month
            fees_to_stakers = fees
            tokens_moved = (activity / 12) / price              # on-chain transfer volume, tokens per month
            # --- supply side --------------------------------------------------
            if params["kind"] == "halving":            # Bitcoin-style: emission halves every 4y, ends at the cap
                emit = min(params["e0"] * S0 * 0.5 ** np.floor(year / 4) / 12, reserve); reserve -= emit
                burn = 0.0
            elif params["kind"] == "reserve_apr":      # reference design: target APR paid from reserve, 1% transfer burn
                emit = min(params["apr_target"] * s * S / 12, reserve); reserve -= emit
                burn = params["burn"] * params["taxable"] * tokens_moved
                if params["cap_refills"]: reserve += burn   # burned tokens free head-room under the cap (on-chain finding)
            else:                                       # Ethereum-style: issuance ~ k*sqrt(staked), base-fee burn
                emit = params["k"] * np.sqrt(s * S * S0) / 12
                burn = params["burn_share"] * fees / price
                fees_to_stakers = (1 - params["burn_share"]) * fees
            S = max(S + emit - burn, 1e-6)
            # --- staking game: stake until yield ~ outside option --------------
            reward_usd = emit * price + fees_to_stakers          # monthly
            apr = 12 * reward_usd / max(s * mcap, 1e-9)
            s = float(np.clip(s + 0.05 * (apr - R_ALT) / max(R_ALT, 1e-9) * s, 0.02, 0.9))
            # --- security (PoS): cost to attack = 1/3 of staked value ------------
            attack_cost = s * mcap / 3
            secratio = attack_cost / max(ATTACK_BEN * activity, 1e-9)
            # --- users: network effects + reflexive momentum --------------------
            mom = np.log(price / hist_p[-12]) if len(hist_p) >= 12 else 0.0
            dilution = (emit - burn) / S * 12                    # holders' annual dilution
            perceived_yield = s * apr - (1 - ILLUSION) * dilution   # nominal staking yield minus (partly ignored) dilution
            u = BETA * n - COST + SPEC * np.tanh(mom) + YIELD_W * perceived_yield
            n = float(np.clip(n + KAPPA * n * (1 - n) * np.tanh(3 * u), 1e-4, 1.0))   # replicator dynamics
            if n > 0.5: tipped = True
            # --- speculative demand random walk (calibrated to 51% annual vol) ---
            hold = float(np.clip(hold * np.exp(SIGMA_M * rng.standard_normal() + 0.5 * np.tanh(mom) * 0.05), 0.5, 30))
            # --- security failure: attacked when attack is profitable ------------
            if secratio < 1 and rng.random() < 0.10:             # opportunistic attacker arrives 10%/month
                alive = False
                n *= 0.3; hold *= 0.3
            hist_p.append(price)
            if keep_paths:
                for k, v in zip(["n", "price", "supply", "stake", "apr", "secratio", "inflation"],
                                [n, price / hist_p[0], S, s, apr, min(secratio, 50), dilution]):
                    paths[k][r, t] = v
        out["survive"].append(alive); out["users"].append(n); out["price"].append(price / hist_p[0])
        out["supply"].append(S); out["stake"].append(s); out["secratio"].append(secratio); out["tip"].append(tipped); out["collapse"].append(tipped and n < 0.2)
    summ = dict(regime=name,
                p_no_successful_attack=float(np.mean(out["survive"])),
                p_reached_critical_mass=float(np.mean(out["tip"])),
                p_collapse_after_tipping=float(np.mean(out["collapse"])),
                p_adoption_above_half_y15=float(np.mean(np.array(out["users"]) > 0.5)),
                median_adoption_y15=float(np.median(out["users"])),
                median_price_y15_vs_start=float(np.median(out["price"])),
                median_supply_y15=float(np.median(out["supply"])),
                median_staking_ratio_y15=float(np.median(out["stake"])),
                median_security_ratio_y15=float(np.median(out["secratio"])),
                median_security_ratio_y15_if_tipped=float(np.median(np.array(out["secratio"])[np.array(out["tip"])])) if any(out["tip"]) else None,
                median_staking_ratio_y15_if_tipped=float(np.median(np.array(out["stake"])[np.array(out["tip"])])) if any(out["tip"]) else None,
                median_price_y15_if_tipped=float(np.median(np.array(out["price"])[np.array(out["tip"])])) if any(out["tip"]) else None)
    return summ, ({k: np.median(v, axis=0) for k, v in paths.items()} if keep_paths else None)


REGIMES = {
    "A_fixed_cap_halving": dict(kind="halving", e0=0.02, reserve0=20.0),
    "B_reference_cap_burn_APR10": dict(kind="reserve_apr", apr_target=0.10, reserve0=25.0, burn=0.01, taxable=0.25, cap_refills=True),
    "C_sqrt_issuance_feeburn": dict(kind="sqrt_burn", k=0.0277 * np.sqrt(0.36), burn_share=0.8, reserve0=0.0),
}

print("-" * 80); print("Tokenomics ABM — 3 regimes x", RUNS, "paths x", MONTHS, "months"); print("-" * 80)
summaries, medpaths = [], {}
for name, p in REGIMES.items():
    s, mp = run_regime(name, p, keep_paths=True)
    summaries.append(s); medpaths[name] = mp
    print(f"---- {name}"); [print(f"   {k:28s} {v}") for k, v in s.items() if k != "regime"]
df = pd.DataFrame(summaries); df.to_csv(OUT + "abm_summary.csv", index=False)

# ----------------------------------------------------------------------------
# Sensitivity: reference design — APR target vs reserve runway & attack risk
# ----------------------------------------------------------------------------
sens = []
for apr_t in [0.04, 0.06, 0.08, 0.10, 0.12]:
    p = dict(REGIMES["B_reference_cap_burn_APR10"]); p["apr_target"] = apr_t
    s, _ = run_regime(f"B_APR{int(apr_t*100)}", p, runs=600)
    sens.append(dict(apr_target=apr_t, **{k: v for k, v in s.items() if k != "regime"}))
sens = pd.DataFrame(sens); sens.to_csv(OUT + "abm_sensitivity_apr.csv", index=False)
print("---- Sensitivity of reference design to APR target"); print(sens.round(3).to_string(index=False))

# Yield-illusion sweep: do emission subsidies still bootstrap adoption if users price in dilution?
ill = []
for il in [0.0, 0.25, 0.5, 0.75]:
    globals()["ILLUSION"] = il
    for name in REGIMES:
        s_, _ = run_regime(name, REGIMES[name], runs=600)
        ill.append(dict(illusion=il, regime=name, p_reached_critical_mass=s_["p_reached_critical_mass"]))
globals()["ILLUSION"] = 0.5
ill = pd.DataFrame(ill).pivot(index="illusion", columns="regime", values="p_reached_critical_mass")
ill.to_csv(OUT + "abm_illusion.csv"); print("---- Yield-illusion sweep (P reach critical mass)"); print(ill.round(3).to_string())

# Lending-yield shock (Chitra 2019): outside yield rises from 4% to 8% in Ethereum-style regime
shock = []
for r_alt in [0.02, 0.04, 0.06, 0.08]:
    R_ALT_SAVE = R_ALT; globals()["R_ALT"] = r_alt
    s, _ = run_regime(f"C_ralt{int(r_alt*100)}", REGIMES["C_sqrt_issuance_feeburn"], runs=600)
    globals()["R_ALT"] = R_ALT_SAVE
    shock.append(dict(outside_yield=r_alt, **{k: v for k, v in s.items() if k != "regime"}))
shock = pd.DataFrame(shock); shock.to_csv(OUT + "abm_outside_yield.csv", index=False)
print("---- Outside-yield shock (Ethereum-style)"); print(shock.round(3).to_string(index=False))

# ----------------------------------------------------------------------------
# Closed-form checks (mirrors the Wolfram derivations)
# ----------------------------------------------------------------------------
k_eth = 166.3                                   # ETH: max annual issuance ~ 166.3*sqrt(D) (D in ETH)
D_now = 44.1e6                                  # ETH staked, Oct 2026 (Ethwatch)
apr_now = k_eth / np.sqrt(D_now)
D_star = lambda r: (k_eth / r) ** 2
closed = dict(eth_issuance_apr_at_44M=apr_now,
              eth_annual_issuance_at_44M=k_eth * np.sqrt(D_now),
              eth_equilibrium_staked_if_r_4pct=D_star(0.04), eth_equilibrium_staked_if_r_2pct=D_star(0.02),
              reserve_runway_years_APR10_s40=0.25 / (0.10 * 0.40),
              reserve_runway_years_APR10_s60=0.25 / (0.10 * 0.60),
              fee_revenue_needed_pct_mcap_APR10_s40=0.10 * 0.40)
print("---- closed form"); [print(f"   {k:42s} {v:,.4f}") for k, v in closed.items()]

# Bitcoin security budget at the halvings (fee share 0.528%, 28 Oct 2026, CoinGlass)
fee_share = 0.00528
sub = 3.125; fees = fee_share / (1 - fee_share) * sub
btc = []
for yr, sb in [(2026, 3.125), (2028, 1.5625), (2032, 0.78125), (2036, 0.390625), (2040, 0.1953125)]:
    needed = sub + fees - sb
    btc.append(dict(year=yr, subsidy=sb, fee_multiplier_to_hold_budget=needed / fees, price_multiplier_if_fees_flat=(sub + fees) / (sb + fees)))
btc = pd.DataFrame(btc); btc.to_csv(OUT + "btc_security_budget.csv", index=False)
print("---- Bitcoin security budget"); print(btc.round(2).to_string(index=False))

# ----------------------------------------------------------------------------
# Figures (house style: figsize=(20,10), grid alpha .3)
# ----------------------------------------------------------------------------
lab = {"A_fixed_cap_halving": "A  Fixed cap + halvings", "B_reference_cap_burn_APR10": "B  Cap + 1% burn + 10% APR from reserve",
       "C_sqrt_issuance_feeburn": "C  √-issuance + fee burn"}
fig, ax = plt.subplots(2, 2, figsize=(20, 10))
x = np.arange(MONTHS) / 12
for k, mp in medpaths.items():
    ax[0, 0].plot(x, mp["n"], label=lab[k]); ax[0, 1].plot(x, mp["stake"], label=lab[k])
    ax[1, 0].plot(x, mp["inflation"] * 100, label=lab[k]); ax[1, 1].plot(x, mp["secratio"], label=lab[k])
for a, t in zip(ax.flat, ["Adoption (median path)", "Staking ratio", "Net supply growth, %/yr", "Security ratio (attack cost / attack benefit)"]):
    a.set_title(t); a.grid(True, alpha=0.3); a.legend(); a.set_xlabel("years")
ax[1, 1].axhline(1, color="k", ls="--")
plt.tight_layout(); plt.savefig(OUT + "abm_paths.png", dpi=110)

json.dump(dict(summary=summaries, closed=closed,
               sensitivity=sens.to_dict("records"), illusion=ill.reset_index().to_dict("records"), outside_yield=shock.to_dict("records"),
               btc=btc.to_dict("records"),
               medpaths={k: {kk: [round(float(z), 5) for z in vv[::3]] for kk, vv in v.items()} for k, v in medpaths.items()}),
          open(OUT + "abm_results.json", "w"), indent=1)
print("saved", OUT + "abm_results.json")
