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
data/
  raw/                  Etherscan getLogs responses (gzipped): 11,916 Uniswap votes, 581 Sepolia votes
  uniswap_per_proposal.csv, governance_onchain_summary.json
results/                all outputs quoted in the paper (JSON/CSV/PNG)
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
```

To deploy for real on Sepolia: `SEPOLIA_KEY=0x... npx hardhat run scripts/simulate.js --network sepolia`.

## Key results

* **Cap cliff:** staking yield falls from 12.6% to 1.4% (−89%) in the month emissions hit the cap.
* **Burn recycling:** under a cap on total supply, the 1% burn (25,564 tokens) is re-minted as emissions; supply ends at the cap either way.
* **Glamsterdam (EIP-8037) on Sepolia:** deploying the system costs 6.7–7.0× more gas than on mainnet; first delegation 4.7×, first stake 4.1×.
* **Staking equilibrium:** D\* = (k/r)² with k = 166.3 predicts 36.2% of ETH staked at a 2.5% outside yield (observed: 36.1%).
* **Governance:** in Uniswap the Nakamoto coefficient fell from 8 (2024) to 3 (2026); the largest voter's share rose from 10% to 32%.
* **Flash loans:** a 20M-token loan passes a proposal on the naive governor; the snapshot governor gives the attacker zero weight.
* **Subsidies:** the reference design reaches critical mass in 91% of paths vs 33% (fixed cap), but only +9 points when users price in dilution.

All live data were collected on 8 November 2026. No contract was broadcast; see the paper's method section.
