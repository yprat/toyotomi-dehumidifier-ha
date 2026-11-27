"""Find Gree/EWPE devices on the local network (UDP broadcast "scan" on port 7000)."""
import base64
import json
import socket
import time

from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

from . import AAD, GENERIC_KEY, IV, ToyotomiClient

SCAN_PORT = 7000
ECB_KEY = b"a3K8Bx%2r8Y7#xDh"  # public generic key used in scan replies of V1/V2 modules


def _decode(data):
    """Return the decrypted scan info dict, or None if it is not a valid reply."""
    try:
        response = json.loads(data[:data.rfind(b"}") + 1])
        if response.get("t") != "pack":
            return None
        pack = base64.b64decode(response["pack"])
        if "tag" in response:
            plain = AESGCM(GENERIC_KEY).decrypt(IV, pack + base64.b64decode(response["tag"]), AAD)
        else:
            decryptor = Cipher(algorithms.AES(ECB_KEY), modes.ECB()).decryptor()
            plain = decryptor.update(pack) + decryptor.finalize()
        return json.loads(plain[:plain.rfind(b"}") + 1])
    except Exception:
        return None


def scan(targets, timeout=2.0):
    """Send a scan to every target (broadcast or unicast IP). Returns {mac: {"host", "model"}}."""
    found = {}
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.settimeout(0.3)
        for target in targets:
            try:
                sock.sendto(b'{"t":"scan"}', (target, SCAN_PORT))
            except OSError:
                continue
        end = time.monotonic() + timeout
        while time.monotonic() < end:
            try:
                data, addr = sock.recvfrom(8192)
            except (TimeoutError, socket.timeout):
                continue
            except OSError:
                break
            info = _decode(data)
            mac = (info or {}).get("mac") or (info or {}).get("cid")
            if mac:
                found[mac.replace(":", "").lower()] = {
                    "host": addr[0], "model": info.get("hid") or info.get("model") or ""}
    return found


DEHUMIDIFIER = "dehumidifier"
OTHER = "other"


def probe(host, mac):
    """Tell a dehumidifier from other Gree devices (e.g. air conditioners).

    Returns DEHUMIDIFIER, OTHER (answers, but has no dehumidifier fields) or None (no answer).
    Devices answer unknown fields with an empty list, so an air conditioner returns no values
    for the dehumidifier-only fields Dwet / DwatSen / DwatFul.
    """
    client = ToyotomiClient(host, mac)
    client.timeout = 2
    try:
        client.bind()
        response = client._exchange(
            {"cols": ["Dwet", "DwatSen", "DwatFul"], "mac": client.mac, "t": "status"}, client.key)
    except Exception:
        return None
    values = response.get("dat") or []
    if len(values) == 3 and all(type(v) is int for v in values):
        return DEHUMIDIFIER
    return OTHER
