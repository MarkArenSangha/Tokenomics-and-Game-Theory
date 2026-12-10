// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;
/// @notice Minimal ERC-6372 clock so the Governor constructor can be gas-probed without a full token.
contract ClockStub {
    function clock() external view returns (uint48) { return uint48(block.number); }
    function CLOCK_MODE() external pure returns (string memory) { return "mode=blocknumber&from=default"; }
}
