// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {IERC20} from "@openzeppelin/contracts/token/ERC20/IERC20.sol";

interface IFlashBorrower { function onFlashLoan(uint256 amount) external; }

/// @title FlashLender — zero-fee, same-transaction loan of the governance token (as a DEX/lending pool would offer)
contract FlashLender {
    IERC20 public immutable token;
    constructor(IERC20 t) { token = t; }
    function flashLoan(uint256 amount) external {
        uint256 before = token.balanceOf(address(this));
        token.transfer(msg.sender, amount);
        IFlashBorrower(msg.sender).onFlashLoan(amount);
        require(token.balanceOf(address(this)) >= before, "not repaid");
    }
}
