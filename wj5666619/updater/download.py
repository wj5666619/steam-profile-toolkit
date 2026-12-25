"""新版下载校验所需的文件摘要。

不负责：不进行网络请求。
调用方：jobs.update_jobs"""





def _digest(path, algo):
    """流式算摘要；失败返回空串。109MB 文件不会一次性读进内存。"""
    import hashlib
    h = hashlib.new(algo)
    try:
        with open(path, "rb") as f:
            for chunk in iter(lambda: f.read(1024 * 1024), b""):
                h.update(chunk)
        return h.hexdigest().lower()
    except Exception:
        return ""


def file_md5(path):
    """流式算文件 MD5（兼容旧清单）；失败返回空串。"""
    return _digest(path, "md5")


def file_sha256(path):
    """流式算文件 SHA-256（新清单用这个）；失败返回空串。

    MD5 已可人为构造碰撞，不再是「防篡改」的证据；SHA-256 是目前能
    在客户端低成本做到的底线校验。
    """
    return _digest(path, "sha256")
