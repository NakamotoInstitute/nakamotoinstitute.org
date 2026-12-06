import json
from pathlib import Path

from sni.main import app

CLIENT_SPEC = Path(__file__).resolve().parents[2] / "client" / "openapi.json"


def test_client_openapi_matches_server():
    assert app.openapi() == json.loads(CLIENT_SPEC.read_text()), (
        "client/openapi.json is stale: run `just openapi` in server/, then "
        "`bun run generate-api` in client/. Never hand-edit lib/api/generated."
    )
