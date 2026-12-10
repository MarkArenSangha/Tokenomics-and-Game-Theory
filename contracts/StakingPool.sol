// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {TokenomicsToken} from "./TokenomicsToken.sol";

/// @title StakingPool
/// @notice Stakers earn (a) protocol emissions minted at `emissionPerSecond`
///         and (b) fee revenue pushed in with `notifyFees`. Reward-per-token accounting.
contract StakingPool {
    TokenomicsToken public immutable token;
    uint256 public emissionPerSecond;
    uint256 public lastUpdate;
    uint256 public rewardPerTokenStored;
    uint256 public totalStaked;
    uint256 public totalEmitted;
    uint256 public totalFeesDistributed;
    address public owner;
    mapping(address => uint256) public staked;
    mapping(address => uint256) public paid;
    mapping(address => uint256) public rewards;

    constructor(TokenomicsToken t, uint256 eps) { token = t; emissionPerSecond = eps; lastUpdate = block.timestamp; owner = msg.sender; }

    function setEmission(uint256 eps) external { require(msg.sender == owner); _accrue(address(0)); emissionPerSecond = eps; }

    function _accrue(address a) internal {
        if (totalStaked > 0 && emissionPerSecond > 0) {
            uint256 dt = block.timestamp - lastUpdate;
            uint256 emit_ = dt * emissionPerSecond;
            uint256 cap = token.maxSupply();
            if (cap != 0) {                       // hard cap: emissions stop at the cap
                uint256 room = cap - token.totalSupply();
                if (emit_ > room) emit_ = room;
            }
            if (emit_ > 0) {
                token.mint(address(this), emit_);
                totalEmitted += emit_;
                rewardPerTokenStored += (emit_ * 1e18) / totalStaked;
            }
        }
        lastUpdate = block.timestamp;
        if (a != address(0)) {
            rewards[a] += (staked[a] * (rewardPerTokenStored - paid[a])) / 1e18;
            paid[a] = rewardPerTokenStored;
        }
    }

    function stake(uint256 amt) external {
        _accrue(msg.sender);
        token.transferFrom(msg.sender, address(this), amt);
        staked[msg.sender] += amt; totalStaked += amt;
    }

    function unstake(uint256 amt) external {
        _accrue(msg.sender);
        staked[msg.sender] -= amt; totalStaked -= amt;
        token.transfer(msg.sender, amt);
    }

    function claim() external returns (uint256 r) {
        _accrue(msg.sender);
        r = rewards[msg.sender]; rewards[msg.sender] = 0;
        token.transfer(msg.sender, r);
    }

    /// @notice Protocol fee revenue routed to stakers (e.g. a "fee switch")
    function notifyFees(uint256 amt) external {
        _accrue(address(0));
        token.transferFrom(msg.sender, address(this), amt);
        if (totalStaked > 0) rewardPerTokenStored += (amt * 1e18) / totalStaked;
        totalFeesDistributed += amt;
    }
}
