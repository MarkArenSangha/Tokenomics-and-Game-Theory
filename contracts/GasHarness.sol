// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {TokenomicsToken} from "./TokenomicsToken.sol";
import {StakingPool} from "./StakingPool.sol";
import {TokenGovernor} from "./TokenGovernor.sol";

contract Agent {
    function exec(address t, bytes calldata d) external returns (uint256 used) {
        uint256 g = gasleft();
        (bool ok, ) = t.call(d);
        used = g - gasleft();
        require(ok, "agent call failed");
    }
}

/// @title GasHarness
/// @notice Read-only gas probe. Placed at an address with an eth_call state override on a live network
///         (Sepolia / mainnet / L2), `run()` deploys the full token system inside one simulated call and
///         returns the gas each step consumed under that network's *current* gas schedule.
///         Nothing is broadcast and no test ether is needed.
contract GasHarness {
    function run(uint16 burnBps) external returns (uint256[] memory g) {
        g = new uint256[](14);
        uint256 s;
        s = gasleft(); TokenomicsToken token = new TokenomicsToken("Gov Token", "GOV", 100_000_000e18, 101_000_000e18, burnBps, address(this)); g[0] = s - gasleft();
        s = gasleft(); StakingPool pool = new StakingPool(token, 2_000_000e18 / uint256(31_536_000)); g[1] = s - gasleft();
        s = gasleft(); token.setMinter(address(pool)); g[2] = s - gasleft();
        s = gasleft(); TokenGovernor gov = new TokenGovernor(token); g[3] = s - gasleft();
        Agent a1 = new Agent(); Agent a2 = new Agent(); Agent a3 = new Agent();
        s = gasleft(); token.transfer(address(a1), 1_000_000e18); g[4] = s - gasleft();       // distribution to a new holder
        token.transfer(address(a2), 1_000_000e18);
        g[5] = a1.exec(address(token), abi.encodeCall(token.delegate, (address(a1))));         // first delegation
        g[6] = a2.exec(address(token), abi.encodeCall(token.delegate, (address(a2))));
        g[7] = a1.exec(address(token), abi.encodeCall(token.transfer, (address(a2), 10_000e18))); // delegated -> delegated (+burn)
        g[8] = a1.exec(address(token), abi.encodeCall(token.transfer, (address(a3), 10_000e18))); // delegated -> new, undelegated holder
        g[9] = a1.exec(address(token), abi.encodeCall(token.approve, (address(pool), type(uint256).max)));
        g[10] = a1.exec(address(pool), abi.encodeCall(pool.stake, (100_000e18)));               // first stake
        g[11] = a1.exec(address(pool), abi.encodeCall(pool.claim, ()));
        g[12] = a1.exec(address(pool), abi.encodeCall(pool.unstake, (50_000e18)));
        address[] memory t = new address[](1); t[0] = address(token);
        uint256[] memory v = new uint256[](1);
        bytes[] memory c = new bytes[](1); c[0] = abi.encodeCall(token.setBurnExempt, (address(this), true));
        g[13] = a1.exec(address(gov), abi.encodeCall(gov.propose, (t, v, c, "probe")));
    }
}
