// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @notice Interface of DEXRegistry (RBAC pointers to IPFS resources), ARCHITECTURE 4.7. AccessControl functions are not repeated.
interface IDEXRegistry {
    /// @notice Receipt pointer for a transaction.
    struct Receipt {
        string cid;
        address trader;
        uint64 timestamp;
    }

    /// @notice Token list CID changed.
    event TokenListUpdated(uint256 indexed version, string cid);
    /// @notice Receipt attached to a transaction.
    event ReceiptAttached(bytes32 indexed txHash, address indexed trader, string cid);

    /// @notice A receipt already exists for this txHash.
    error ReceiptExists();
    /// @notice The CID is empty.
    error EmptyCID();

    /// @notice Role allowed to call setTokenList.
    function TOKEN_LIST_MANAGER_ROLE() external view returns (bytes32);
    /// @notice Role allowed to call attachReceipt (backend wallet).
    function RECEIPT_ISSUER_ROLE() external view returns (bytes32);
    /// @notice Role allowed to read all receipts.
    function AUDITOR_ROLE() external view returns (bytes32);

    /// @notice Current token list CID.
    function tokenListCID() external view returns (string memory);
    /// @notice Current token list version.
    function tokenListVersion() external view returns (uint256);
    /// @notice Set the token list CID; TOKEN_LIST_MANAGER_ROLE only.
    /// @param cid IPFS CID of the new token list JSON; must not be empty.
    function setTokenList(string calldata cid) external;

    /// @notice Attach a receipt CID to a transaction; RECEIPT_ISSUER_ROLE only.
    /// @param txHash Hash of the swap transaction.
    /// @param trader Trader of that swap (allowed to read the receipt).
    /// @param cid IPFS CID of the encrypted receipt envelope; must not be empty.
    function attachReceipt(bytes32 txHash, address trader, string calldata cid) external;
    /// @notice Receipt of a transaction; an unknown txHash returns an empty struct (cid == ""), not a revert.
    /// @param txHash Hash of the swap transaction.
    /// @return Receipt with cid, trader and timestamp.
    function getReceipt(bytes32 txHash) external view returns (Receipt memory);
    /// @notice Transaction hashes of a trader's receipts.
    /// @param trader Trader address.
    /// @return Transaction hashes in the order the receipts were attached.
    function receiptsOf(address trader) external view returns (bytes32[] memory);
}
