require("@nomicfoundation/hardhat-toolbox");
const { subtask } = require("hardhat/config");
const { TASK_COMPILE_SOLIDITY_GET_SOLC_BUILD } = require("hardhat/builtin-tasks/task-names");

// Use the solc-js compiler from npm (binaries.soliditylang.org is not reachable from this sandbox)
subtask(TASK_COMPILE_SOLIDITY_GET_SOLC_BUILD, async (args, hre, runSuper) => {
  if (args.solcVersion === "0.8.28") {
    const p = require.resolve("solc/soljson.js");
    return { compilerPath: p, isSolcJs: true, version: args.solcVersion, longVersion: "0.8.28+commit.7893614a" };
  }
  return runSuper();
});

const SEPOLIA_RPC = process.env.SEPOLIA_RPC || "https://ethereum-sepolia-rpc.publicnode.com";
const KEY = process.env.SEPOLIA_KEY;   // set a funded Sepolia test key to deploy for real
module.exports = {
  solidity: { version: "0.8.28", settings: { optimizer: { enabled: true, runs: 200 }, evmVersion: "prague" } },
  networks: {
    hardhat: { hardfork: "prague", chainId: 31337, blockGasLimit: 60_000_000, accounts: { count: 70 } },
    sepolia: { url: SEPOLIA_RPC, accounts: KEY ? [KEY] : [] },
  },
};
