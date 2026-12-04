"""File encryption into the .fenc format: PBKDF2-HMAC-SHA256 + AES-192 CTR (C++ core aes_core) + HMAC-SHA256.
"""

import hashlib
import hmac
import os
import secrets

from crypto import aes_core

MAGIC = b"FENC"
VERSION = 1
SALT_SIZE = 16
NONCE_SIZE = 12
HMAC_SIZE = 32
HEADER_SIZE = len(MAGIC) + 1 + SALT_SIZE + NONCE_SIZE  # 33 bytes

PBKDF2_ITERATIONS = 600_000
AES_KEY_SIZE = 24
HMAC_KEY_SIZE = 32
BLOCK_SIZE = 16
CHUNK_SIZE = 1024 * 1024 # 1 MiB


def derive_keys(password: str, salt: bytes):
    material = hashlib.pbkdf2_hmac(
        "sha256",
        password.encode("utf-8"),
        salt,
        PBKDF2_ITERATIONS,
        dklen=AES_KEY_SIZE + HMAC_KEY_SIZE
    )

    return (
        material[:AES_KEY_SIZE],
        material[AES_KEY_SIZE:]
    )


def encrypt_file(input_path: str, output_path: str, password: str, progress) -> None:
    """Encrypts a file. progress(fraction from 0 to 1) is called after each chunk."""
    salt = secrets.token_bytes(SALT_SIZE)
    nonce = secrets.token_bytes(NONCE_SIZE)
    header = MAGIC + bytes([VERSION]) + salt + nonce
    aes_key, mac_key = derive_keys(password, salt)
    mac = hmac.new(mac_key, header, hashlib.sha256)
    size = os.path.getsize(input_path)
    done = 0

    with open(input_path, "rb") as source, open(output_path, "wb") as target:
        target.write(header)
        while chunk := source.read(CHUNK_SIZE):
            encrypted = aes_core.transform(chunk, aes_key, nonce, done // BLOCK_SIZE)
            mac.update(encrypted)
            target.write(encrypted)
            done += len(chunk)
            progress(done / size)
        target.write(mac.digest())
    progress(1.0)


def decrypt_file(input_path: str, output_path: str, password: str, progress) -> None:
    """First verifies the HMAC of the whole file and only then decrypts it into output_path."""
    size = os.path.getsize(input_path)
    data_size = size - HEADER_SIZE - HMAC_SIZE

    with open(input_path, "rb") as source:
        header = source.read(HEADER_SIZE)
        if data_size < 0 or header[:len(MAGIC)] != MAGIC or header[len(MAGIC)] != VERSION:
            raise ValueError("The file is not a FileEncryptor encrypted file.")
        salt = header[len(MAGIC) + 1:len(MAGIC) + 1 + SALT_SIZE]
        nonce = header[len(MAGIC) + 1 + SALT_SIZE:]
        aes_key, mac_key = derive_keys(password, salt)

        # HMAC verification
        mac = hmac.new(mac_key, header, hashlib.sha256)
        done = 0
        while done < data_size:
            chunk = source.read(min(CHUNK_SIZE, data_size - done))
            mac.update(chunk)
            done += len(chunk)
            progress(done / data_size / 2)
        if not hmac.compare_digest(mac.digest(), source.read(HMAC_SIZE)):
            raise ValueError("Wrong password or the file is corrupted.")

        # decryption
        source.seek(HEADER_SIZE)
        done = 0
        with open(output_path, "wb") as target:
            while done < data_size:
                chunk = source.read(min(CHUNK_SIZE, data_size - done))
                target.write(aes_core.transform(chunk, aes_key, nonce, done // BLOCK_SIZE))
                done += len(chunk)
                progress(0.5 + done / data_size / 2)
    progress(1.0)
