# Tokenomics and Game Theory: When Do Token Incentives Make a Network Sustainable?

Code, data and results for the research paper of the same name by Pablo Campana, Nicholas Pellechi, Nicholás Sánchez, Salvador Sansur, Mark Aren Sangha and Charles Vasseur (IE University, December 2026).

The paper compares three token-supply regimes:

| Regime | Supply rule | Staking rewards | Burn |
| --- | --- | --- | --- |
| A, fixed cap + halvings (Bitcoin-style) | hard cap, emission halves every 4 years | emissions + fees | none |
| B, reference design (Sangha, 2025) | hard cap | 10% APR paid from a 25% reserve | 1% on every transfer |
| C, √-issuance + fee burn (Ethereum-style) | uncapped, issuance ≈ k·√(staked) | issuance + 20% of fees | 80% of fees |

## Repository

```
contracts/   Solidity (OpenZeppelin 5): token, staking pool, governors, flash lender and attacker, gas harness
scripts/     simulate.js (agent simulation of the 3 regimes + flash-loan attack), live_probe.js (read-only gas pricing)
analysis/    governance_onchain.py, governance_game.py, tokenomics_model.py (agent-based Monte Carlo), make_figures.py
data/        Etherscan VoteCast logs (raw/, gzipped) and the per-proposal Uniswap table
results/     every number quoted in the paper (JSON/CSV)
figures/     the charts below
```

## Reproduce

```bash
npm install
npm run compile && npm run simulate
npm run probe                        # needs access to publicnode.com RPC endpoints
pip install numpy pandas matplotlib
python3 analysis/governance_onchain.py
python3 analysis/governance_game.py
python3 analysis/tokenomics_model.py
python3 analysis/make_figures.py
```

All live data were collected on 8 November 2026. No contract was broadcast; to deploy on Sepolia, set `SEPOLIA_KEY` and run `npx hardhat run scripts/simulate.js --network sepolia`.

## Results

**Cap cliff.** Staking yield falls from 12.6% to 1.4% (−89%) in the month emissions hit the cap. Under a cap, the 1% burn is simply re-minted as emissions.

![Staking yield by month under each regime](figures/fig_cap_cliff.png)

**Glamsterdam (EIP-8037).** On Sepolia, deploying the system costs 6.7–7.0× more gas than on mainnet; first delegation 4.7×, first stake 4.1×.

![Gas on Sepolia relative to mainnet](figures/fig_gas_glamsterdam.png)

**Staking equilibrium.** D\* = (k/r)² with k = 166.3 predicts 36.2% of ETH staked at a 2.5% outside yield (observed: 36.1%).

![Share staked against the return on other investments](figures/fig_staking_equilibrium.png)

**Subsidies work through illusion (paper Fig. 1).** The reference design reaches critical mass in 91% of paths against 33% for the fixed cap, but gains only 9 points when users price in dilution.

![Runs reaching critical mass by share of users ignoring dilution](figures/fig_critical_mass_illusion.png)

![Regime B staking ratio and supply growth over 15 years](figures/fig_subsidy_runway.png)

![Median paths of adoption, staking, supply growth and security ratio](results/abm_paths.png)

**Governance concentration (paper Fig. 2).** In Uniswap the Nakamoto coefficient fell from 8 (2024) to 3 (2026), and the largest voter's share rose from 10% to 32%.

![Voters needed for a majority and largest voter's share](figures/fig_governance_concentration.png)

**Flash loans.** A 20M-token loan passes a proposal on the naive governor; the snapshot governor gives the attacker zero weight.

![Naive versus snapshot governor under a flash-loan attack](figures/fig_flash_loan_attack.png)

**Bitcoin's fee gap.** The fee or price growth needed to hold Bitcoin's security budget as the subsidy halves.

![Fee or price growth needed to hold Bitcoin's security budget](figures/fig_bitcoin_fee_gap.png)
