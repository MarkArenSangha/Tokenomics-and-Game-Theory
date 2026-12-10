// Local baseline for GasProbe (same calldata the browser sends to live nodes)
const { network } = require("hardhat"); const fs = require("fs");
const pad = (h) => h + "0".repeat((64 - (h.length % 64)) % 64);
const u = (n) => n.toString(16).padStart(64, "0");
const bytesArg = (h) => u(h.length / 2) + pad(h);
function encOps(tok, pool, bps) { const a = bytesArg(tok), b = bytesArg(pool); return "0x1c4ee32b" + u(0x60) + u(0x60 + a.length / 2) + u(bps) + a + b; }
function encDeploy(init) { return "0x6d52b392" + u(0x20) + bytesArg(init); }
const dec = (h) => { const w = h.slice(2).match(/.{64}/g).map((x) => parseInt(x, 16)); return w[0] === 0x20 && w.length > 2 ? w.slice(2, 2 + w[1]) : w; };
async function main() {
  const code = fs.readFileSync("results/probe_runtime.txt", "utf8").trim();
  const tok = require("../artifacts/contracts/TokenomicsToken.sol/TokenomicsToken.json").bytecode.slice(2);
  const pool = require("../artifacts/contracts/StakingPool.sol/StakingPool.json").bytecode.slice(2);
  const gov = require("../artifacts/contracts/TokenGovernor.sol/TokenGovernor.json").bytecode.slice(2) + u(0xc10c);
  const P = "0x00000000000000000000000000000000000c0de2";
  const call = async (data) => dec(await network.provider.send("eth_call", [{ to: P, data, gas: "0x1000000" }, "latest", { [P]: { code }, "0x000000000000000000000000000000000000c10c": { code: fs.readFileSync("results/clockstub_runtime.txt", "utf8").trim() } }]));
  const out = { network: "hardhat-prague" };
  for (const [k, d] of [["deployGovernor", encDeploy(gov)], ["deployToken", encDeploy(tok)], ["ops0", encOps(tok, pool, 0)], ["ops100", encOps(tok, pool, 100)]]) { try { out[k] = await call(d); } catch (e) { out[k] = String(e.message).slice(0, 120); } }
  console.log(JSON.stringify(out)); fs.writeFileSync("results/probe2_local.json", JSON.stringify(out, null, 2));
}
main();
