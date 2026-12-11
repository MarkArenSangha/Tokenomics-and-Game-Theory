# ---- Governance game: rational (Downsian) voting calibrated to Uniswap on-chain votes ----
# A holder with weight w votes iff  p_pivotal * w * B + e  >  c   (c = gas cost, e = expressive benefit)
import json, os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from governance_onchain import load_uniswap

uni = load_uniswap()

ETH_USD = 2233.0                      # Wolfram|Alpha, 6 Nov 2026
gas = uni.gasUsed.median(); gp_now = 0.0436e-9   # mainnet base fee today (Etherscan gas oracle), ETH/gas
cost_hist_usd = uni.costETH.median() * ETH_USD
cost_now_usd = gas * gp_now * ETH_USD
print('----'); print(f'median castVote gas {gas:,.0f}; cost at historical gas prices ${cost_hist_usd:.2f}; at today\'s 0.044 gwei ${cost_now_usd:.4f}')

# Weight distribution: all votes on the most contested large proposal (93, Dec 2025)
w = np.sort(uni[uni.proposal == 93].votes.values)[::-1]
tot = w.sum()
def nak(v): v = np.sort(v)[::-1]; return int(np.searchsorted(np.cumsum(v) / v.sum(), 0.5, side='right') + 1)
res = dict(proposal=93, voters=len(w), linear_nakamoto=nak(w), sqrt_nakamoto=nak(np.sqrt(w)),
           top1_share_linear=float(w[0] / tot), top1_share_sqrt=float(np.sqrt(w[0]) / np.sqrt(w).sum()),
           share_voters_below_1_UNI=float((w < 1).mean()))
# pooled over all 37 proposals
per = []
for p, g in uni.groupby('proposal'):
    v = g.votes.values
    per.append(dict(proposal=p, lin=nak(v), sq=nak(np.sqrt(v)), n=len(v)))
per = pd.DataFrame(per)
res.update(median_linear_nakamoto_all=float(per.lin.median()), median_sqrt_nakamoto_all=float(per.sq.median()))

# Pivotality: with N ~ 223 voters and the top 10 casting ~72%, a small holder's chance of being pivotal ~ 0.
# Expected instrumental value of voting for weight w (UNI) on a decision worth B per UNI held = p_piv * w * B.
# Threshold weight above which voting is rational: w* = c / (p_piv * B)
UNI_USD = 6.0   # illustrative token price for the threshold calculation (sensitivity below)
for B in [0.01, 0.05]:                     # decision changes token value by 1% / 5%
    for p_piv in [0.01, 0.001]:
        wstar = cost_hist_usd / (p_piv * B * UNI_USD)
        res[f'wstar_UNI_B{B}_p{p_piv}'] = wstar
        res[f'share_voters_below_wstar_B{B}_p{p_piv}'] = float((uni.votes < wstar).mean())
# Attack economics (share of supply needed to beat median honest turnout)
med_turnout = float(pd.read_csv('data/uniswap_per_proposal.csv').turnout.median())
res.update(median_turnout=med_turnout,
           flashloan_cost_share_of_mcap_naive=med_turnout * 0.0005,   # 5 bp flash fee on borrowed amount
           buy_cost_share_of_mcap_snapshot=med_turnout)                # must hold before the snapshot
for k, v in res.items(): print(f'{k:40s} {v}')
json.dump(res, open('results/governance_game.json', 'w'), indent=2)
