import json, shutil, subprocess
from pathlib import Path
import pytest
from backend.tests.interop.generate_sample import create_interop_fixtures

INTEROP_DIR = Path(__file__).resolve().parent / "interop"
MJS_SCRIPT = INTEROP_DIR / "test_webcrypto_interop.mjs"

@pytest.mark.skipif(shutil.which("node") is None, reason="Node.js chua duoc cai dat")
def test_python_to_webcrypto_interop(tmp_path: Path):
    create_interop_fixtures(out_dir=tmp_path)
    proc = subprocess.run(["node", str(MJS_SCRIPT), str(tmp_path / "sample_bundle.json")], capture_output=True, text=True)
    assert proc.returncode == 0, proc.stderr
    assert "[PASS] Web Crypto interop verified" in proc.stdout

    default_bundle = INTEROP_DIR / "sample_bundle.json"
    try:
        create_interop_fixtures(out_dir=INTEROP_DIR)
        loaded = json.loads(default_bundle.read_text(encoding="utf-8"))
        assert loaded["envelope"]["v"] == 1
    finally:
        if default_bundle.exists():
            default_bundle.unlink()
