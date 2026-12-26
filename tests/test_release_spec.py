"""发布清单验签离线测试：真密钥对签发/篡改/伪造/字段非法分支。"""
import base64
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ROOT)

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from wj5666619.updater import release_spec


def _keypair():
    priv = Ed25519PrivateKey.generate()
    pub = priv.public_key().public_bytes_raw().hex()
    return priv, pub


def _manifest(priv, **overrides):
    signed = json.dumps({"version": "2.1.3", "kind": "inno",
                         "patches": []}, separators=(",", ":"))
    sig = priv.sign(signed.encode("utf-8"))
    data = {"version": "2.1.3", "kind": "inno", "patches": [],
            "signed": signed, "signature": base64.b64encode(sig).decode()}
    data.update(overrides)
    return data


def test_valid_signature_passes():
    priv, pub = _keypair()
    info = _manifest(priv)
    assert release_spec.verify_signature(info, public_key_hex=pub) is True


def test_tampered_payload_rejected():
    priv, pub = _keypair()
    info = _manifest(priv)
    info["signed"] = info["signed"].replace("2.1.3", "2.1.4")
    try:
        release_spec.verify_signature(info, public_key_hex=pub)
        raise AssertionError("篡改载荷应当拒绝")
    except release_spec.ManifestInvalid:
        pass


def test_forged_signature_rejected():
    priv, pub = _keypair()
    other = Ed25519PrivateKey.generate()
    info = _manifest(priv)
    info["signature"] = base64.b64encode(other.sign(b"x")).decode()
    try:
        release_spec.verify_signature(info, public_key_hex=pub)
        raise AssertionError("伪造签名应当拒绝")
    except release_spec.ManifestInvalid:
        pass


def test_invalid_fields_rejected():
    priv, pub = _keypair()
    bad = _manifest(priv, version="abc", kind="zip", patches=[{}])
    try:
        release_spec.verify_signature(bad, public_key_hex=pub)
        raise AssertionError("非法字段应当拒绝")
    except release_spec.ManifestInvalid:
        pass


def test_missing_signature_rejected():
    priv, pub = _keypair()
    info = _manifest(priv)
    info.pop("signature")
    try:
        release_spec.verify_signature(info, public_key_hex=pub)
        raise AssertionError("缺签名应当拒绝")
    except release_spec.ManifestInvalid:
        pass
