import json
import logging
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Optional

from fastapi import FastAPI
from web3 import Web3

from backend.app.api.auth import router as auth_router
from backend.app.api.health import router as health_router
from backend.app.api.proposals import router as proposals_router
from backend.app.api.receipts import router as receipts_router
from backend.app.api.sandwich import router as sandwich_router
from backend.app.chain.client import get_web3
from backend.app.config import settings
from backend.app.listener.swap_listener import SwapEventListener
from backend.app.tx_queue.queue import SequentialTxQueue

logger = logging.getLogger(__name__)


def _try_build_listener() -> Optional[SwapEventListener]:
    dep_path = Path(settings.deployments_path)
    if not dep_path.exists():
        logger.info("Chưa có file deployments tại %s -> bỏ qua khởi động SwapEventListener", dep_path)
        return None
    if not settings.receipt_issuer_private_key or settings.receipt_issuer_private_key.startswith("<"):
        logger.info("Chưa cấu hình RECEIPT_ISSUER_PRIVATE_KEY -> bỏ qua khởi động SwapEventListener")
        return None
    if not settings.server_master_key or settings.server_master_key.startswith("<"):
        logger.info("Chưa cấu hình SERVER_MASTER_KEY -> bỏ qua khởi động SwapEventListener")
        return None

    dep = json.loads(dep_path.read_text(encoding="utf-8"))
    contracts = dep.get("contracts", {})
    router_info = contracts.get("AMMRouter")
    registry_info = contracts.get("DEXRegistry")
    if not router_info or not registry_info:
        logger.info("File deployments thiếu AMMRouter hoặc DEXRegistry -> bỏ qua SwapEventListener")
        return None

    w3 = get_web3()
    router_contract = w3.eth.contract(
        address=Web3.to_checksum_address(router_info["address"]),
        abi=router_info["abi"],
    )
    registry_contract = w3.eth.contract(
        address=Web3.to_checksum_address(registry_info["address"]),
        abi=registry_info["abi"],
    )

    tx_queue = SequentialTxQueue()
    tx_queue.configure_web3_sender(
        w3=w3,
        registry_contract=registry_contract,
        issuer_private_key=settings.receipt_issuer_private_key,
        chain_id=int(dep.get("chainId", settings.chain_id)),
    )
    return SwapEventListener(
        w3=w3,
        router_contract=router_contract,
        registry_contract=registry_contract,
        deploy_block=int(dep.get("deployBlock", 0)),
        tx_queue=tx_queue,
    )


@asynccontextmanager
async def lifespan(app: FastAPI):
    listener: Optional[SwapEventListener] = None
    if settings.enable_listener:
        try:
            listener = _try_build_listener()
            if listener is not None:
                listener.tx_queue.start()
                listener.start()
        except Exception as exc:
            logger.warning("Không thể khởi động SwapEventListener: %s", exc)
    yield
    if listener is not None:
        await listener.stop()
        await listener.tx_queue.stop()


app = FastAPI(title="IS355 AMM DEX Backend", version="0.1.0", lifespan=lifespan)
app.include_router(health_router)
app.include_router(auth_router)
app.include_router(receipts_router)
app.include_router(proposals_router)
app.include_router(sandwich_router)
