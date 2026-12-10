// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Agent} from "./GasHarness.sol";

/// @title GasProbe
/// @notice Small eth_call probe that receives creation code as calldata, so each probe fits under the
///         EIP-7825 per-transaction cap (2^24 gas). With tx.gas <= cap the EIP-8037 state-gas reservoir is
///         empty, so state-creation gas is drawn from gasleft() and is fully visible to the measurement.
contract GasProbe {
    function _create(bytes memory init) internal returns (address a, uint256 used) {
        uint256 g = gasleft();
        assembly { a := create(0, add(init, 0x20), mload(init)) }
        used = g - gasleft();
        require(a != address(0), "create failed");
    }

    function deployOnly(bytes calldata init) external returns (uint256 used) { (, used) = _create(init); }

    function ops(bytes calldata tokenInit, bytes calldata poolInit, uint16 burnBps) external returns (uint256[] memory g) {
        g = new uint256[](12);
        (address token, uint256 u0) = _create(abi.encodePacked(tokenInit,
            abi.encode("Gov Token", "GOV", uint256(100_000_000e18), uint256(101_000_000e18), burnBps, address(this))));
        (address pool, uint256 u1) = _create(abi.encodePacked(poolInit, abi.encode(token, uint256(2_000_000e18) / 31_536_000)));
        g[0] = u0; g[1] = u1;
        uint256 s = gasleft(); _call(token, abi.encodeWithSignature("setMinter(address)", pool)); g[2] = s - gasleft();
        Agent a1 = new Agent(); Agent a2 = new Agent(); Agent a3 = new Agent();
        s = gasleft(); _call(token, abi.encodeWithSignature("transfer(address,uint256)", address(a1), 1_000_000e18)); g[3] = s - gasleft();
        _call(token, abi.encodeWithSignature("transfer(address,uint256)", address(a2), 1_000_000e18));
        g[4] = a1.exec(token, abi.encodeWithSignature("delegate(address)", address(a1)));
        g[5] = a2.exec(token, abi.encodeWithSignature("delegate(address)", address(a2)));
        g[6] = a1.exec(token, abi.encodeWithSignature("transfer(address,uint256)", address(a2), 10_000e18));
        g[7] = a1.exec(token, abi.encodeWithSignature("transfer(address,uint256)", address(a3), 10_000e18));
        g[8] = a1.exec(token, abi.encodeWithSignature("approve(address,uint256)", pool, type(uint256).max));
        g[9] = a1.exec(pool, abi.encodeWithSignature("stake(uint256)", 100_000e18));
        g[10] = a1.exec(pool, abi.encodeWithSignature("claim()"));
        g[11] = a1.exec(pool, abi.encodeWithSignature("unstake(uint256)", 50_000e18));
    }

    function _call(address t, bytes memory d) internal { (bool ok, ) = t.call(d); require(ok, "call failed"); }
}
