// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {Test} from "forge-std/Test.sol";
import {ERC20} from "@openzeppelin/contracts/token/ERC20/ERC20.sol";
import {ReentrancyGuard} from "@openzeppelin/contracts/utils/ReentrancyGuard.sol";
import {TimelockController} from "@openzeppelin/contracts/governance/TimelockController.sol";
import {AMMPair} from "../src/AMMPair.sol";
import {AMMRouter} from "../src/AMMRouter.sol";
import {StakingRewards} from "../src/StakingRewards.sol";
import {TestToken} from "../src/TestToken.sol";
import {DEXToken} from "../src/DEXToken.sol";
import {DEXGovernor} from "../src/DEXGovernor.sol";

/// @dev ERC20 that, once armed, calls `target` with `payload` from inside its next transfer
///      (simulates a malicious token with a transfer hook, like ERC777).
contract ReentrantToken is ERC20 {
    address public target;
    bytes public payload;

    constructor() ERC20("Evil", "EVL") {}

    function mint(address to, uint256 amount) external {
        _mint(to, amount);
    }

    function arm(address target_, bytes calldata payload_) external {
        target = target_;
        payload = payload_;
    }

    function _update(address from, address to, uint256 value) internal override {
        super._update(from, to, value);
        address t = target;
        if (t != address(0)) {
            target = address(0); // fire once
            (bool ok, bytes memory ret) = t.call(payload);
            if (!ok) {
                assembly {
                    revert(add(ret, 32), mload(ret))
                }
            }
        }
    }
}

