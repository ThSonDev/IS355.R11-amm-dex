// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

import {ScriptBase} from "./Base.s.sol";
import {TestToken} from "../src/TestToken.sol";
import {DEXToken} from "../src/DEXToken.sol";
import {AMMRouter} from "../src/AMMRouter.sol";
import {DEXRegistry} from "../src/DEXRegistry.sol";
import {StakingRewards} from "../src/StakingRewards.sol";

/// @notice Demo state: test token balances, DEX split (ARCHITECTURE 4.4), first reward period, delegation, Registry roles,
///         token ownership renounced (faucet only afterwards) and a 10,000/10,000 pool.
/// @dev Anvil seeds wallets #1-#3 from the mnemonic. Sepolia has only the deployer and the Backend address
///      (BACKEND_ADDRESS, public only): the deployer funds the pool and keeps and self-delegates the last 30% of DEX.
contract Seed is ScriptBase {
    uint256 internal constant LP_BALANCE = 100_000 ether;
    uint256 internal constant TRADER_BALANCE = 10_000 ether;
    uint256 internal constant COMMUNITY_BALANCE = 10_000 ether;
    uint256 internal constant POOL_AMOUNT = 10_000 ether;
    uint256 internal constant DEX_STAKING = 400_000 ether; // 40%
    uint256 internal constant REWARD_DURATION = 30 days;
    uint256 internal constant DEX_TREASURY = 300_000 ether; // 30%
    uint256 internal constant DEX_PER_WALLET = 100_000 ether; // 10% each

    function run() external {
        bool local = block.chainid == ANVIL;
        require(local || block.chainid == SEPOLIA, "unsupported chain");
        uint256 pk = _deployerKey();
        address backend = local ? vm.addr(_key(BACKEND)) : _backendAddress();

        vm.startBroadcast(pk);
        _seedTestTokens(local, vm.addr(pk));
        _distributeDex(local);
        _fundStaking();
        // Registry admin (the deployer) already has TOKEN_LIST_MANAGER from the constructor.
        DEXRegistry registry = DEXRegistry(_loadAddress("DEXRegistry"));
        registry.grantRole(registry.RECEIPT_ISSUER_ROLE(), backend);
        vm.stopBroadcast();

        if (local) {
            // Community is left undelegated on purpose: the demo shows that step.
            _delegateSelf(_key(LP));
            _delegateSelf(_key(TRADER));
            _addLiquidity(_key(LP));
        } else {
            _delegateSelf(pk);
            _addLiquidity(pk);
        }
    }

    /// @dev The address only; this script never reads the Backend's key on Sepolia.
    function _backendAddress() private view returns (address) {
        string memory value = _env("BACKEND_ADDRESS");
        require(bytes(value).length != 0, "set BACKEND_ADDRESS");
        return vm.parseAddress(value);
    }

    function _seedTestTokens(bool local, address deployer) private {
        TestToken a = TestToken(_loadAddress("TokenA"));
        TestToken b = TestToken(_loadAddress("TokenB"));
        if (local) {
            _mint(a, b, vm.addr(_key(LP)), LP_BALANCE);
            _mint(a, b, vm.addr(_key(TRADER)), TRADER_BALANCE);
            _mint(a, b, vm.addr(_key(COMMUNITY)), COMMUNITY_BALANCE);
        } else {
            _mint(a, b, deployer, POOL_AMOUNT);
        }
        a.renounceOwnership();
        b.renounceOwnership();
    }

    /// @dev Sepolia: the deployer keeps the remaining 30%.
    function _distributeDex(bool local) private {
        DEXToken dex = DEXToken(_loadAddress("DEXToken"));
        dex.transfer(_loadAddress("Timelock"), DEX_TREASURY);
        if (!local) return;
        dex.transfer(vm.addr(_key(LP)), DEX_PER_WALLET);
        dex.transfer(vm.addr(_key(TRADER)), DEX_PER_WALLET);
        dex.transfer(vm.addr(_key(COMMUNITY)), DEX_PER_WALLET);
    }

    /// @dev Starts the first reward period, then the deployer gives up REWARD_DISTRIBUTOR (the Timelock keeps it).
    function _fundStaking() private {
        StakingRewards staking = StakingRewards(_loadAddress("StakingRewards"));
        DEXToken(_loadAddress("DEXToken")).transfer(address(staking), DEX_STAKING);
        staking.notifyRewardAmount(DEX_STAKING, REWARD_DURATION);
        staking.renounceRole(staking.REWARD_DISTRIBUTOR_ROLE(), vm.addr(_deployerKey()));
    }

    function _delegateSelf(uint256 pk) private {
        DEXToken dex = DEXToken(_loadAddress("DEXToken"));
        vm.broadcast(pk);
        dex.delegate(vm.addr(pk));
    }

    function _addLiquidity(uint256 pk) private {
        AMMRouter router = AMMRouter(_loadAddress("AMMRouter"));
        vm.startBroadcast(pk);
        TestToken(_loadAddress("TokenA")).approve(address(router), POOL_AMOUNT);
        TestToken(_loadAddress("TokenB")).approve(address(router), POOL_AMOUNT);
        router.addLiquidity(POOL_AMOUNT, POOL_AMOUNT, POOL_AMOUNT, POOL_AMOUNT, vm.addr(pk), block.timestamp + 1 hours);
        vm.stopBroadcast();
    }

    function _mint(TestToken a, TestToken b, address to, uint256 amount) private {
        a.mint(to, amount);
        b.mint(to, amount);
    }
}
