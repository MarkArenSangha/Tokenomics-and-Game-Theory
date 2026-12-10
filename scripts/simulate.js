// Tokenomics & governance simulation
// Runs three supply regimes through the same agent-based scenario and records gas,
// supply, burn, emissions and a flash-loan governance attack on two governor designs.
//   npx hardhat run scripts/simulate.js                 (local, Prague rules)
//   SEPOLIA_KEY=0x... npx hardhat run scripts/simulate.js --network sepolia   (real deployment, small run)
const hre = require("hardhat");
const { ethers, network } = hre;
const fs = require("fs");

const E = (x) => ethers.parseEther(String(x));
const F = (x) => Number(ethers.formatEther(x));
const LIVE = network.name !== "hardhat";
const N_HOLDERS = LIVE ? 4 : 60;
const N_TRANSFERS = LIVE ? 4 : 200;

// deterministic PRNG so runs are reproducible
let seed = 42;
const rnd = () => ((seed = (seed * 1664525 + 1013904223) % 4294967296) / 4294967296);

// Pareto(alpha) weights: alpha ~1.1 reproduces the Gini ~0.94 seen in Uniswap votes
function paretoWeights(n, alpha = 1.1) {
  const w = Array.from({ length: n }, () => 1 / Math.pow(1 - rnd(), 1 / alpha));
  const s = w.reduce((a, b) => a + b, 0);
  return w.map((x) => x / s);
}

const REGIMES = [
  // emissions of 2% of initial supply per year (~0.0634 token/s); capped regimes have 1% head-room left under the cap,
  // i.e. a protocol late in its schedule (Bitcoin today has ~4.5% of its 21M cap left to mine)
  { key: "capped",      label: "Fixed cap, no burn (Bitcoin-style)",        cap: E(101_000_000), burnBps: 0,   eps: E(2_000_000) / 31_536_000n },
  { key: "capped_burn", label: "Fixed cap + 1% transfer burn (reference)", cap: E(101_000_000), burnBps: 100, eps: E(2_000_000) / 31_536_000n },
  { key: "uncapped",    label: "Uncapped emissions (tail inflation)",       cap: 0n,               burnBps: 0,   eps: E(2_000_000) / 31_536_000n },
];

const gas = {};
function rec(regime, fn, r) {
  gas[regime] ??= {};
  (gas[regime][fn] ??= []).push(Number(r.gasUsed));
}
async function send(regime, fn, txp) {
  const tx = await txp; const r = await tx.wait(); rec(regime, fn, r); return r;
}
async function mine(n) { if (!LIVE) await network.provider.send("hardhat_mine", ["0x" + n.toString(16)]); }
async function warp(sec) { if (!LIVE) { await network.provider.send("evm_increaseTime", [sec]); await mine(1); } }

