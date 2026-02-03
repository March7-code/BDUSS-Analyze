# -*- coding: utf-8 -*-
"""
百度网盘 API 配置
请根据抓包更新这些值
"""

# BDUSS - 从 Cookie 中获取
BDUSS = ''

# STOKEN - 从 Cookie 中获取
STOKEN = ''

# PTOKEN - 从 Cookie 中获取 (必需，用于 webLogin)
PANPSC = ''

# PASSID - 从 Cookie 中获取 (可选)
PASSID = ''

# BAIDUID - 从 Cookie 中获取 (可选)
BAIDUID = ':FG=1'

# 设备 CUID (可选，留空则不使用)
CUID = ''

# ========== 以下参数会自动获取，留空即可 ==========

# 设备 DEVUID (可选，留空则不使用)
DEVUID = 'CB7NCDHSV'

# 首次启动时间（秒级时间戳，可选）
FIRSTLAUNCHTIME = ''

# BDPP_NDID - (可选)
BDPP_NDID = ''

# BDPP_GID - (可选)
BDPP_GID = ''

# 固定时间戳（毫秒，用于调试 rand 计算）
# 留空则使用当前时间，设置后使用固定值测试
# save6 成功请求使用的时间戳: 1767290311873
FIXED_TIMESTAMP = ''

# 固定 logid（用于调试，留空则自动生成）
# save6 成功请求使用的 logid:
FIXED_LOGID = ''

# 固定 user_list（用于调试，留空则正常加密）
# 设置后直接发送此值，不进行加密
# save6 成功请求使用的 user_list:
FIXED_USER_LIST = ''

# 固定 rand（用于调试，留空则自动生成）
# save6 成功请求使用的 rand:
FIXED_RAND = ''

# 单次查询最大用户数
BATCH_SIZE = 20

# 请求间隔时间（秒）
REQUEST_DELAY = 0

# 查询结果保存路径
OUTPUT_FILE = 'baidu_query_results.txt'

# 数据库文件路径
DB_FILE = 'baidu_user.db'

# 账号配置文件路径
# 格式1（旧）：账号---密码---BDUSS---STOKEN
# 格式2（新）：用户名----账号ID----完整Cookie字符串
ACCOUNT_FILE = r"C:\Users\27462\Desktop\TOOL\TieBa\tool\valid_bduss.txt"


def parse_cookie_string(cookie_str: str) -> dict:
    """
    解析 Cookie 字符串，提取各个字段

    Args:
        cookie_str: Cookie 字符串（格式：key1=value1;key2=value2;...）

    Returns:
        包含各字段的字典: {bduss, stoken, ptoken, passid, baiduuid, ...}
    """
    result = {}
    if not cookie_str:
        return result

    for item in cookie_str.split(';'):
        item = item.strip()
        if '=' in item:
            key, value = item.split('=', 1)
            result[key.strip()] = value.strip()

    return result


def load_account_from_file(file_path: str, line_num: int):
    """
    从账号文件中加载指定行的配置

    Args:
        file_path: 账号文件路径
        line_num: 行号（从1开始）

    Returns:
        格式1: (account, password, bduss, stoken, None)
        格式2: (username, account_id, bduss, stoken, ptoken, full_cookies_dict)
               或 (None, None, None, None, None, None)
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        if line_num < 1 or line_num > len(lines):
            print(f"[-] 行号 {line_num} 超出范围（文件共 {len(lines)} 行）")
            return None, None, None, None, None, None

        line = lines[line_num - 1].strip()
        if not line:
            print(f"[-] 第 {line_num} 行为空")
            return None, None, None, None, None, None

        # 检测格式：使用 ---- 作为分隔符的是新格式
        if '----' in line:
            parts = line.split('----')
            if len(parts) < 3:
                print(f"[-] 第 {line_num} 行格式错误（新格式需要3个字段：用户名----账号ID----Cookie字符串）")
                return None, None, None, None, None, None

            username = parts[0].strip()
            account_id = parts[1].strip()
            cookie_str = parts[2].strip()

            # 解析 Cookie 字符串
            cookies = parse_cookie_string(cookie_str)

            bduss = cookies.get('BDUSS', '')
            stoken = cookies.get('STOKEN', '')
            ptoken = cookies.get('PTOKEN', '')
            passid = cookies.get('PASSID', '')
            baiduid = cookies.get('BAIDUID', '')

            print(f"[+] 使用新格式加载: {username}")
            print(f"    BDUSS: {bduss[:30]}..." if bduss else "    BDUSS: (未找到)")
            print(f"    STOKEN: {stoken[:20]}..." if stoken else "    STOKEN: (未找到)")
            print(f"    PTOKEN: {ptoken[:20]}..." if ptoken else "    PTOKEN: (未找到)")

            return username, account_id, bduss, stoken, ptoken, cookies

        # 旧格式：使用 --- 作为分隔符
        elif '---' in line:
            parts = line.split('---')
            if len(parts) < 4:
                print(f"[-] 第 {line_num} 行格式错误（旧格式需要4个字段：账号---密码---BDUSS---STOKEN）")
                return None, None, None, None, None, None

            account = parts[0].strip()
            password = parts[1].strip()
            bduss = parts[2].strip()
            stoken = parts[3].strip()

            print(f"[+] 使用旧格式加载: {account}")
            return account, password, bduss, stoken, None, None

        else:
            print(f"[-] 第 {line_num} 行格式错误（无法识别分隔符）")
            return None, None, None, None, None, None

    except FileNotFoundError:
        print(f"[-] 文件不存在: {file_path}")
        return None, None, None, None, None, None
    except Exception as e:
        print(f"[-] 读取文件失败: {e}")
        return None, None, None, None, None, None


def list_accounts(file_path: str):
    """
    列出文件中的所有账号

    Args:
        file_path: 账号文件路径
    """
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()

        print(f"\n[*] 账号文件: {file_path}")
        print(f"[*] 共 {len(lines)} 个账号\n")

        for i, line in enumerate(lines, 1):
            line = line.strip()
            if line and '----' in line:
                # 新格式
                parts = line.split('----')
                username = parts[0].strip() if len(parts) > 0 else ''
                account_id = parts[1].strip() if len(parts) > 1 else ''
                print(f"  [{i}] {username} ({account_id}) [新格式]")
            elif line and '---' in line:
                # 旧格式
                parts = line.split('---')
                account = parts[0].strip() if parts else ''
                print(f"  [{i}] {account} [旧格式]")
            elif line:
                print(f"  [{i}] (格式错误: {line[:50]}...)")
            else:
                print(f"  [{i}] (空行)")

    except FileNotFoundError:
        print(f"[-] 文件不存在: {file_path}")
    except Exception as e:
        print(f"[-] 读取文件失败: {e}")
