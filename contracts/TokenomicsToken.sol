// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {ERC20Permit} from "@openzeppelin/contracts/token/ERC20/extensions/ERC20Permit.sol";
import {ERC20Votes} from "@openzeppelin/contracts/token/ERC20/extensions/ERC20Votes.sol";
import {Nonces} from "@openzeppelin/contracts/utils/Nonces.sol";
import {Ownable} from "@openzeppelin/contracts/access/Ownable.sol";

/// @title TokenomicsToken
/// @notice Parameterised governance token used to compare supply regimes:
///         - hard cap (maxSupply) or uncapped (maxSupply = 0)
///         - optional burn on every transfer (burnBps, e.g. 100 = 1%)
///         - emissions minted only by the staking pool (minter)
///         - checkpointed voting power (ERC20Votes) for snapshot governance
contract TokenomicsToken is ERC20, ERC20Permit, ERC20Votes, Ownable {
    uint256 public immutable maxSupply;   // 0 = uncapped
    uint16  public immutable burnBps;     // basis points burned per transfer
    address public minter;
    uint256 public totalBurned;
    mapping(address => bool) public burnExempt;

    error CapExceeded();
    error NotMinter();

    constructor(string memory n, string memory s, uint256 initialSupply, uint256 cap_, uint16 burnBps_, address owner_)
        ERC20(n, s) ERC20Permit(n) Ownable(owner_)
    {
        maxSupply = cap_;
        burnBps = burnBps_;
        burnExempt[owner_] = true;
        _mint(owner_, initialSupply);
    }

    function setMinter(address m) external onlyOwner { minter = m; burnExempt[m] = true; }
    function setBurnExempt(address a, bool e) external onlyOwner { burnExempt[a] = e; }

    function mint(address to, uint256 amount) external {
        if (msg.sender != minter) revert NotMinter();
        _mint(to, amount);
    }

    /// @dev Cap is enforced on totalSupply (burned tokens free up head-room, as with a "fixed cap + burn" design)
    function _update(address from, address to, uint256 value) internal override(ERC20, ERC20Votes) {
        if (from == address(0) && maxSupply != 0 && totalSupply() + value > maxSupply) revert CapExceeded();
        if (burnBps != 0 && from != address(0) && to != address(0) && !burnExempt[from] && !burnExempt[to]) {
            uint256 fee = (value * burnBps) / 10_000;
            totalBurned += fee;
            super._update(from, address(0), fee);   // burn
            super._update(from, to, value - fee);
        } else {
            super._update(from, to, value);
        }
    }

    function nonces(address o) public view override(ERC20Permit, Nonces) returns (uint256) { return super.nonces(o); }
}
