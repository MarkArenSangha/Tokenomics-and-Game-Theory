# ---- Real on-chain governance data (Etherscan) -----------------------------
# Uniswap GovernorBravo (mainnet) VoteCast logs + Sepolia VoteCast logs
import json, glob, gzip, statistics as st
import numpy as np, pandas as pd

def load(pattern):
    rows, seen = [], set()
    for f in sorted(glob.glob(pattern)):
        for x in json.load(gzip.open(f, 'rt'))['result']:
            k = (x['transactionHash'], x['logIndex'])
            if k in seen: continue
            seen.add(k)
            d = x['data'][2:]
            rows.append(dict(
                voter='0x'+x['topics'][1][-40:],
                proposal=int(d[0:64],16), support=int(d[64:128],16),
                votes=int(d[128:192],16)/1e18,
                block=int(x['blockNumber'],16), ts=int(x['timeStamp'],16),
                gasUsed=int(x['gasUsed'],16), gasPrice=int(x['gasPrice'],16),
                contract=x['address']))
    return pd.DataFrame(rows)

def gini(v):
    v = np.sort(np.asarray(v)); n = len(v)
    return float((2*np.arange(1,n+1)-n-1).dot(v)/(n*v.sum())) if v.sum()>0 else np.nan

def nakamoto(v):
    v = np.sort(np.asarray(v))[::-1]; c = np.cumsum(v)/v.sum()
    return int(np.searchsorted(c, 0.5, side='right')+1)

def load_uniswap():
    uni = load('data/raw/uniswap_votecast_raw*.json.gz')
    uni['date'] = pd.to_datetime(uni.ts, unit='s')
    uni['costETH'] = uni.gasUsed*uni.gasPrice/1e18
    return uni

if __name__ == "__main__":
    uni = load_uniswap()
    print('----')
    print(f"Uniswap VoteCast events: {len(uni)}  proposals {uni.proposal.min()}-{uni.proposal.max()}  "
          f"{uni.date.min().date()} -> {uni.date.max().date()}")

    SUPPLY = 1_000_000_000  # UNI total supply
    per = []
    for p, g in uni.groupby('proposal'):
        v = g.votes.values; tot = v.sum(); s = np.sort(v)[::-1]
        per.append(dict(proposal=p, date=g.date.min().date(), voters=len(g),
            votesM=tot/1e6, turnout=tot/SUPPLY, top1=s[0]/tot, top10=s[:10].sum()/tot,
            nakamoto=nakamoto(v), gini=gini(v),
            share_lt1=(v<1).mean(), forShare=g[g.support==1].votes.sum()/tot))
    per = pd.DataFrame(per)
    summary = dict(
        events=int(len(uni)), proposals=int(per.proposal.nunique()),
        median_voters=float(per.voters.median()),
        median_turnout=float(per.turnout.median()),
        median_top1=float(per.top1.median()), median_top10=float(per.top10.median()),
        median_nakamoto=float(per.nakamoto.median()), max_nakamoto=int(per.nakamoto.max()),
        median_gini=float(per.gini.median()),
        voters_lt1UNI=float((uni.votes<1).mean()),
        voters_lt1000UNI=float((uni.votes<1000).mean()),
        weight_share_top1pct_voters=float(np.sort(uni.votes)[::-1][:max(1,len(uni)//100)].sum()/uni.votes.sum()),
        castVote_gas_median=float(uni.gasUsed.median()),
        castVote_cost_ETH_median=float(uni.costETH.median()),
        unanimous_or_90pct=float((per.forShare>0.9).mean()),
    )
    print('---- Per-proposal summary (medians) ----')
    for k,v in summary.items(): print(f'{k:32s} {v}')

    # ---- Sepolia votes (testnet Governor contracts) ----
    sep = load('data/raw/sepolia_votecast_raw*.json.gz')
    sep['date'] = pd.to_datetime(sep.ts, unit='s')
    GLAM = pd.Timestamp('2026-10-06')   # Glamsterdam activated on Sepolia
    pre, post = sep[sep.date<GLAM], sep[sep.date>=GLAM]
    sepolia = dict(events=int(len(sep)), contracts=int(sep.contract.nunique()),
        first=str(sep.date.min().date()), last=str(sep.date.max().date()),
        gas_median_all=float(sep.gasUsed.median()),
        gas_median_pre=float(pre.gasUsed.median()) if len(pre) else None, n_pre=int(len(pre)),
        gas_median_post=float(post.gasUsed.median()) if len(post) else None, n_post=int(len(post)),
        gasprice_median_gwei=float(sep.gasPrice.median()/1e9))
    print('---- Sepolia ----')
    for k,v in sepolia.items(): print(f'{k:24s} {v}')

    per.to_csv('data/uniswap_per_proposal.csv', index=False)
    json.dump(dict(uniswap=summary, sepolia=sepolia), open('data/governance_onchain_summary.json','w'), indent=2, default=str)
