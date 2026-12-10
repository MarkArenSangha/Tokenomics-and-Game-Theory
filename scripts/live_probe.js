// Live-network gas probe (read-only). Prices the token system on Sepolia, mainnet, Base and Arbitrum
// without broadcasting anything: eth_estimateGas for deployments, eth_call + state override for operations.
//   node scripts/live_probe.js          (after `npx hardhat compile`)
const fs = require("fs");
const RPC = {
  sepolia: "https://ethereum-sepolia-rpc.publicnode.com",
  mainnet: "https://ethereum-rpc.publicnode.com",
  base: "https://base-rpc.publicnode.com",
  arbitrum: "https://arbitrum-one-rpc.publicnode.com",
};
const art = (n) => require(`../artifacts/contracts/${n}.sol/${n}.json`);
const { AbiCoder, parseEther, Interface } = require("ethers");
const enc = AbiCoder.defaultAbiCoder();
const u = (n) => n.toString(16).padStart(64, "0");
const rpc = async (url, method, params) =>
  (await (await fetch(url, { method: "POST", headers: { "content-type": "application/json" }, body: JSON.stringify({ jsonrpc: "2.0", id: 1, method, params }) })).json());

async function main() {
  const tok = art("TokenomicsToken").bytecode + enc.encode(["string", "string", "uint256", "uint256", "uint16", "address"],
    ["Gov Token", "GOV", parseEther("100000000"), parseEther("101000000"), 100, "0x000000000000000000000000000000000000dEaD"]).slice(2);
  const pool = art("StakingPool").bytecode + enc.encode(["address", "uint256"], ["0x000000000000000000000000000000000000c0de", parseEther("2000000") / 31536000n]).slice(2);
  const gov = art("TokenGovernor").bytecode + u(0xc10c);
  const STUB = art("ClockStub").deployedBytecode, S = "0x000000000000000000000000000000000000c10c";
  const H = "0x00000000000000000000000000000000000c0de1", HARNESS = art("GasHarness").deployedBytecode;
  const hi = new Interface(art("GasHarness").abi);
  const out = { collectedAt: new Date().toISOString() };
  for (const [net, url] of Object.entries(RPC)) {
    const F = "0x000000000000000000000000000000000000dEaD"; out[net] = {};
    for (const [k, data, ov] of [["deployToken", tok], ["deployStakingPool", pool], ["deployGovernor", gov, { [S]: { code: STUB } }]]) {
      const r = await rpc(url, "eth_estimateGas", ov ? [{ from: F, data }, "latest", ov] : [{ from: F, data }, "latest"]);
      out[net][k] = r.result ? parseInt(r.result) : r.error;
    }
    // Operations: 50M call gas so that, on Glamsterdam networks, the EIP-8037 reservoir is exhausted by the deployments
    for (const bps of [0, 100]) {
      const r = await rpc(url, "eth_call", [{ from: F, to: H, data: hi.encodeFunctionData("run", [bps]), gas: "0x2FAF080" }, "latest", { [H]: { code: HARNESS } }]);
      out[net][`ops_burn${bps}`] = r.result ? hi.decodeFunctionResult("run", r.result)[0].map(Number) : r.error;
    }
    const b = await rpc(url, "eth_getBlockByNumber", ["latest", false]);
    Object.assign(out[net], { block: parseInt(b.result.number), baseFeeGwei: parseInt(b.result.baseFeePerGas) / 1e9, gasLimit: parseInt(b.result.gasLimit) });
  }
  console.log(JSON.stringify(out, null, 2));
  fs.writeFileSync("results/live_results_rerun.json", JSON.stringify(out, null, 2));
}
main();
