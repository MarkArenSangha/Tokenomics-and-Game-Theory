# Tokenomics and Game Theory: When Do Token Incentives Make a Network Sustainable?

Code, data and results for the research paper of the same name (Mark Aren Sangha, IE University, November 2026).

The project tests three token-supply regimes:

| Regime | Supply rule | Staking rewards | Burn |
| --- | --- | --- | --- |
| A, fixed cap + halvings (Bitcoin-style) | hard cap, emission halves every 4 years | emissions + fees | none |
| B, reference design (Sangha, 2025) | hard cap | 10% APR paid from a 25% reserve | 1% on every transfer |
| C, √-issuance + fee burn (Ethereum-style) | uncapped, issuance ≈ k·√(staked) | issuance + 20% of fees | 80% of fees |

## What is in the repo

```
contracts/          Solidity (OpenZeppelin 5)
  TokenomicsToken.sol   capped/uncapped ERC-20 + ERC20Votes, optional transfer burn, minter = staking pool
  StakingPool.sol       emissions (respecting the cap) + fee distribution, reward-per-token accounting
  TokenGovernor.sol     OpenZeppelin Governor, snapshot voting, 4% quorum
  NaiveGovernor.sol     deliberately vulnerable governor that counts *current* balances
  FlashLender.sol       zero-fee same-transaction loan of the governance token
  VoteAttacker.sol      borrows, votes, repays in one transaction
  GasHarness.sol        eth_call probe: deploys the whole system inside one simulated call
  GasProbe.sol          smaller probe that takes creation code as calldata
  ClockStub.sol         ERC-6372 clock stub used to price the Governor deployment
scripts/
  simulate.js           1,511-transaction agent simulation of the 3 regimes + flash-loan attack (local, Prague rules);
                        with SEPOLIA_KEY set, deploys and runs a short version on Sepolia
  live_probe.js         read-only gas pricing on Sepolia, mainnet, Base, Arbitrum (no broadcast, no test ether)
  probe_local*.js       local baselines for the probes
analysis/
  governance_onchain.py Uniswap Governor Bravo + Sepolia VoteCast logs -> turnout, Gini, Nakamoto coefficient
  governance_game.py    rational-voting threshold, quadratic weighting, flash-loan vs snapshot attack cost
  tokenomics_model.py   agent-based Monte Carlo (2,000 paths x 15 years x 3 regimes) + sensitivity runs
  make_figures.py       draws the charts in figures/ from results/ and data/
data/
  raw/                  Etherscan getLogs responses (gzipped): 11,916 Uniswap votes, 581 Sepolia votes
  uniswap_per_proposal.csv, governance_onchain_summary.json
results/                all outputs quoted in the paper (JSON/CSV/PNG)
figures/                charts of every simulation and data result (made by analysis/make_figures.py)
```

## Reproduce

```bash
npm install
npx hardhat compile            # uses solc-js 0.8.28 from npm (see hardhat.config.js)
npx hardhat run scripts/simulate.js
node scripts/live_probe.js     # needs outbound access to publicnode.com RPC endpoints
pip install numpy pandas matplotlib
python3 analysis/governance_onchain.py
python3 analysis/governance_game.py
python3 analysis/tokenomics_model.py
python3 analysis/make_figures.py   # draws every chart below into figures/
```

To deploy for real on Sepolia: `SEPOLIA_KEY=0x... npx hardhat run scripts/simulate.js --network sepolia`.

## Figures

All charts are drawn by `analysis/make_figures.py` from the files in `results/` and `data/`.

### Token supply: the cap cliff (contract simulation)
![Staking yield by month under each regime](figures/fig_cap_cliff.png)

### Usage costs under Glamsterdam (live-node gas estimates)
![Gas on Sepolia relative to mainnet](figures/fig_gas_glamsterdam.png)

### Incentives: the staking equilibrium (closed form and agent model)
![Share staked against the return on other investments](figures/fig_staking_equilibrium.png)

### Network effects: subsidies work through illusion (agent model, paper Fig. 1)
![Runs reaching critical mass by share of users ignoring dilution](figures/fig_critical_mass_illusion.png)

### Sustainability of the subsidy (agent model, regime B median path)
![Regime B staking ratio and supply growth over 15 years](figures/fig_subsidy_runway.png)

### Reward-rate sensitivity (agent model, regime B)
![Critical mass and staking ratio by promised reward](figures/fig_reward_sensitivity.png)

### Median paths of all three regimes (agent model)
![Adoption, staking, supply growth and security ratio](results/abm_paths.png)

### Governance concentration in Uniswap (on-chain data, paper Fig. 2)
![Voters needed for a majority and largest voter's share](figures/fig_governance_concentration.png)

### The voting game (on-chain data and rational-voting threshold)
![Share of votes below 1 UNI and below the rational threshold](figures/fig_rational_voting.png)

### Flash-loan attack (contract simulation)
![Naive versus snapshot governor under a flash-loan attack](figures/fig_flash_loan_attack.png)

### Bitcoin's fee gap (closed form)
![Fee or price growth needed to hold Bitcoin's security budget](figures/fig_bitcoin_fee_gap.png)

## Key results

* **Cap cliff:** staking yield falls from 12.6% to 1.4% (−89%) in the month emissions hit the cap.
* **Burn recycling:** under a cap on total supply, the 1% burn (25,564 tokens) is re-minted as emissions; supply ends at the cap either way.
* **Glamsterdam (EIP-8037) on Sepolia:** deploying the system costs 6.7–7.0× more gas than on mainnet; first delegation 4.7×, first stake 4.1×.
* **Staking equilibrium:** D\* = (k/r)² with k = 166.3 predicts 36.2% of ETH staked at a 2.5% outside yield (observed: 36.1%).
* **Governance:** in Uniswap the Nakamoto coefficient fell from 8 (2024) to 3 (2026); the largest voter's share rose from 10% to 32%.
* **Flash loans:** a 20M-token loan passes a proposal on the naive governor; the snapshot governor gives the attacker zero weight.
* **Subsidies:** the reference design reaches critical mass in 91% of paths vs 33% (fixed cap), but only +9 points when users price in dilution.

All live data were collected on 8 November 2026. No contract was broadcast; see the paper's method section.