async function runRegime(R, signers) {
  const [owner, ...rest] = signers;
  const holders = LIVE ? Array(N_HOLDERS).fill(owner) : rest.slice(0, N_HOLDERS);
  const out = { key: R.key, label: R.label };

  const Token = await ethers.getContractFactory("TokenomicsToken");
  const token = await Token.deploy("Gov Token", "GOV", E(100_000_000), R.cap, R.burnBps, owner.address);
  rec(R.key, "deployToken", await token.deploymentTransaction().wait());
  const Pool = await ethers.getContractFactory("StakingPool");
  const pool = await Pool.deploy(await token.getAddress(), R.eps);
  rec(R.key, "deployStakingPool", await pool.deploymentTransaction().wait());
  await send(R.key, "setMinter", token.setMinter(await pool.getAddress()));
  const Gov = await ethers.getContractFactory("TokenGovernor");
  const gov = await Gov.deploy(await token.getAddress());
  rec(R.key, "deployGovernor", await gov.deploymentTransaction().wait());

  // 1) distribution: 60% of initial supply to holders (Pareto), rest stays with the treasury
  const w = paretoWeights(N_HOLDERS);
  const alloc = w.map((x) => (E(60_000_000) * BigInt(Math.round(x * 1e9))) / 1_000_000_000n);
  for (let i = 0; i < N_HOLDERS; i++) await send(R.key, "distribute", token.transfer(holders[i].address, alloc[i]));

  // 2) delegation (activates checkpointed voting power)
  for (let i = 0; i < N_HOLDERS; i++) await send(R.key, "delegate", token.connect(holders[i]).delegate(holders[i].address));

  // 3) half of holders stake half their balance
  const stakers = holders.slice(0, Math.ceil(N_HOLDERS / 2));
  for (const h of stakers) {
    const bal = await token.balanceOf(h.address); const amt = bal / 2n;
    await send(R.key, "approve", token.connect(h).approve(await pool.getAddress(), amt));
    await send(R.key, "stake", pool.connect(h).stake(amt));
  }

  // 4) circulation: random peer transfers of 0.5–5% of sender balance
  const supplyBefore = await token.totalSupply();
  let volume = 0n;
  for (let k = 0; k < N_TRANSFERS; k++) {
    const a = holders[Math.floor(rnd() * N_HOLDERS)], b = holders[Math.floor(rnd() * N_HOLDERS)];
    if (a === b && !LIVE) continue;
    const bal = await token.balanceOf(a.address);
    const amt = (bal * BigInt(5 + Math.floor(rnd() * 45))) / 1000n;
    if (amt === 0n) continue;
    volume += amt;
    await send(R.key, "transfer", token.connect(a).transfer(b.address, amt));
  }
  out.transferVolume = F(volume);
  out.burnedFromTransfers = F(await token.totalBurned());
  out.burnRatePerVolume = out.burnedFromTransfers / out.transferVolume;

  // 5) twelve months: emissions accrue, 20k tokens of fees per month go to stakers, stakers claim
  out.monthly = [];
  let prevEmit = 0;
  for (let m = 1; m <= (LIVE ? 1 : 12); m++) {
    await warp(30 * 86400);
    await send(R.key, "approve", token.approve(await pool.getAddress(), E(20_000)));
    await send(R.key, "notifyFees", pool.notifyFees(E(20_000)));
    for (const h of stakers.slice(0, LIVE ? 1 : 3)) await send(R.key, "claim", pool.connect(h).claim());
    const em = F(await pool.totalEmitted()); const st = F(await pool.totalStaked());
    out.monthly.push({ month: m, emittedThisMonth: em - prevEmit, aprEmission: ((em - prevEmit) * 12) / st, aprFees: (20_000 * 12) / st,
                       supply: F(await token.totalSupply()), burned: F(await token.totalBurned()) });
    prevEmit = em;
  }
  out.emitted12m = F(await pool.totalEmitted());
  out.totalStaked = F(await pool.totalStaked());

  // 6) snapshot governance: propose + everyone votes
  const target = await token.getAddress();
  const calldata = token.interface.encodeFunctionData("setBurnExempt", [owner.address, true]);
  const desc = `Proposal ${R.key}`;
  const pr = await send(R.key, "propose", gov.propose([target], [0], [calldata], desc));
  const pid = await gov.hashProposal([target], [0], [calldata], ethers.id(desc));
  await mine(2);
  for (let i = 0; i < N_HOLDERS; i++) await send(R.key, "castVote", gov.connect(holders[i]).castVote(pid, i % 5 === 4 ? 0 : 1));
  const pv = await gov.proposalVotes(pid);
  out.snapshotVotes = { against: F(pv[0]), for: F(pv[1]), quorum: F(await gov.quorum(pr.blockNumber + 1)) };

  out.supplyAfter = F(await token.totalSupply());
  out.supplyChange = out.supplyAfter - F(supplyBefore);
  return { out, token, gov, holders, owner };
}

