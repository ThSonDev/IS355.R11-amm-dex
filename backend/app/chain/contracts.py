import json
from pathlib import Path

from web3 import Web3

from backend.app.chain.client import get_web3
from backend.app.config import settings


def get_contract(name: str):
    """Contract bound to the address + ABI in the deployments file (the single source of truth)."""
    info = json.loads(Path(settings.deployments_path).read_text(encoding="utf-8"))["contracts"][name]
    return get_web3().eth.contract(address=Web3.to_checksum_address(info["address"]), abi=info["abi"])
