# 使得.env文件生效
from dotenv import load_dotenv
load_dotenv()
from intercvs.services import llm, characters

character = characters.load_characters()["xiaowang"]

history = []  # 每项是 {"role": "user"/"assistant", "content": "..."}

print("开始聊天吧（输入 exit 退出）")
while True:
    user_text = input("你：").strip()
    if user_text.lower() == "exit":
        break
    if not user_text:
        continue

    history.append({"role": "user", "content": user_text})
    reply = "".join(llm.chat(history, character["system_prompt"]))
    history.append({"role": "assistant", "content": reply})
    print(f"{character['name']}：{reply}")
