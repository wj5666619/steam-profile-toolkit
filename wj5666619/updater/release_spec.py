"""发布清单的数字签名与字段校验。

不负责：下载清单；不执行替换；不出现 Qt。
调用方：updater.manifest、jobs.update_jobs
"""
import base64
import re

from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

# 上游 Ed25519 公钥（hex，32 字节）。本地只能验不能签：私钥只在发版侧持有。
PUBLIC_KEY_HEX = (
    "c83b5ea727a03d7f73fc8ee2e79f95f60de4930d961af4eb6dab6e2e9aefcb59")
MAX_SIZE = 838_860_800          # 单个补丁/包体积上限（字节）
MAX_MANIFEST = 65_536           # 清单本身大小上限
SIGNATURE_FORMAT = "SteamNeko-public-1"

_VERSION_RE = re.compile(r"[0-9]+(?:\.[0-9]+)+")
_SHA256_RE = re.compile(r"[a-f0-9]{64}")
_KINDS = ("inno", "exe")


class ManifestInvalid(ValueError):
    """清单字段/格式/签名不通过。对外文案统一「发布清单格式或数字签名无效」。"""


def _fail(msg="发布清单格式或数字签名无效"):
    raise ManifestInvalid(msg)


def _decode_signature(value):
    """兼容 base64 / hex 解码签名；非法返回 None。"""
    if not value:
        return None
    raw = str(value).strip()
    try:
        if re.fullmatch(r"[A-Fa-f0-9]+", raw) and len(raw) % 2 == 0:
            return bytes.fromhex(raw)
        return base64.b64decode(raw, validate=True)
    except (ValueError, TypeError):
        return None


def validate_manifest(info):
    """字段与格式校验；返回原 dict，非法抛 ManifestInvalid。

    patches 至多 3 项，每项含 base/sha256/size/from_sha256，sha256 为 64 位小写 hex，
    size 为不超过 MAX_SIZE 的整数。
    """
    if not isinstance(info, dict):
        _fail("发布清单不是 JSON 对象")

    version = str(info.get("version") or "").strip()
    if not _VERSION_RE.fullmatch(version):
        _fail("清单版本号格式无效")

    kind = str(info.get("kind") or "").strip()
    if kind not in _KINDS:
        _fail("清单更新类型无效")

    patches = info.get("patches") or []
    if not isinstance(patches, list) or len(patches) > 3:
        _fail("补丁条目数量无效")
    for patch in patches:
        if not isinstance(patch, dict):
            _fail("补丁条目无效")
        sha = str(patch.get("sha256") or "").strip()
        if not _SHA256_RE.fullmatch(sha):
            _fail("补丁 sha256 无效")
        size = patch.get("size")
        if not isinstance(size, int) or size <= 0 or size > MAX_SIZE:
            _fail("补丁体积无效")
        from_sha = str(patch.get("from_sha256") or "").strip()
        if from_sha and not _SHA256_RE.fullmatch(from_sha):
            _fail("补丁基线 sha256 无效")
    return info


def verify_signature(info, public_key_hex=None):
    """Ed25519 验签；载荷取 ``signed`` 字段，签名取 ``signature``。

    签名可 hex 或 base64。校验通过返回 True；任何字段/签名问题抛 ManifestInvalid。
    """
    validate_manifest(info)
    signed = info.get("signed")
    signature = _decode_signature(info.get("signature"))
    if not isinstance(signed, str) or not signed or not signature:
        _fail("清单缺少签名载荷或签名")

    pub_hex = (public_key_hex or PUBLIC_KEY_HEX).strip()
    try:
        pub_bytes = bytes.fromhex(pub_hex)
        pub = Ed25519PublicKey.from_public_bytes(pub_bytes)
        pub.verify(signature, signed.encode("utf-8"))
    except (InvalidSignature, ValueError, TypeError):
        _fail("发布清单格式或数字签名无效")
    return True
