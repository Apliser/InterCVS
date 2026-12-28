import os
import pymysql
from dotenv import load_dotenv

load_dotenv()

DB_CONFIG = {
    "host": os.environ.get("MYSQL_HOST", "127.0.0.1"),
    "port": int(os.environ.get("MYSQL_PORT", "3306")),
    "user": os.environ.get("MYSQL_USER", "root"),
    "password": os.environ.get("MYSQL_PASSWORD", ""),
    "charset": "utf8mb4",
}


def get_conn():
    """返回连接到 intercvs 库的 pymysql 连接。"""
    return pymysql.connect(database=os.environ.get("MYSQL_DB", "intercvs"), **DB_CONFIG)


def init_db() -> None:
    """确保数据库和数据表存在（不存在就创建）。"""
    db_name = os.environ.get("MYSQL_DB", "intercvs")
    conn = pymysql.connect(**DB_CONFIG)
    try:
        with conn.cursor() as cur:
            try:
                cur.execute(f"CREATE DATABASE IF NOT EXISTS `{db_name}` CHARACTER SET utf8mb4")
            except pymysql.err.OperationalError as e:
                # 账号没有建库权限（如容器里由 MySQL 预先建好库）时，库存在就继续
                if e.args[0] != 1044:
                    raise
            cur.execute(f"USE `{db_name}`")
            cur.execute("""
                CREATE TABLE IF NOT EXISTS characters (
                    id VARCHAR(50) PRIMARY KEY,
                    name VARCHAR(50) NOT NULL
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS messages (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY,
                    char_id VARCHAR(50) NOT NULL,
                    role ENUM('user', 'assistant') NOT NULL,
                    content TEXT NOT NULL,
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    INDEX idx_char (char_id, id)
                )
            """)
            cur.execute("""
                CREATE TABLE IF NOT EXISTS memories (
                    char_id VARCHAR(50) PRIMARY KEY,
                    summary TEXT NOT NULL,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP
                )
            """)
        conn.commit()
    finally:
        conn.close()


def sync_characters(characters: dict) -> None:
    """把角色配置同步进 characters 表，并确保 messages.char_id 有外键约束。"""
    conn = get_conn()
    try:
        with conn.cursor() as cur:
            for cid, char in characters.items():
                cur.execute(
                    "INSERT INTO characters (id, name) VALUES (%s, %s) "
                    "ON DUPLICATE KEY UPDATE name=VALUES(name)",
                    (cid, char["name"]),
                )
            # 兼容旧数据：messages 里出现但配置表没有的历史 char_id 先补录，避免加外键失败
            cur.execute("SELECT DISTINCT char_id FROM messages")
            for (cid,) in cur.fetchall():
                cur.execute(
                    "INSERT IGNORE INTO characters (id, name) VALUES (%s, %s)",
                    (cid, cid),
                )
            cur.execute(
                "SELECT COUNT(*) FROM information_schema.TABLE_CONSTRAINTS "
                "WHERE TABLE_SCHEMA = DATABASE() AND TABLE_NAME = 'messages' "
                "AND CONSTRAINT_NAME = 'fk_messages_char'"
            )
            if cur.fetchone()[0] == 0:
                cur.execute(
                    "ALTER TABLE messages ADD CONSTRAINT fk_messages_char "
                    "FOREIGN KEY (char_id) REFERENCES characters(id) ON DELETE CASCADE"
                )
        conn.commit()
    finally:
        conn.close()


init_db()
