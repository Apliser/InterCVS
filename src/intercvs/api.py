from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response, StreamingResponse
from pydantic import BaseModel
from intercvs.services import llm, tts, emotion, characters as chars
from intercvs.storage import db, memory


app = FastAPI()

character_list = chars.load_characters()
db.sync_characters(character_list)
current_char_id = "xiaowang"


class ChatRequest(BaseModel):
    char_id: str
    text: str


class SpeakRequest(BaseModel):
    char_id: str
    text: str


class ResetRequest(BaseModel):
    char_id: str


def get_char(char_id: str) -> dict:
    if char_id not in character_list:
        raise HTTPException(status_code=404, detail="角色不存在")
    return character_list[char_id]


def compact_history(char_id: str) -> None:
    """消息数超过 HISTORY_LIMIT 时，把最早的多余消息压缩进长期记忆摘要。"""
    total = memory.count_messages(char_id)
    if total <= memory.HISTORY_LIMIT:
        return
    old = memory.load_oldest(char_id, total - memory.HISTORY_LIMIT)
    summary = llm.summarize(memory.get_summary(char_id), old)
    memory.set_summary(char_id, summary)
    memory.delete_messages([m["id"] for m in old])


# 首页
@app.get("/")
def index():
    html = Path(__file__).parent / "static" / "index.html"
    return FileResponse(html)


# 角色列表
@app.get("/characters")
def list_characters():
    return {
        "current": current_char_id,
        "characters": [
            {
                "id": cid,
                "name": c["name"],
                "persona": c.get("persona", ""),
                "system_prompt": c["system_prompt"],
            }
            for cid, c in character_list.items()
        ],
    }


# 切换角色（更新服务端默认角色）
@app.post("/character/{char_id}")
def switch_character(char_id: str):
    global current_char_id
    get_char(char_id)
    current_char_id = char_id
    return {"ok": True, "id": char_id}


# 指定角色的对话历史
@app.get("/history")
def get_history(char_id: str):
    get_char(char_id)
    return memory.load_history(char_id)


# 聊天接口
@app.post("/chat")
def chat(req: ChatRequest):
    char_id = req.char_id
    char = get_char(char_id)
    memory.add_message(char_id, "user", req.text)
    history = memory.load_history(char_id)

    system_prompt = char["system_prompt"]
    summary = memory.get_summary(char_id)
    if summary:
        system_prompt += f"\n以下是你和用户之前聊天的记忆摘要，回答时自然地记得这些事：\n{summary}"

    def generate():
        parts = []
        for piece in llm.chat(history, system_prompt):
            parts.append(piece)
            yield piece
        # 流结束后，把完整回复记到本次请求的角色名下
        memory.add_message(char_id, "assistant", "".join(parts))
        try:
            compact_history(char_id)
        except Exception as e:
            print(f"压缩记忆失败（{char_id}）: {e}")

    return StreamingResponse(generate(), media_type="text/plain")


# 重置接口
@app.post("/reset")
def reset(req: ResetRequest):
    get_char(req.char_id)
    memory.clear_history(req.char_id)
    return {"ok": True}


# 语音接口
@app.post("/speak")
def speak(req: SpeakRequest):
    char = get_char(req.char_id)
    emo = emotion.detect_emotion(req.text)
    audio = tts.synthesize(req.text, char["voice_id"], emo)
    return Response(content=audio, media_type="audio/mpeg")
