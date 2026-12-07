import asyncio
import hashlib
import logging
from email.parser import BytesParser
from email.policy import HTTP

from fastapi import APIRouter, HTTPException, Request

from backend.app.api import auth
from backend.app.ipfs.client import ipfs_client

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/proposals", tags=["proposals"])

MAX_PDF_BYTES = 5 * 1024 * 1024
FIELDS = ("nonce", "expiresAt", "domain", "signature")


def parse_multipart(content_type: str, body: bytes) -> tuple[dict[str, str], bytes | None]:
    """Stdlib multipart parser (python-multipart is not a dependency). Returns (text fields, file bytes)."""
    msg = BytesParser(policy=HTTP).parsebytes(f"Content-Type: {content_type}\r\n\r\n".encode() + body)
    fields: dict[str, str] = {}
    file_bytes = None
    for part in msg.iter_parts():
        name = part.get_param("name", header="content-disposition")
        data = part.get_payload(decode=True) or b""
        if name == "file":
            file_bytes = data
        elif name:
            fields[name] = data.decode("utf-8", errors="replace")
    return fields, file_bytes


@router.post("/upload")
async def upload_proposal(request: Request) -> dict:
    # shortcut: the whole body is read into memory; the 5 MiB cap (+ form overhead) bounds it. Stream if the cap grows.
    if int(request.headers.get("content-length") or 0) > MAX_PDF_BYTES + 64 * 1024:
        raise HTTPException(413, "file too large")
    try:
        fields, pdf = parse_multipart(request.headers.get("content-type", ""), await request.body())
    except Exception:
        raise HTTPException(400, "malformed multipart body") from None
    if pdf is None or any(f not in fields for f in FIELDS) or not auth.SIGNATURE_RE.match(fields["signature"]):
        raise HTTPException(400, "missing field or malformed signature")
    if len(pdf) > MAX_PDF_BYTES:
        raise HTTPException(413, "file too large")
    if not pdf.startswith(b"%PDF-"):
        raise HTTPException(415, "pdf only")
    subject = "sha256:" + hashlib.sha256(pdf).hexdigest()
    signer = auth.verify_auth(fields["domain"], "proposal-upload", subject, fields["nonce"], fields["expiresAt"], fields["signature"])
    try:
        votes, threshold = auth.votes_lookup(signer)
    except Exception as exc:
        logger.warning("votes read failed for %s: %s", signer, exc)
        raise HTTPException(502, "chain unavailable") from exc
    if votes < threshold:
        raise HTTPException(403, "not enough votes")
    try:
        cid = await ipfs_client.add_bytes(pdf, "proposal.pdf")
    except Exception as exc:
        logger.warning("IPFS upload failed: %s", exc)
        raise HTTPException(502, "ipfs unavailable") from exc
    asyncio.create_task(ipfs_client.pin_to_pinata(cid, "proposal.pdf"))  # best-effort, never blocks (it swallows its own errors)
    return {"cid": cid}
