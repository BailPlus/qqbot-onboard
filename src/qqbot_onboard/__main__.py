import argparse
import asyncio

import httpx2

from . import QRCodeStatus, create_bind_task, poll_bind_result

parser = argparse.ArgumentParser()
parser.add_argument(
    "-s", "--show-secret", action="store_true", help="显示机器人连接密钥"
)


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


if __name__ == "__main__":
    args = parser.parse_args()
    asyncio.run(amain(args.show_secret))
