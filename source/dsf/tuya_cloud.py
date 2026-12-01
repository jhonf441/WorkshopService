"""
Tuya cloud account, only to get the local key of a meter (2026-11-29: the Consumption page sent the owner to run the tinytuya wizard by
SSH and to paste the key by hand).

Each project's Access ID and Access Secret are given once on the page (config["tuya_accounts"], one entry per account; "secret" is one of
config_store.KEYS, so it is saved with the other keys and not on the card). The local keys the cloud answers stay in memory here:
meter.test / meter.save take them by device id, they never go to the browser.
"""
import hashlib
import threading

import tinytuya

from messages import M

REGIONS = ("us", "us-e", "eu", "eu-w", "cn", "in")
EXPIRED = "28841002"  # "IoT Core service subscription has expired": the cloud then lists no device at all
_LOCK = threading.Lock()
_keys = {}  # account id -> {device id: local key}, from the last list of each account


class CloudError(RuntimeError):
    """The cloud did not give the list; args[0] is the message for the person."""


def accounts(config):
    """The saved accounts (the single one of 2.68.0 counts as the first)."""
    found = config.get("tuya_accounts")
    if isinstance(found, list):
        return [a for a in found if isinstance(a, dict) and a.get("access_id") and a.get("secret")]
    one = config.get("tuya_cloud")
    return [one] if isinstance(one, dict) and one.get("access_id") and one.get("secret") else []


def account_id(creds):
    """Short stable name of an account for the page (never the Access ID itself)."""
    return hashlib.sha256(str(creds.get("access_id") or "").encode("utf-8")).hexdigest()[:8]


def public(creds):
    """What a page may know of a saved account."""
    access_id = str(creds.get("access_id") or "")
    shown = access_id[:4] + "…" + access_id[-3:] if len(access_id) > 8 else ""
    return {"account": account_id(creds), "name": str(creds.get("name") or shown), "region": str(creds.get("region") or "us"), "access_id": shown}


def _failure(answer):
    """The message of a cloud answer that failed, or None when it is a list."""
    if not isinstance(answer, dict):
        return M("tuya_cloud_failed", detail="no answer")
    text = str(answer.get("Payload") or answer.get("msg") or "")
    if str(answer.get("code")) == EXPIRED or "subscription has expired" in text:
        return M("tuya_cloud_expired")
    if answer.get("Err") or answer.get("success") is False:
        if "sign invalid" in text or "clientId is invalid" in text or "client_id" in text or "secret invalid" in text:
            return M("tuya_cloud_bad_credentials")
        return M("tuya_cloud_failed", detail=text or str(answer.get("Err") or answer.get("code")))
    return None


def devices(creds):
    """[{id, name, product}] of the devices of one account; keeps their local keys for key_of(). Raises CloudError."""
    try:
        cloud = tinytuya.Cloud(apiRegion=creds["region"], apiKey=creds["access_id"], apiSecret=creds["secret"])
        answer = cloud.error if cloud.error else cloud.getdevices(verbose=True)
    except Exception as e:  # no internet, DNS, an answer that is not JSON...
        raise CloudError(M("tuya_cloud_failed", detail=str(e)[:200]))
    failure = _failure(answer)
    if failure:
        raise CloudError(failure)
    found = [d for d in (answer.get("result") or []) if isinstance(d, dict) and d.get("id")]
    if not found:
        raise CloudError(M("tuya_cloud_no_devices"))
    with _LOCK:
        _keys[account_id(creds)] = {d["id"]: str(d.get("local_key") or "") for d in found}
    return [{"id": d["id"], "name": str(d.get("name") or "").strip(), "product": str(d.get("product_name") or "")} for d in found]


def key_of(device_id):
    """Local key of a device of the last lists, or ""."""
    with _LOCK:
        return next((k[device_id] for k in _keys.values() if k.get(device_id)), "")


def forget(account=None):
    """Drops the keys of one account, or of all of them."""
    with _LOCK:
        if account is None:
            _keys.clear()
        else:
            _keys.pop(account, None)
