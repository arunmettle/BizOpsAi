from __future__ import annotations

import base64
import os
from dataclasses import dataclass
from typing import Protocol

from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from app.core.config import get_settings
from app.core.errors import ConfigError


class Encryptor(Protocol):
    def encrypt(self, plaintext: bytes) -> str: ...  # noqa: D401
    def decrypt(self, token: str) -> bytes: ...  # noqa: D401


@dataclass
class LocalAesGcmEncryptor:
    key: bytes

    def encrypt(self, plaintext: bytes) -> str:
        aes = AESGCM(self.key)
        nonce = os.urandom(12)
        ct = aes.encrypt(nonce, plaintext, None)
        return base64.b64encode(nonce + ct).decode()

    def decrypt(self, token: str) -> bytes:
        raw = base64.b64decode(token)
        nonce, ct = raw[:12], raw[12:]
        aes = AESGCM(self.key)
        return aes.decrypt(nonce, ct, None)


def get_encryptor() -> Encryptor:
    settings = get_settings()
    if not settings.encryption_key:
        raise ConfigError("ENCRYPTION_KEY missing or invalid (base64 32 bytes)")
    return LocalAesGcmEncryptor(key=base64.b64decode(settings.encryption_key))


def encrypt_token(token: str) -> str:
    return get_encryptor().encrypt(token.encode())


def decrypt_token(token_enc: str) -> str:
    return get_encryptor().decrypt(token_enc).decode()


def rotate_token(token_enc: str) -> str:
    # With KMS, would decrypt using old, re-encrypt with new. For now just rewrap.
    raw = decrypt_token(token_enc)
    return encrypt_token(raw)

