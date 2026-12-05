# AMM DEX frontend

Use Node 24. From the repository root, run `bash scripts/dev.sh` to start Anvil and deploy the local contracts. In a second terminal, run:

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:5173. Add Anvil to MetaMask with RPC URL `http://127.0.0.1:8545`, chain ID `31337`, and currency symbol `ETH`. Use a local test account as described in the [setup guide](../docs/SETUP.md#5-metamask).

Run `npm run build` and `npm run lint` from this directory. The frontend supports direct visits to `/swap`, `/pool`, `/governance`, and `/history`. Configure the hosting server to serve `index.html` for those paths.
