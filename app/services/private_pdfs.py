"""Resolve indexed blob paths and issue short-lived, read-only PDF links."""
import base64
import binascii
import os
from datetime import datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path
from urllib.parse import unquote, urlsplit

from azure.identity import (AuthenticationRecord, DefaultAzureCredential, DeviceCodeCredential,
                            TokenCachePersistenceOptions)
from azure.storage.blob import BlobSasPermissions, BlobServiceClient, generate_blob_sas

ACCOUNT = os.getenv("AZURE_PDF_STORAGE_ACCOUNT", "chatbothvac")
CONTAINER = os.getenv("AZURE_PDF_CONTAINER", "hvac")
ACCOUNT_URL = f"https://{ACCOUNT}.blob.core.windows.net"
RECORD = Path.home() / ".IdentityService" / "hvac-pdf-account.json"


def blob_name(path):
    if not isinstance(path, str):
        return None
    if not path.startswith("https://"):
        try:
            path = base64.urlsafe_b64decode(path + "===").decode()
        except (ValueError, binascii.Error):
            return None
    prefix = f"{ACCOUNT_URL}/{CONTAINER}/"
    if not path.startswith(prefix):
        return None
    name = unquote(urlsplit(path).path[len(CONTAINER) + 2:])
    if not name.lower().endswith(".pdf") or any(p in ("", ".", "..") for p in name.split("/")):
        return None
    return name


def link_passage(passage, message_id):
    if not passage.get("blob"):
        return passage
    return {**passage, "pdf_path": f"/manual/{message_id}/{passage['id']}"}


def local_credential(record=None):
    tenant = os.getenv("AZURE_TENANT_ID") or (record.tenant_id if record else None)
    if not tenant:
        raise ValueError("Set AZURE_TENANT_ID to the directory that owns the storage account.")
    return DeviceCodeCredential(
        tenant_id=tenant,
        authentication_record=record,
        disable_automatic_authentication=True,
        cache_persistence_options=TokenCachePersistenceOptions(
            name="hvac-pdf-dev", allow_unencrypted_storage=True),
    )


@lru_cache(maxsize=1)
def storage_client():
    if os.getenv("APP_ENV") == "development" and RECORD.exists():
        identity = local_credential(AuthenticationRecord.deserialize(RECORD.read_text()))
    else:
        identity = DefaultAzureCredential()
    return BlobServiceClient(ACCOUNT_URL, credential=identity)


def sign_pdf(name, page):
    client = storage_client()
    now = datetime.now(timezone.utc)
    start, expiry = now - timedelta(minutes=3), now + timedelta(minutes=10)
    key = client.get_user_delegation_key(start, expiry)
    sas = generate_blob_sas(ACCOUNT, CONTAINER, name, user_delegation_key=key,
                            permission=BlobSasPermissions(read=True), expiry=expiry,
                            protocol="https", content_type="application/pdf", content_disposition="inline")
    url = client.get_blob_client(CONTAINER, name).url + "?" + sas
    return url + (f"#page={page}" if isinstance(page, int) and page > 0 else "")


if __name__ == "__main__":
    if os.getenv("APP_ENV") != "development":
        raise SystemExit("Interactive PDF login is only available for local development.")
    RECORD.parent.mkdir(mode=0o700, exist_ok=True)
    record = local_credential().authenticate(scopes=["https://storage.azure.com/.default"])
    RECORD.write_text(record.serialize())
    RECORD.chmod(0o600)
    print("Local PDF identity saved.")
