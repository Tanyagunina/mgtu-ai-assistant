# -*- coding: utf-8 -*-
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from vk_api import VkApi
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType

# Добавляем knowledge_base в путь
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "knowledge_base"))

from rag_pipeline import answer_question

load_dotenv()

VK_TOKEN = os.getenv("VK_TOKEN")
VK_GROUP_ID = int(os.getenv("VK_GROUP_ID"))

vk_session = VkApi(token=VK_TOKEN)
vk = vk_session.get_api()
longpoll = VkBotLongPoll(vk_session, VK_GROUP_ID)

print("Бот запущен, слушаю сообщения...")

for event in longpoll.listen():
    if event.type == VkBotEventType.MESSAGE_NEW:
        user_id = event.object.message["from_id"]
        text = event.object.message["text"].strip()
        if not text:
            continue

        print(f"Получено от {user_id}: {text}")

        try:
            res = answer_question(text)
            answer = res["answer"].replace("**", "")
            answer = answer[:3500]
            if res["sources"]:
                src_lines = "\n".join(f"— {s['title']}: {s['url']}" for s in res["sources"][:3])
                answer += f"\n\nИсточники:\n{src_lines}"
        except Exception as e:
            answer = f"Произошла ошибка при обработке запроса: {e}"

        vk.messages.send(
            user_id=user_id,
            message=answer,
            random_id=0
        )