import base64
import secrets
from enum import IntEnum
from typing import NamedTuple
from urllib.parse import quote

import httpx2
from cryptography.hazmat.primitives.ciphers.aead import AESGCM

HOST = "https://q.qq.com"


class QRCodeStatus(IntEnum):
    NONE = 0
    PENDING = 1
    COMPLETED = 2
    EXPIRED = 3


class BindSession(NamedTuple):
    task_id: str
    bind_key: str

    def build_connect_url(self, source: str = "my-qqbot-service") -> str:
        """构造二维码内容
        Args:
            source: 应用名称
        Returns:
            二维码内容URL，用户可使用QQ扫码绑定
        """
        return f"{HOST}/qqbot/openclaw/connect.html?task_id={quote(self.task_id)}&source={quote(source)}&_wv=2"


class BindResult(NamedTuple):
    status: QRCodeStatus
    "当前二维码状态"
    appid: str | None
    "机器人appid"
    secret: str | None
    "机器人连接密钥"
    user_openid: str | None
    "扫码用户的openid"


async def create_bind_task(client: httpx2.AsyncClient) -> BindSession:
    key = _generate_bind_key()
    r = await client.post(f"{HOST}/lite/create_bind_task", json={"key": key})
    r.raise_for_status()
    data = r.json()
    if data.get("retcode") != 0:
        raise RuntimeError(f"create_bind_task failed: {data}")
    task_id: str | None = (data.get("data") or {}).get("task_id")
    if not task_id:
        raise RuntimeError(f"create_bind_task: missing task_id: {data}")
    return BindSession(task_id=task_id, bind_key=key)


async def poll_bind_result(
    client: httpx2.AsyncClient, bind_session: BindSession
) -> BindResult:
    """检查扫码结果
    Args:
        bind_session: 绑定会话
    """
    r = await client.post(
        f"{HOST}/lite/poll_bind_result", json={"task_id": bind_session.task_id}
    )
    r.raise_for_status()
    data = r.json()
    if data.get("retcode") != 0:
        raise RuntimeError(f"poll_bind_result failed: {data}")
    d = data.get("data") or {}
    return BindResult(
        status=QRCodeStatus(d.get("status", 0)),
        appid=d.get("bot_appid"),
        secret=_decrypt_secret(bind_session.bind_key, secret_encrypted)
        if (secret_encrypted := d.get("bot_encrypt_secret"))
        else None,
        user_openid=d.get("user_openid") or None,
    )


def _generate_bind_key() -> str:
    # 32 字节随机 key，base64；服务端返回的 bot_encrypt_secret 用它做 AES-256-GCM 解密
    return base64.b64encode(secrets.token_bytes(32)).decode()


def _decrypt_secret(bind_key: str, secret_encrypted: str) -> str:
    key = base64.b64decode(bind_key)
    raw = base64.b64decode(secret_encrypted)
    nonce, tag, ciphertext = raw[:12], raw[-16:], raw[12:-16]
    return AESGCM(key).decrypt(nonce, ciphertext + tag, None).decode("utf-8")
