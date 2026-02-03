# -*- coding: utf-8 -*-
"""
百度网盘用户信息数据库存储模块
以手机号为唯一索引，避免重复查询
"""

import sqlite3
import json
import time
from pathlib import Path
from typing import Dict, List, Optional
from datetime import datetime


class BaiduUserDatabase:
    """百度网盘用户数据库"""

    def __init__(self, db_path: str = "baidu_user.db"):
        """
        初始化数据库

        Args:
            db_path: 数据库文件路径
        """
        self.db_path = db_path
        self.conn = None
        self._init_db()

    def _init_db(self):
        """初始化数据库表结构"""
        self.conn = sqlite3.connect(self.db_path, check_same_thread=False)
        self.conn.row_factory = sqlite3.Row  # 支持字典方式访问
        self._create_tables()
        self._create_indexes()

    def _create_tables(self):
        """创建表"""
        cursor = self.conn.cursor()

        # 用户信息表 - 以手机号为唯一索引
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS users (
                phone TEXT PRIMARY KEY,
                uk INTEGER,
                uname TEXT,
                nick_name TEXT,
                remark TEXT,
                display_name TEXT,
                avatar_url TEXT,
                intro TEXT,
                wangpan_user INTEGER,
                follow_flag INTEGER,
                black_flag INTEGER,
                secureemail TEXT,
                user_type INTEGER,
                first_query_time TEXT,
                last_query_time TEXT,
                query_count INTEGER DEFAULT 1,
                raw_data TEXT
            )
        """)

        # 用户索引表（按 uk 建立索引，用于按用户ID查询所有手机号）
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS user_index (
                uk INTEGER PRIMARY KEY,
                phone_count INTEGER DEFAULT 0,
                first_seen TEXT,
                last_seen TEXT
            )
        """)

        # 查询历史表
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS query_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                query_time TEXT,
                query_type TEXT,
                query_keyword TEXT,
                result_count INTEGER,
                success INTEGER,
                error_msg TEXT
            )
        """)

        # 凭证表 - 存储自己的 BDUSS、STOKEN 和 PANPSC
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS credentials (
                bduss TEXT PRIMARY KEY,
                stoken TEXT,
                pansc TEXT,
                last_update_time TEXT,
                last_success_time TEXT
            )
        """)

        self.conn.commit()

    def _create_indexes(self):
        """创建索引"""
        cursor = self.conn.cursor()

        # 用户名索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_uname
            ON users(uname)
        """)

        # 昵称索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_nick_name
            ON users(nick_name)
        """)

        # 备注索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_remark
            ON users(remark)
        """)

        # uk 索引（用于按用户ID查询）
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_users_uk
            ON users(uk)
        """)

        # 查询历史时间索引
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_query_history_time
            ON query_history(query_time)
        """)

        self.conn.commit()

    def insert_or_update_user(self, user_data: Dict, phone: str) -> bool:
        """
        插入或更新用户信息（以手机号为唯一键，自动去重）

        Args:
            user_data: 用户信息字典
            phone: 手机号（唯一标识）

        Returns:
            是否成功插入新数据（False表示已存在且仅更新）
        """
        try:
            cursor = self.conn.cursor()
            now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

            raw_data = json.dumps(user_data, ensure_ascii=False)

            # 检查手机号是否已存在
            cursor.execute("SELECT query_count FROM users WHERE phone = ?", (phone,))
            row = cursor.fetchone()

            if row:
                # 手机号存在，更新用户信息
                query_count = row['query_count'] + 1
                old_uk = cursor.execute("SELECT uk FROM users WHERE phone = ?", (phone,)).fetchone()['uk']

                cursor.execute("""
                    UPDATE users SET
                        uk = COALESCE(?, uk),
                        uname = COALESCE(?, uname),
                        nick_name = COALESCE(?, nick_name),
                        remark = COALESCE(?, remark),
                        display_name = COALESCE(?, display_name),
                        avatar_url = COALESCE(?, avatar_url),
                        intro = COALESCE(?, intro),
                        wangpan_user = COALESCE(?, wangpan_user),
                        follow_flag = COALESCE(?, follow_flag),
                        black_flag = COALESCE(?, black_flag),
                        secureemail = COALESCE(?, secureemail),
                        user_type = COALESCE(?, user_type),
                        last_query_time = ?,
                        query_count = ?,
                        raw_data = ?
                    WHERE phone = ?
                """, (
                    user_data.get('uk'),
                    user_data.get('uname'),
                    user_data.get('nick_name'),
                    user_data.get('remark'),
                    user_data.get('display_name'),
                    user_data.get('avatar_url'),
                    user_data.get('intro'),
                    user_data.get('wangpan_user'),
                    user_data.get('follow_flag'),
                    user_data.get('black_flag'),
                    user_data.get('secureemail'),
                    user_data.get('user_type'),
                    now,
                    query_count,
                    raw_data,
                    phone
                ))

                # 更新用户索引
                new_uk = user_data.get('uk', old_uk)
                if new_uk != old_uk:
                    self._update_user_index(old_uk, new_uk, now)
                else:
                    self._update_user_index_last_seen(new_uk, now)

                return False  # 已存在，仅更新

            else:
                # 新手机号，插入
                uk = user_data.get('uk')
                cursor.execute("""
                    INSERT INTO users (
                        phone, uk, uname, nick_name, remark, display_name, avatar_url,
                        intro, wangpan_user, follow_flag, black_flag,
                        secureemail, user_type,
                        first_query_time, last_query_time, query_count, raw_data
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """, (
                    phone,
                    uk,
                    user_data.get('uname'),
                    user_data.get('nick_name'),
                    user_data.get('remark'),
                    user_data.get('display_name'),
                    user_data.get('avatar_url'),
                    user_data.get('intro'),
                    user_data.get('wangpan_user'),
                    user_data.get('follow_flag'),
                    user_data.get('black_flag'),
                    user_data.get('secureemail'),
                    user_data.get('user_type'),
                    now, now, 1, raw_data
                ))

                # 更新用户索引
                self._increment_user_index(uk, now)

                return True  # 新插入

        except Exception as e:
            print(f"[-] 数据库操作失败: {e}")
            return False

        finally:
            self.conn.commit()

    def _increment_user_index(self, uk: int, now: str):
        """增加用户索引计数（新用户）"""
        if not uk:
            return
        cursor = self.conn.cursor()
        cursor.execute("SELECT phone_count FROM user_index WHERE uk = ?", (uk,))
        row = cursor.fetchone()
        if row:
            cursor.execute("""
                UPDATE user_index SET phone_count = phone_count + 1, last_seen = ?
                WHERE uk = ?
            """, (now, uk))
        else:
            cursor.execute("""
                INSERT INTO user_index (uk, phone_count, first_seen, last_seen)
                VALUES (?, 1, ?, ?)
            """, (uk, now, now))
        self.conn.commit()

    def _update_user_index(self, old_uk: int, new_uk: int, now: str):
        """更新用户索引（uk 变更）"""
        if not old_uk or not new_uk:
            return
        cursor = self.conn.cursor()
        # 减少旧 uk 计数
        cursor.execute("""
            UPDATE user_index SET phone_count = phone_count - 1
            WHERE uk = ?
        """, (old_uk,))
        # 增加新 uk 计数
        self._increment_user_index(new_uk, now)

    def _update_user_index_last_seen(self, uk: int, now: str):
        """更新用户索引最后出现时间"""
        if not uk:
            return
        cursor = self.conn.cursor()
        cursor.execute("""
            UPDATE user_index SET last_seen = ?
            WHERE uk = ?
        """, (now, uk))
        self.conn.commit()

    def insert_users_batch(self, users: List[Dict], phone: str = None) -> int:
        """
        批量插入用户信息

        Args:
            users: 用户信息列表
            phone: 手机号（当查询单个手机号时使用）

        Returns:
            新插入的数量
        """
        new_count = 0
        for user in users:
            # 如果有 input 字段（返回的原始手机号），优先使用
            query_phone = user.get('input', phone)
            if query_phone:
                query_phone = query_phone.replace('-', '').replace(' ', '')
            else:
                query_phone = phone

            if query_phone and self.insert_or_update_user(user, query_phone):
                new_count += 1

        return new_count

    def log_query(self, query_type: str, keyword: str, result_count: int,
                  success: bool = True, error_msg: str = None):
        """
        记录查询历史

        Args:
            query_type: 查询类型 (phone/username/uk/vcf)
            keyword: 查询关键词
            result_count: 结果数量
            success: 是否成功
            error_msg: 错误信息
        """
        cursor = self.conn.cursor()
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
        cursor.execute("""
            INSERT INTO query_history (query_time, query_type, query_keyword, result_count, success, error_msg)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (now, query_type, keyword, result_count, 1 if success else 0, error_msg))
        self.conn.commit()

    def search_by_phone(self, phone: str) -> Optional[Dict]:
        """按手机号搜索用户（O(log n)）"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM users WHERE phone = ?", (phone,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def search_by_uname(self, uname: str) -> List[Dict]:
        """按用户名搜索（支持模糊匹配）"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM users WHERE uname LIKE ?
        """, (f"%{uname}%",))
        return [dict(row) for row in cursor.fetchall()]

    def search_by_nick_name(self, nick_name: str) -> List[Dict]:
        """按昵称搜索（支持模糊匹配）"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM users WHERE nick_name LIKE ?
        """, (f"%{nick_name}%",))
        return [dict(row) for row in cursor.fetchall()]

    def search_by_uk(self, uk: int) -> List[Dict]:
        """按用户ID搜索（返回该用户的所有手机号记录）"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT * FROM users WHERE uk = ?", (uk,))
        return [dict(row) for row in cursor.fetchall()]

    def search_all(self, keyword: str) -> List[Dict]:
        """全局搜索（手机号/用户名/昵称/备注）"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM users
            WHERE phone LIKE ?
               OR uname LIKE ?
               OR nick_name LIKE ?
               OR remark LIKE ?
               OR display_name LIKE ?
        """, (f"%{keyword}%",) * 5)
        return [dict(row) for row in cursor.fetchall()]

    def get_all_users(self, limit: int = None, offset: int = 0) -> List[Dict]:
        """获取所有用户"""
        cursor = self.conn.cursor()
        sql = "SELECT * FROM users ORDER BY last_query_time DESC"
        if limit:
            sql += " LIMIT ? OFFSET ?"
            cursor.execute(sql, (limit, offset))
        else:
            cursor.execute(sql)
        return [dict(row) for row in cursor.fetchall()]

    def get_phones_by_uk(self, uk: int) -> List[str]:
        """获取指定用户的所有手机号"""
        cursor = self.conn.cursor()
        cursor.execute("SELECT phone FROM users WHERE uk = ?", (uk,))
        return [row['phone'] for row in cursor.fetchall()]

    def get_query_history(self, limit: int = 100) -> List[Dict]:
        """获取查询历史"""
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT * FROM query_history
            ORDER BY query_time DESC
            LIMIT ?
        """, (limit,))
        return [dict(row) for row in cursor.fetchall()]

    def get_stats(self) -> Dict:
        """获取数据库统计信息"""
        cursor = self.conn.cursor()
        stats = {}

        cursor.execute("SELECT COUNT(*) as count FROM users")
        stats['total_phones'] = cursor.fetchone()['count']

        cursor.execute("SELECT COUNT(DISTINCT uk) as count FROM users WHERE uk IS NOT NULL")
        stats['total_users'] = cursor.fetchone()['count']

        cursor.execute("SELECT COUNT(*) as count FROM query_history")
        stats['total_queries'] = cursor.fetchone()['count']

        cursor.execute("SELECT COUNT(*) as count FROM users WHERE wangpan_user = 1")
        stats['wangpan_users'] = cursor.fetchone()['count']

        cursor.execute("SELECT COUNT(*) as count FROM users WHERE follow_flag = 1")
        stats['following_users'] = cursor.fetchone()['count']

        # 最近查询时间
        cursor.execute("SELECT MAX(last_query_time) as time FROM users")
        stats['last_query_time'] = cursor.fetchone()['time']

        # 数据库文件大小
        stats['db_size_mb'] = round(Path(self.db_path).stat().st_size / (1024 * 1024), 2) if Path(self.db_path).exists() else 0

        # 今日查询数
        cursor.execute("""
            SELECT COUNT(*) as count FROM query_history
            WHERE DATE(query_time) = DATE('now')
        """)
        stats['today_queries'] = cursor.fetchone()['count']

        return stats

    def export_to_txt(self, output_file: str = "baidu_export.txt"):
        """导出数据库到文本文件"""
        users = self.get_all_users()

        with open(output_file, 'w', encoding='utf-8') as f:
            f.write("=" * 80 + "\n")
            f.write("百度网盘用户信息导出\n")
            f.write(f"导出时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"记录数量: {len(users)}\n")
            f.write("=" * 80 + "\n\n")

            for u in users:
                f.write(f"手机号: {u['phone']}\n")
                f.write(f"  用户ID (uk): {u['uk'] or 'N/A'}\n")
                f.write(f"  用户名: {u['uname'] or 'N/A'}\n")
                f.write(f"  昵称: {u['nick_name'] or 'N/A'}\n")
                if u['remark']:
                    f.write(f"  备注: {u['remark']}\n")
                if u['secureemail']:
                    f.write(f"  邮箱: {u['secureemail']}\n")
                f.write(f"  首次查询: {u['first_query_time']}\n")
                f.write(f"  最近查询: {u['last_query_time']}\n")
                f.write(f"  查询次数: {u['query_count']}\n")
                f.write("\n")

        print(f"[+] 已导出 {len(users)} 条记录到: {output_file}")
        return len(users)

    def print_stats(self):
        """打印数据库统计信息"""
        stats = self.get_stats()
        print("\n" + "=" * 50)
        print("数据库统计信息")
        print("=" * 50)
        print(f"  手机号数量: {stats['total_phones']}")
        print(f"  用户数量: {stats['total_users']}")
        print(f"  网盘用户: {stats['wangpan_users']}")
        print(f"  已关注: {stats['following_users']}")
        print(f"  总查询次数: {stats['total_queries']}")
        print(f"  今日查询: {stats['today_queries']}")
        print(f"  最近查询: {stats['last_query_time'] or '无'}")
        print(f"  数据库大小: {stats['db_size_mb']} MB")
        print("=" * 50)

    # ========== 凭证管理 (BDUSS/STOKEN/PANPSC) ==========

    def get_pansc(self, bduss: str) -> Optional[str]:
        """
        从数据库获取 PANPSC

        Args:
            bduss: 百度 BDUSS

        Returns:
            PANPSC 值，不存在返回 None
        """
        cursor = self.conn.cursor()
        cursor.execute("SELECT pansc FROM credentials WHERE bduss = ?", (bduss,))
        row = cursor.fetchone()
        return row['pansc'] if row else None

    def save_pansc(self, bduss: str, stoken: str, pansc: str):
        """
        保存或更新 PANPSC

        Args:
            bduss: 百�� BDUSS
            stoken: 百度 STOKEN
            pansc: PANPSC 值
        """
        cursor = self.conn.cursor()
        now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')

        # 检查是否已存在
        cursor.execute("SELECT bduss FROM credentials WHERE bduss = ?", (bduss,))
        if cursor.fetchone():
            # 更新
            cursor.execute("""
                UPDATE credentials SET
                    stoken = ?,
                    pansc = ?,
                    last_update_time = ?,
                    last_success_time = ?
                WHERE bduss = ?
            """, (stoken, pansc, now, now, bduss))
        else:
            # 插入
            cursor.execute("""
                INSERT INTO credentials (bduss, stoken, pansc, last_update_time, last_success_time)
                VALUES (?, ?, ?, ?, ?)
            """, (bduss, stoken, pansc, now, now))

        self.conn.commit()

    def get_credentials_info(self, bduss: str) -> Optional[Dict]:
        """
        获取凭证信息

        Args:
            bduss: 百度 BDUSS

        Returns:
            凭证信息字典
        """
        cursor = self.conn.cursor()
        cursor.execute("""
            SELECT bduss, stoken, pansc, last_update_time, last_success_time
            FROM credentials WHERE bduss = ?
        """, (bduss,))
        row = cursor.fetchone()
        return dict(row) if row else None

    def delete_pansc(self, bduss: str):
        """
        删除 PANPSC（查询失败时调用）

        Args:
            bduss: 百度 BDUSS
        """
        cursor = self.conn.cursor()
        cursor.execute("DELETE FROM credentials WHERE bduss = ?", (bduss,))
        self.conn.commit()

    def close(self):
        """关闭数据库连接"""
        if self.conn:
            self.conn.close()

    def __enter__(self):
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        self.close()


# 便捷函数
def get_db(db_path: str = "baidu_user.db") -> BaiduUserDatabase:
    """获取数据库实例"""
    return BaiduUserDatabase(db_path)


if __name__ == "__main__":
    # 测试代码
    with get_db() as db:
        db.print_stats()
