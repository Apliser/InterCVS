import json
import os
import time
import urllib.request

MINIMAX_URL = "https://api.minimax.cn/v1/t2a_v2"
VOICE_ID = "female-shaonv-jingpin"  # 定义语音模型


# 不同情绪下语速的小幅调整
EMOTION_SPEED = {
    "happy": 1.05,
    "surprised": 1.08,
    "angry": 1.05,
    "sad": 0.92,
    "fearful": 0.95,
    "disgusted": 0.97,
    "calm": 0.97,
}


def synthesize(text: str, voice_id: str = VOICE_ID, emotion: str | None = None) -> bytes:
    """把文字合成为 mp3 音频字节。"""
    voice_setting = {
        "voice_id": voice_id,
        "speed": 1.0,
        "vol": 1.0,
        "pitch": 0,
    }
    if emotion:
        voice_setting["emotion"] = emotion
        voice_setting["speed"] = EMOTION_SPEED.get(emotion, 1.0)

    payload = {
        "model": "speech-2.6-turbo",
        "text": text,
        "stream": False,
        "output_format": "hex",
        "voice_setting": voice_setting,
        "audio_setting": {
            "sample_rate": 32000,
            "bitrate": 128000,
            "format": "mp3",
            "channel": 2,
        },
    }
    req = urllib.request.Request(
        MINIMAX_URL,
        data=json.dumps(payload).encode("utf-8"),
        headers={
            "Authorization": f"Bearer {os.environ['MINIMAX_API_KEY']}",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    # 网络偶发断连/SSL 握手失败时自动重试最多 3 次
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                result = json.loads(resp.read())
            break
        except OSError:
            if attempt == 2:
                raise
            time.sleep(0.5 * (attempt + 1))

    base = result.get("base_resp", {})
    if base.get("status_code") != 0:
        raise RuntimeError(f"MiniMax TTS 失败: {base}")

    audio_hex = (result.get("data") or {}).get("audio")
    if not audio_hex:
        raise RuntimeError(f"MiniMax 未返回音频: {result}")
    return bytes.fromhex(audio_hex)