/// @notice SC-22: attacks from the security checklist (ARCHITECTURE 8) that the other suites do not cover.
contract SecurityTest is Test {
    uint256 constant E = 1e18;
    address admin = makeAddr("admin");
    address attacker = makeAddr("attacker");
    address victim = makeAddr("victim");

    // --- 1. Reentrancy: a malicious token re-enters during an external transfer ---

    function test_Pair_Swap_ReentrancyBlocked() public {
        ReentrantToken evil = new ReentrantToken();
        TestToken good = new TestToken("Good", "GOOD", address(this));
        AMMPair pair = new AMMPair(address(evil), address(good), admin);

        evil.mint(address(pair), 1_000 * E);
        good.mint(address(pair), 1_000 * E);
        pair.mint(address(this));

        // Attacker pays GOOD in, asks for EVL out; the EVL transfer re-enters swap.
        good.mint(attacker, 100 * E);
        vm.prank(attacker);
        good.transfer(address(pair), 100 * E);
        evil.arm(address(pair), abi.encodeCall(AMMPair.swap, (1 * E, 0, attacker)));

        vm.prank(attacker);
        vm.expectRevert(ReentrancyGuard.ReentrancyGuardReentrantCall.selector);
        pair.swap(50 * E, 0, attacker);
    }

    function test_Pair_Burn_ReentrancyBlocked() public {
        ReentrantToken evil = new ReentrantToken();
        TestToken good = new TestToken("Good", "GOOD", address(this));
        AMMPair pair = new AMMPair(address(evil), address(good), admin);

        evil.mint(address(pair), 1_000 * E);
        good.mint(address(pair), 1_000 * E);
        uint256 lp = pair.mint(attacker);

        // While burn sends EVL out, try to burn again before balances are updated.
        vm.prank(attacker);
        pair.transfer(address(pair), lp);
        evil.arm(address(pair), abi.encodeCall(AMMPair.burn, (attacker)));
        vm.expectRevert(ReentrancyGuard.ReentrancyGuardReentrantCall.selector);
        pair.burn(attacker);
    }

    function test_Staking_ReentrancyBlocked() public {
        ReentrantToken evilLp = new ReentrantToken();
        DEXToken dex = new DEXToken(address(this));
        StakingRewards staking = new StakingRewards(address(evilLp), address(dex), admin, address(this));

        evilLp.mint(attacker, 100 * E);
        vm.prank(attacker);
        evilLp.approve(address(staking), type(uint256).max);
        vm.prank(attacker);
        staking.stake(10 * E);

        // During withdraw's LP transfer, re-enter withdraw to take the stake twice.
        evilLp.arm(address(staking), abi.encodeCall(StakingRewards.withdraw, (10 * E)));
        vm.prank(attacker);
        vm.expectRevert(ReentrancyGuard.ReentrancyGuardReentrantCall.selector);
        staking.withdraw(10 * E);
        assertEq(staking.balanceOf(attacker), 10 * E);
    }

    // --- 2. First-depositor inflation attack is unprofitable (MINIMUM_LIQUIDITY) ---

    function test_Pair_InflationAttack_Unprofitable() public {
        TestToken a = new TestToken("A", "A", address(this));
        TestToken b = new TestToken("B", "B", address(this));
        AMMPair pair = new AMMPair(address(a), address(b), admin);
        AMMRouter router = new AMMRouter(address(pair));
        uint256 donation = 10_000 * E;
        a.mint(attacker, donation + 2_000);
        b.mint(attacker, donation + 2_000);
        a.mint(victim, 1_000 * E);
        b.mint(victim, 1_000 * E);

        // Attacker: smallest first deposit (sqrt = 1001 -> 1 LP for them, 1000 locked at 0xdead) ...
        vm.startPrank(attacker);
        a.transfer(address(pair), 1001);
        b.transfer(address(pair), 1001);
        pair.mint(attacker);
        assertEq(pair.balanceOf(attacker), 1);
        // ... then donates a lot and syncs reserves with a 1-wei swap, so 1 LP is "worth" a lot.
        a.transfer(address(pair), donation);
        b.transfer(address(pair), donation);
        pair.swap(0, 1, attacker);
        vm.stopPrank();
        uint256 attackerSpent = 2 * (donation + 1001);

        // Victim adds 1,000/1,000 through the Router.
        vm.startPrank(victim);
        a.approve(address(router), type(uint256).max);
        b.approve(address(router), type(uint256).max);
        (uint256 usedA, uint256 usedB, uint256 lp) =
            router.addLiquidity(1_000 * E, 1_000 * E, 0, 0, victim, block.timestamp);
        vm.stopPrank();
        assertGt(lp, 0);

        (uint256 r0, uint256 r1) = pair.getReserves();
        uint256 supply = pair.totalSupply();
        uint256 victimValue = lp * r0 / supply + lp * r1 / supply;
        uint256 attackerValue = pair.balanceOf(attacker) * r0 / supply + pair.balanceOf(attacker) * r1 / supply;

        // Victim loses less than 1% to rounding; attacker loses more than 99% of what they put in
        // (1000/1001 of the donation now backs the LP locked at 0xdead).
        assertGt(victimValue, (usedA + usedB) * 99 / 100);
        assertLt(attackerValue, attackerSpent / 100);
    }

    // --- 3. Governance: votes acquired after the proposal snapshot do not count ---

    function test_Governance_VotesAfterSnapshot_DoNotCount() public {
        DEXToken dex = new DEXToken(address(this));
        TimelockController timelock = new TimelockController(60, new address[](0), new address[](0), address(this));
        DEXGovernor governor = new DEXGovernor(dex, timelock, 1, 30, 1_000 * E);
        timelock.grantRole(timelock.PROPOSER_ROLE(), address(governor));

        address voter = makeAddr("voter");
        dex.transfer(voter, 50_000 * E);
        vm.prank(voter);
        dex.delegate(voter);
        vm.roll(vm.getBlockNumber() + 1);

        address[] memory targets = new address[](1);
        uint256[] memory values = new uint256[](1);
        bytes[] memory calldatas = new bytes[](1);
        targets[0] = address(dex);
        calldatas[0] = abi.encodeCall(dex.totalSupply, ());
        vm.prank(voter);
        uint256 id = governor.propose(targets, values, calldatas, "# Snapshot test\n\nipfs://x");

        uint256 snapshot = governor.proposalSnapshot(id);

        // Late whale: receives 500k DEX (e.g. borrowed) one block AFTER the snapshot, then delegates.
        vm.roll(snapshot + 1);
        dex.transfer(attacker, 500_000 * E);
        vm.prank(attacker);
        dex.delegate(attacker);
        vm.roll(snapshot + 2);
        assertEq(dex.getVotes(attacker), 500_000 * E);

        // Voting power is read at the snapshot block, before the transfer: the whale votes with 0.
        vm.prank(attacker);
        uint256 weight = governor.castVote(id, 0);
        assertEq(weight, 0);
        (uint256 against,,) = governor.proposalVotes(id);
        assertEq(against, 0);
    }

    /// @dev Documents the window: with votingDelay = 1, tokens acquired and delegated up to the snapshot
    ///      block (propose block + 1) still count. Recorded as a limitation in docs/security-checklist.md.
    function test_Governance_VotesUpToSnapshot_Count() public {
        DEXToken dex = new DEXToken(address(this));
        TimelockController timelock = new TimelockController(60, new address[](0), new address[](0), address(this));
        DEXGovernor governor = new DEXGovernor(dex, timelock, 1, 30, 1_000 * E);

        address voter = makeAddr("voter");
        dex.transfer(voter, 50_000 * E);
        vm.prank(voter);
        dex.delegate(voter);
        vm.roll(vm.getBlockNumber() + 1);

        address[] memory targets = new address[](1);
        uint256[] memory values = new uint256[](1);
        bytes[] memory calldatas = new bytes[](1);
        targets[0] = address(dex);
        calldatas[0] = abi.encodeCall(dex.totalSupply, ());
        vm.prank(voter);
        uint256 id = governor.propose(targets, values, calldatas, "# Window test\n\nipfs://x");

        // Whale acquires in the snapshot block itself.
        vm.roll(governor.proposalSnapshot(id));
        dex.transfer(attacker, 500_000 * E);
        vm.prank(attacker);
        dex.delegate(attacker);
        vm.roll(vm.getBlockNumber() + 1);

        vm.prank(attacker);
        assertEq(governor.castVote(id, 0), 500_000 * E);
    }
}
