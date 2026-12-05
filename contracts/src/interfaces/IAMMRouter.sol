// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @notice Interface of AMMRouter (user entry point), ARCHITECTURE 4.3.
interface IAMMRouter {
    /// @notice Emitted per swap with the data the backend and History page need.
    event SwapExecuted(
        address indexed trader,
        address indexed tokenIn,
        address tokenOut,
        uint256 amountIn,
        uint256 amountOut,
        uint256 feeAmount,
        uint256 reserveInBefore,
        uint256 reserveOutBefore,
        address to
    );

    /// @notice block.timestamp is past the deadline.
    error Expired();
    /// @notice Swap output is below amountOutMin.
    error InsufficientOutput();
    /// @notice Token A amount is below amountAMin.
    error InsufficientAAmount();
    /// @notice Token B amount is below amountBMin.
    error InsufficientBAmount();
    /// @notice Pool is empty or the output is not below the reserve.
    error InsufficientLiquidity();
    /// @notice An amount argument is zero.
    error ZeroAmount();
    /// @notice tokenIn is not one of the pair tokens.
    error InvalidToken();

    /// @notice Add liquidity at the current reserve ratio.
    /// @param amountADesired Maximum amount of token A to deposit.
    /// @param amountBDesired Maximum amount of token B to deposit.
    /// @param amountAMin Minimum amount of token A that must be used (slippage bound).
    /// @param amountBMin Minimum amount of token B that must be used (slippage bound).
    /// @param to Receiver of the LP tokens.
    /// @param deadline Latest block timestamp at which the call is valid.
    /// @return amountA Amount of token A deposited.
    /// @return amountB Amount of token B deposited.
    /// @return liquidity Amount of LP minted to `to`.
    function addLiquidity(
        uint256 amountADesired,
        uint256 amountBDesired,
        uint256 amountAMin,
        uint256 amountBMin,
        address to,
        uint256 deadline
    ) external returns (uint256 amountA, uint256 amountB, uint256 liquidity);

    /// @notice Swap an exact input amount of tokenIn.
    /// @param tokenIn Token sold; must be token A or token B of the pair.
    /// @param amountIn Exact amount of tokenIn to sell.
    /// @param amountOutMin Minimum output accepted, otherwise the call reverts (slippage bound).
    /// @param to Receiver of the output token.
    /// @param deadline Latest block timestamp at which the call is valid.
    /// @return amountOut Amount of the other token sent to `to`.
    function swapTokens(address tokenIn, uint256 amountIn, uint256 amountOutMin, address to, uint256 deadline)
        external
        returns (uint256 amountOut);

    /// @notice Burn LP (approve the Router first) and receive both tokens.
    /// @param liquidity Amount of LP to burn.
    /// @param amountAMin Minimum amount of token A to receive (slippage bound).
    /// @param amountBMin Minimum amount of token B to receive (slippage bound).
    /// @param to Receiver of both tokens.
    /// @param deadline Latest block timestamp at which the call is valid.
    /// @return amountA Amount of token A sent to `to`.
    /// @return amountB Amount of token B sent to `to`.
    function removeLiquidity(uint256 liquidity, uint256 amountAMin, uint256 amountBMin, address to, uint256 deadline)
        external
        returns (uint256 amountA, uint256 amountB);

    /// @notice Output amount for an exact input, after fee.
    /// @param tokenIn Token sold; must be token A or token B of the pair.
    /// @param amountIn Amount of tokenIn to sell.
    /// @return Amount of the other token that swapTokens would send at the current reserves.
    function getAmountOut(address tokenIn, uint256 amountIn) external view returns (uint256);

    /// @notice Equivalent amount of B for amountA at the given reserves.
    /// @param amountA Amount of the first token.
    /// @param reserveA Reserve of the first token.
    /// @param reserveB Reserve of the second token.
    /// @return amountA * reserveB / reserveA (rounded down).
    function quote(uint256 amountA, uint256 reserveA, uint256 reserveB) external pure returns (uint256);
}
