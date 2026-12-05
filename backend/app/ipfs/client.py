import logging
import httpx
from backend.app.config import settings

logger = logging.getLogger(__name__)


class IPFSClient:
    def __init__(self, api_url: str = settings.ipfs_api, gateway_url: str = settings.ipfs_gateway):
        self.api_url = api_url.rstrip("/")
        self.gateway_url = gateway_url.rstrip("/")

    async def get_version(self) -> str:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.post(f"{self.api_url}/api/v0/version")
            resp.raise_for_status()
            return resp.json().get("Version", "unknown")

    async def add_bytes(self, data: bytes, filename: str = "file.bin") -> str:
        params = {"cid-version": 1, "pin": "true"}
        files = {"file": (filename, data)}
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.post(f"{self.api_url}/api/v0/add", params=params, files=files)
            resp.raise_for_status()
            return resp.json()["Hash"]

    async def get_bytes(self, cid: str) -> bytes:
        async with httpx.AsyncClient(timeout=15.0) as client:
            resp = await client.get(f"{self.gateway_url}/ipfs/{cid}")
            resp.raise_for_status()
            return resp.content

    async def pin_to_pinata(self, cid: str, name: str | None = None, jwt: str | None = None) -> bool:
        token = (jwt if jwt is not None else settings.pinata_jwt).strip()
        if not token or token.startswith("<"):
            logger.debug("Bỏ qua pin Pinata cho %s (chưa cấu hình PINATA_JWT)", cid)
            return False
        payload: dict = {"hashToPin": cid}
        if name:
            payload["pinataMetadata"] = {"name": name}
        headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
        try:
            async with httpx.AsyncClient(timeout=10.0) as client:
                resp = await client.post("https://api.pinata.cloud/pinning/pinByHash", json=payload, headers=headers)
                resp.raise_for_status()
            logger.info("Đã pin CID %s lên Pinata", cid)
            return True
        except Exception as exc:
            logger.warning("Pin Pinata thất bại cho %s (không chặn luồng chính): %s", cid, exc)
            return False


ipfs_client = IPFSClient()
