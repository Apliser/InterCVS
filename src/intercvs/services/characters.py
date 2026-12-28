import json
from pathlib import Path

DATA_FILE = Path(__file__).parents[1] / "data" / "characters.json"


def load_characters() -> dict:
    """读取角色配置，返回 {角色id: 角色配置}；角色 id 必须存在且唯一。"""
    with open(DATA_FILE, encoding="utf-8") as f:
        data = json.load(f)

    result = {}
    for char in data["characters"]:
        cid = char.get("id")
        if not cid:
            raise ValueError(f"角色缺少 id: {char}")
        if cid in result:
            raise ValueError(f"角色 id 重复: {cid}")
        result[cid] = char
    return result
