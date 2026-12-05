# AMM DEX frontend

Use Node 24. From the repository root, run `bash scripts/dev.sh` to start Anvil and deploy the local contracts. In a second terminal, run:

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. Add Anvil to MetaMask with RPC URL `http://127.0.0.1:8545`, chain ID `31337`, and currency symbol `ETH`. Use a local test account as described in the [setup guide](../docs/SETUP.md#5-metamask).

Run `npm run build` and `npm run lint` from this directory. The frontend supports direct visits to `/swap`, `/pool`, `/governance`, and `/history`. Configure the hosting server to serve `index.html` for those paths.

## Receipt memos

For a local receipt test, run the BE-20 backend and IPFS against the same Anvil deployment as the frontend. Vite forwards `/api/receipts/memo` to `http://127.0.0.1:8000/receipts/memo`. Set `RECEIPT_API_TARGET` when starting Vite if the backend uses another URL. Deployments outside Vite need the same forwarding rule.

The default large-swap threshold is 2% of the input-side reserve. If the backend changes `LARGE_TRADE_BPS`, set `VITE_LARGE_TRADE_BPS` to the same value and restart Vite. Confirm the swap first, then sign the optional memo promptly. A memo accepted after the listener has generated the receipt may be absent from that receipt.
