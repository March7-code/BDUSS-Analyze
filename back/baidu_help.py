# -*- coding: utf-8 -*-
"""
百度网盘通讯录查询工具 - 帮助信息
"""

import sys
from baidu_config import BATCH_SIZE, OUTPUT_FILE, REQUEST_DELAY


def print_usage(script_name="python baidu_query.py"):
    """打印基本用法"""
    print("\n" + "=" * 60)
    print("用法:")
    print("=" * 60)
    print(f"\n基本命令:")
    print(f"  {script_name} vcf <vcf文件> [输出] [--start N] [--resume]")
    print(f"  {script_name} phone <手机号> [输出]")
    print(f"  {script_name} batch")
    print(f"  {script_name} search <用户名/手机号/UK>")
    print(f"  {script_name} stats")
    print(f"  {script_name} db <子命令>")
    print(f"  {script_name} help")


def print_vcf_options():
    """打印VCF命令选项"""
    print("\n" + "=" * 60)
    print("VCF 查询选项 (断点续传):")
    print("=" * 60)
    print("\n  --start N      从第N批开始查询")
    print("  --resume       使用上次保存的进度继续")
    print("\n示例:")
    print("  python baidu_query.py vcf contacts.vcf")
    print("  python baidu_query.py vcf contacts.vcf results.txt")
    print("  python baidu_query.py vcf contacts.vcf results.txt --start 5")
    print("  python baidu_query.py vcf contacts.vcf results.txt --resume")


def print_db_commands():
    """打印数据库子命令"""
    print("\n" + "=" * 60)
    print("数据库子命令:")
    print("=" * 60)
    print("\n  python baidu_query.py db search <关键词>   - 本地搜索")
    print("  python baidu_query.py db phone <手机号>    - 按手机号查询")
    print("  python baidu_query.py db uk <用户ID>      - 按用户ID查询所有手机号")
    print("  python baidu_query.py db export [文件]     - 导出数据库")
    print("  python baidu_query.py db history [数量]    - 查询历史")


def print_config():
    """打印配置信息"""
    print("\n" + "=" * 60)
    print("当前配置:")
    print("=" * 60)
    print(f"\n  单次查询数量: {BATCH_SIZE}")
    print(f"  请求间隔: {REQUEST_DELAY} 秒")
    print(f"  默认输出文件: {OUTPUT_FILE}")
    print(f"  数据库文件: baidu_users.db")
    print(f"  进度文件: .baidu_query_progress.txt")


def print_examples():
    """打印使用示例"""
    print("\n" + "=" * 60)
    print("使用示例:")
    print("=" * 60)
    print("\n# 查询VCF文件")
    print("python baidu_query.py vcf contacts.vcf")
    print("\n# 查询单个手机号")
    print("python baidu_query.py phone 13800138000")
    print("\n# 搜索用户")
    print("python baidu_query.py search 用户名")
    print("python baidu_query.py search 13800138000")
    print("\n# 查看数据库统计")
    print("python baidu_query.py stats")
    print("\n# 本地搜索")
    print("python baidu_query.py db search 张三")
    print("\n# 断点续传")
    print("python baidu_query.py vcf contacts.vcf --start 5")
    print("python baidu_query.py vcf contacts.vcf --resume")


def print_all():
    """打印完整帮助"""
    script_name = f"python {sys.argv[0]}" if sys.argv else "python baidu_query.py"
    print("\n" + "=" * 60)
    print("百度网盘通讯录查询工具 - 帮助")
    print("=" * 60)

    print_usage(script_name)
    print_vcf_options()
    print_db_commands()
    print_config()
    print_examples()

    print("\n" + "=" * 60)
    print("更多信息:")
    print("=" * 60)
    print("\n  结果文件包含查询到的用户信息和失败记录")
    print("  数据库自动去重，以手机号为唯一索引")
    print("  遇到限流错误会自动停止并保存进度")
    print()


def print_quick():
    """打印快速帮助（一行版）"""
    print("用法: python baidu_query.py vcf|phone|search|stats|db|help [参数...]")
    print("详细: python baidu_query.py help")
