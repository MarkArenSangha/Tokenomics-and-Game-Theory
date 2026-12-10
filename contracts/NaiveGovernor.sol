// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";

/// @title NaiveGovernor — votes weighted by *current* balance (no snapshot).
/// @notice Deliberately vulnerable design used to test flash-loan vote capture.
contract NaiveGovernor {
    IERC20 public immutable token;
    struct P { uint256 forVotes; uint256 againstVotes; uint256 end; bool executed; }
    mapping(uint256 => P) public proposals;
    mapping(uint256 => mapping(address => bool)) public voted;
    uint256 public count;
    uint256 public quorum;          // absolute tokens
    uint256 public treasuryPayout;  // what the attacker wants to pass

    constructor(IERC20 t, uint256 q) { token = t; quorum = q; }

    function propose() external returns (uint256 id) { id = ++count; proposals[id].end = block.number + 1000; }

    function vote(uint256 id, bool support) external {
        require(block.number <= proposals[id].end && !voted[id][msg.sender]);
        voted[id][msg.sender] = true;
        uint256 w = token.balanceOf(msg.sender);
        if (support) proposals[id].forVotes += w; else proposals[id].againstVotes += w;
    }

    function passed(uint256 id) public view returns (bool) {
        P memory p = proposals[id];
        return p.forVotes >= quorum && p.forVotes > p.againstVotes;
    }
}
