// Runs the GasHarness through eth_call + state override on the local Prague node (baseline for the live probes)
const { ethers, network } = require("hardhat");
const fs = require("fs");
const LABELS = ["deployToken","deployStakingPool","setMinter","deployGovernor","distributeNewHolder","delegateFirst","delegateSecond",
  "transferDelegated","transferToNewHolder","approve","stakeFirst","claim","unstake","propose"];
async function main() {
  const code = fs.readFileSync("results/harness_runtime.txt", "utf8").trim();
  const iface = new ethers.Interface(require("../artifacts/contracts/GasHarness.sol/GasHarness.json").abi);
  const H = "0x00000000000000000000000000000000000c0de1";
  const out = {};
  for (const bps of [0, 100]) {
    const data = iface.encodeFunctionData("run", [bps]);
    const raw = await network.provider.send("eth_call", [{ to: H, data, gas: "0x2FAF080" }, "latest", { [H]: { code } }]);
    const g = iface.decodeFunctionResult("run", raw)[0].map(Number);
    out[bps ? "burn1pct" : "noBurn"] = Object.fromEntries(LABELS.map((l, i) => [l, g[i]]));
  }
  console.log(out);
  fs.writeFileSync("results/probe_local.json", JSON.stringify({ network: "hardhat-prague", ...out }, null, 2));
}
main();
