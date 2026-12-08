"""Guard shared favicon/brand bytes across publish roots."""

from __future__ import annotations

import hashlib
from pathlib import Path

_REPO_ROOT = Path(__file__).resolve().parents[2]
_CLIENT_PUBLIC = _REPO_ROOT / "client" / "public"
_DOCS_PUBLIC = _REPO_ROOT / "docs" / "public"
_SERVER_STATIC = _REPO_ROOT / "server" / "app" / "static"

# Identical copies required in client/public and docs/public.
_CLIENT_DOCS_SHARED = (
    "favicon.ico",
    "favicon.svg",
    "favicon-16x16.png",
    "favicon-32x32.png",
    "apple-touch-icon.png",
    "brand/gy-logo-512.png",
    "brand/logo-light.png",
    "brand/gy-mark-simple-light.svg",
)


def _sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def test_client_and_docs_shared_brand_bytes_match() -> None:
    """Vite and VitePress each ship their own public/; shared icons must stay in sync."""
    for relative in _CLIENT_DOCS_SHARED:
        client_path = _CLIENT_PUBLIC / relative
        docs_path = _DOCS_PUBLIC / relative
        assert client_path.is_file(), f"missing {client_path}"
        assert docs_path.is_file(), f"missing {docs_path}"
        assert _sha256(client_path) == _sha256(docs_path), relative


def test_resume_pdf_logo_matches_client_brand() -> None:
    """PDF embed path must match the site logo (server image has no client/)."""
    relative = "brand/gy-logo-512.png"
    client_path = _CLIENT_PUBLIC / relative
    server_path = _SERVER_STATIC / relative
    assert client_path.is_file(), f"missing {client_path}"
    assert server_path.is_file(), f"missing {server_path}"
    assert _sha256(client_path) == _sha256(server_path)
