"""Authenticated, portable Kerov backups; no persistent plaintext or passphrase."""
from contextlib import contextmanager
import os
from pathlib import Path
import tempfile
import tarfile

MAGIC = b"KEROV-BACKUP\x01"
SALT_BYTES = 16
NONCE_BYTES = 12
TAG_BYTES = 16
HEADER_BYTES = len(MAGIC) + SALT_BYTES + NONCE_BYTES
MAX_ARCHIVE = 160 * 1024**2
CHUNK = 1024 * 1024
SUFFIX = ".kerov-backup"


def _key(passphrase, salt):
    if not isinstance(passphrase, str) or not 12 <= len(passphrase) <= 256:
        raise ValueError("Use a backup passphrase of 12–256 characters.")
    try:
        from cryptography.hazmat.primitives.kdf.scrypt import Scrypt
    except ImportError as error:
        raise ValueError("Encrypted backups require python3-cryptography.") from error
    # Fixed versioned KDF parameters, not attacker-controlled archive fields.
    return Scrypt(salt=salt, length=32, n=2**15, r=8, p=1).derive(passphrase.encode("utf-8"))


def _cipher(passphrase, salt, nonce, tag=None):
    from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
    return Cipher(algorithms.AES(_key(passphrase, salt)), modes.GCM(nonce, tag))


def encrypted(path):
    with open(path, "rb") as source:
        return source.read(len(MAGIC)) == MAGIC


def seal(source, output, passphrase):
    """Authenticate a bounded gzip stream using AES-256-GCM and a fresh random salt/nonce."""
    salt, nonce = os.urandom(SALT_BYTES), os.urandom(NONCE_BYTES)
    header = MAGIC + salt + nonce
    # Derive first, to give a useful error when cryptography is missing.
    try:
        encryptor = _cipher(passphrase, salt, nonce).encryptor()
    except ImportError as error:
        raise ValueError("Encrypted backups require python3-cryptography.") from error
    encryptor.authenticate_additional_data(header)
    output.write(header)
    total = 0
    while block := source.read(CHUNK):
        total += len(block)
        if total > MAX_ARCHIVE:
            raise ValueError("Compressed backup exceeds the supported size.")
        output.write(encryptor.update(block))
    output.write(encryptor.finalize())
    output.write(encryptor.tag)


def unseal(source, output, passphrase):
    """Authenticate the complete ciphertext before exposing its plaintext to the restore parser."""
    try:
        from cryptography.exceptions import InvalidTag
    except ImportError as error:
        raise ValueError("Encrypted backups require python3-cryptography.") from error
    size = os.fstat(source.fileno()).st_size
    if not HEADER_BYTES + TAG_BYTES < size <= HEADER_BYTES + MAX_ARCHIVE + TAG_BYTES:
        raise ValueError("Encrypted backup is incomplete or exceeds the supported size.")
    header = source.read(HEADER_BYTES)
    if not header.startswith(MAGIC) or len(header) != HEADER_BYTES:
        raise ValueError("Unsupported encrypted backup version.")
    salt = header[len(MAGIC):len(MAGIC) + SALT_BYTES]
    nonce = header[-NONCE_BYTES:]
    source.seek(-TAG_BYTES, os.SEEK_END)
    tag = source.read(TAG_BYTES)
    source.seek(HEADER_BYTES)
    decryptor = _cipher(passphrase, salt, nonce, tag).decryptor()
    decryptor.authenticate_additional_data(header)
    remaining = size - HEADER_BYTES - TAG_BYTES
    try:
        while remaining:
            block = source.read(min(CHUNK, remaining))
            if not block:
                raise ValueError("Encrypted backup is incomplete.")
            remaining -= len(block)
            output.write(decryptor.update(block))
        output.write(decryptor.finalize())
    except InvalidTag:
        raise ValueError("Incorrect backup passphrase or damaged encrypted backup.") from None
    output.seek(0)


@contextmanager
def open_archive(path, passphrase=None):
    """Read an authenticated portable backup or a legacy tar.gz, never extracting untrusted paths."""
    path = Path(path)
    if not path.is_file() or path.is_symlink():
        raise ValueError("Select a regular backup file.")
    with path.open("rb") as source:
        if source.read(len(MAGIC)) == MAGIC:
            source.seek(0)
            with tempfile.TemporaryFile() as plaintext:
                unseal(source, plaintext, passphrase)
                with tarfile.open(fileobj=plaintext, mode="r:gz") as archive:
                    yield archive
        else:
            if path.name.endswith(SUFFIX):
                raise ValueError("Invalid encrypted backup header.")
            source.seek(0)
            if os.fstat(source.fileno()).st_size > MAX_ARCHIVE:
                raise ValueError("Compressed backup exceeds the supported size.")
            with tarfile.open(fileobj=source, mode="r:gz") as archive:
                yield archive
