import asyncio
from aiotieba import *
from time import sleep
import aiotieba as tb

def Exit_Program():
	print(f"停止的索引：{index}")
	print("稍微有点问题需要暂停一会再继续重传")

async def GetUserNamebyTiebaID(uid):
    # [6] `async with`是什么？
    async with tb.Client() as client:
        result = await client.tieba_uid2user_info(uid)
    return result

my_tieba_uid = 5508859566
my_uid = asyncio.run(GetUserNamebyTiebaID(my_tieba_uid))
fname_or_fid = "键鼠神教"


async def sign(BDUSS_key: str, *, retry_times: int = 0):
    """
    各种签到
    Args:
        BDUSS (str): 用于创建客户端
        retry_times (int, optional): 重试次数. Defaults to 0.
    """

    async with tb.Client(BDUSS_key) as client:
	    result = await client.follow_user(my_uid.user_id)
	    if result == False:Exit_Program()
	    result = await client.follow_forum(fname_or_fid)
	    if result == False:Exit_Program()
	    result =  await client.sign_forum(fname_or_fid)
	    if result == False:Exit_Program()
	    result = await client.sign_forums()
	    if result == False:Exit_Program()

with open("valid_bduss.txt", 'r') as f:
    datas = f.readlines()
    global index
    index = 82
    for _ in range(82):
        print(f"index = {_}")
        BDUSS = datas[_].split("----")[2]
        print(BDUSS)
        asyncio.run(sign(BDUSS_key = BDUSS))
        sleep(2)