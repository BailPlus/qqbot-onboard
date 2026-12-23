# qqbot-onboard

> QQ机器人扫码连接SDK

## 快速开始

```
$ python -m qqbot_onboard -h
usage: python -m qqbot_onboard [-h] [-s]

options:
  -h, --help         show this help message and exit
  -s, --show-secret  显示机器人连接密钥
$ python -m qqbot_onboard
https://q.qq.com/qqbot/openclaw/connect.html?task_id=xxx&source=my-qqbot-service&_wv=2
绑定成功！result.appid='xxx'，result.user_openid='xxx'
```

```python
async def amain(show_secret: bool = False) -> None:
    client = httpx2.AsyncClient()
    session = await create_bind_task(client)
    print(session.build_connect_url())
    while True:
        result = await poll_bind_result(client, session)
        match result.status:
            case QRCodeStatus.COMPLETED:
                print(f"绑定成功！{result.appid=}，{result.user_openid=}")
                if show_secret:
                    print(f"{result.secret=}")
                break
            case QRCodeStatus.EXPIRED:
                print("二维码已过期")
                break
            case _:
                await asyncio.sleep(1)
```