async function flashLoanAttack(R, ctx) {
  // Lender = a liquidity pool holding 20% of initial supply (borrowable in one tx)
  const { token, gov, holders, owner } = ctx;
  const res = {};
  const Lender = await ethers.getContractFactory("FlashLender");
  const lender = await Lender.deploy(await token.getAddress());
  await token.setBurnExempt(await lender.getAddress(), true);
  await (await token.transfer(await lender.getAddress(), E(20_000_000))).wait();
  const Attacker = await ethers.getContractFactory("VoteAttacker");
  const atk = await Attacker.deploy(await token.getAddress(), await lender.getAddress());
  await token.setBurnExempt(await atk.getAddress(), true);

  // (a) naive governor: weight = balance at vote time
  const Naive = await ethers.getContractFactory("NaiveGovernor");
  const naive = await Naive.deploy(await token.getAddress(), E(4_000_000)); // 4% quorum, same as snapshot gov
  await (await naive.propose()).wait();
  // honest holders vote against until turnout reaches ~5% of supply (the median Uniswap turnout measured on-chain)
  const order = [...holders].sort(() => rnd() - 0.5);
  let against = 0n; const target5 = (await token.totalSupply()) / 20n;
  for (const h of order) { if (against >= target5) break; const b = await token.balanceOf(h.address); if (b === 0n) continue; await (await naive.connect(h).vote(1, false)).wait(); against += b; }
  const before = await naive.proposals(1);
  const r1 = await (await atk.attackNaive(await naive.getAddress(), 1, E(20_000_000))).wait();
  rec(R.key, "flashLoanVote_naive", r1);
  const after = await naive.proposals(1);
  res.naive = { honestAgainst: F(before.againstVotes), attackerFor: F(after.forVotes), passed: await naive.passed(1), attackGas: Number(r1.gasUsed) };

  // (b) snapshot governor: new proposal, attacker borrows *after* snapshot
  const calldata = token.interface.encodeFunctionData("setBurnExempt", [owner.address, false]);
  const desc = "attack target"; const target = await token.getAddress();
  await (await gov.propose([target], [0], [calldata], desc)).wait();
  const pid = await gov.hashProposal([target], [0], [calldata], ethers.id(desc));
  await mine(2);
  const r2 = await (await atk.attackSnapshot(await gov.getAddress(), pid, E(20_000_000))).wait();
  rec(R.key, "flashLoanVote_snapshot", r2);
  res.snapshot = { attackerWeight: F(await atk.weightUsed()), attackGas: Number(r2.gasUsed) };
  return res;
}

async function main() {
  const signers = await ethers.getSigners();
  const results = { network: network.name, chainId: Number((await ethers.provider.getNetwork()).chainId), hardfork: LIVE ? "live" : network.config.hardfork, regimes: [], attack: null };
  let ctxForAttack;
  for (const R of (LIVE ? [REGIMES[1]] : REGIMES)) {
    seed = 42; // same agent behaviour in every regime
    const { out, ...ctx } = await runRegime(R, signers);
    results.regimes.push(out);
    if (R.key === "capped_burn") ctxForAttack = { R, ctx };
    console.log("----", R.label); console.log(out);
  }
  if (!LIVE && ctxForAttack) { results.attack = await flashLoanAttack(ctxForAttack.R, ctxForAttack.ctx); console.log("---- attack", results.attack); }

  const stats = {};
  for (const [reg, fns] of Object.entries(gas)) {
    stats[reg] = {};
    for (const [fn, xs] of Object.entries(fns)) {
      const s = [...xs].sort((a, b) => a - b);
      stats[reg][fn] = { n: s.length, mean: Math.round(s.reduce((a, b) => a + b, 0) / s.length), min: s[0], median: s[Math.floor(s.length / 2)], max: s[s.length - 1] };
    }
  }
  results.gasByFunction = stats;
  results.totalTx = Object.values(gas).flatMap((f) => Object.values(f)).reduce((a, x) => a + x.length, 0);
  fs.writeFileSync(LIVE ? "results/sepolia_results.json" : "results/results.json", JSON.stringify(results, null, 2));
  console.log("---- gas (capped_burn)"); console.table(stats.capped_burn);
  console.log("total tx", results.totalTx);
}

main().catch((e) => { console.error(e); process.exit(1); });
