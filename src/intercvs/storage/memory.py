from intercvs.storage import db

HISTORY_LIMIT = 30  # 每次带进 prompt 的最近消息条数（约 10 轮）


def load_history(char_id: str, limit: int = HISTORY_LIMIT) -> list[dict]:
    """按时间顺序取出最近 limit 条对话。"""
    conn = db.get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT role, content FROM messages WHERE char_id=%s ORDER BY id DESC LIMIT %s",
                (char_id, limit),
            )
            rows = cur.fetchall()
    finally:
        conn.close()
    return [{"role": role, "content": content} for role, content in reversed(rows)]


def add_message(char_id: str, role: str, content: str) -> None:
    conn = db.get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO messages (char_id, role, content) VALUES (%s, %s, %s)",
                (char_id, role, content),
            )
        conn.commit()
    finally:
        conn.close()


def clear_history(char_id: str) -> None:
    """清空该角色的对话历史，同时清掉长期记忆摘要。"""
    conn = db.get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("DELETE FROM messages WHERE char_id=%s", (char_id,))
            cur.execute("DELETE FROM memories WHERE char_id=%s", (char_id,))
        conn.commit()
    finally:
        conn.close()


def count_messages(char_id: str) -> int:
    conn = db.get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT COUNT(*) FROM messages WHERE char_id=%s", (char_id,))
            return cur.fetchone()[0]
    finally:
        conn.close()


def load_oldest(char_id: str, limit: int) -> list[dict]:
    """按时间顺序取出最早的 limit 条消息（带 id，用于压缩后删除）。"""
    conn = db.get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "SELECT id, role, content FROM messages WHERE char_id=%s ORDER BY id ASC LIMIT %s",
                (char_id, limit),
            )
            rows = cur.fetchall()
    finally:
        conn.close()
    return [{"id": mid, "role": role, "content": content} for mid, role, content in rows]


def delete_messages(ids: list[int]) -> None:
    if not ids:
        return
    conn = db.get_conn()
    try:
        with conn.cursor() as cur:
            placeholders = ",".join(["%s"] * len(ids))
            cur.execute(f"DELETE FROM messages WHERE id IN ({placeholders})", ids)
        conn.commit()
    finally:
        conn.close()


def get_summary(char_id: str) -> str:
    conn = db.get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute("SELECT summary FROM memories WHERE char_id=%s", (char_id,))
            row = cur.fetchone()
    finally:
        conn.close()
    return row[0] if row else ""


def set_summary(char_id: str, summary: str) -> None:
    conn = db.get_conn()
    try:
        with conn.cursor() as cur:
            cur.execute(
                "INSERT INTO memories (char_id, summary) VALUES (%s, %s) "
                "ON DUPLICATE KEY UPDATE summary=VALUES(summary)",
                (char_id, summary),
            )
        conn.commit()
    finally:
        conn.close()
