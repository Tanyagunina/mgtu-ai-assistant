# -*- coding: utf-8 -*-
import os
import sys
import socket
from pathlib import Path

from dotenv import load_dotenv
from vk_api import VkApi
from vk_api.bot_longpoll import VkBotLongPoll, VkBotEventType

# === ЗАЩИТА ОТ ДВОЙНОГО ЗАПУСКА ===
_LOCK = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
try:
    _LOCK.bind(("127.0.0.1", 28517))
    _LOCK.listen(1)
except OSError:
    print("❌ Бот уже запущен в другом окне! Закройте старые процессы python.")
    sys.exit(1)
# ==================================

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "knowledge_base"))

from rag_pipeline import answer_question

load_dotenv()

VK_TOKEN = os.getenv("VK_TOKEN")
VK_GROUP_ID = int(os.getenv("VK_GROUP_ID"))

vk_session = VkApi(token=VK_TOKEN)
vk = vk_session.get_api()
longpoll = VkBotLongPoll(vk_session, VK_GROUP_ID)

GREETINGS = {"начать", "start", "привет", "здравствуйте", "хай", "hello", "hi"}
WELCOME = (
    "Привет! 👋 Я — СтудГид, ИИ-ассистент МГТУ им. Г. И. Носова.\n\n"
    "Задай мне вопрос об обучении, расписании, стипендиях "
    "или студенческой жизни."
)
NO_INFO = (
    "В найденных материалах нет достаточной информации, чтобы надёжно "
    "ответить на этот вопрос. Попробуйте уточнить вопрос или обратитесь "
    "к соответствующему подразделению университета."
)

processed = set()

print("Бот запущен, слушаю сообщения...")

for event in longpoll.listen():
    if event.type == VkBotEventType.MESSAGE_NEW:
        msg = event.object.message
        msg_id = msg.get("conversation_message_id")
        user_id = msg.get("from_id")
        text = (msg.get("text") or "").strip()

        if not text or user_id < 0:
            continue
        if msg_id in processed:
            continue
        processed.add(msg_id)

        print(f"Получено от {user_id}: {text}")

        if text.lower().rstrip("!.,?") in GREETINGS:
            answer = WELCOME
        else:
            try:
                res = answer_question(text)
                answer = res["answer"].replace("**", "")[:3500]
                a = answer.lower()
                if any(m in a for m in ["нет информации", "не знаю",
                                         "к сожалению", "не могу найти"]):
                    answer = NO_INFO
                if res.get("sources"):
                    src = "\n".join(
                        f"— {s['title']}: {s['url']}"
                        for s in res["sources"][:3]
                    )
                    answer += f"\n\nИсточники:\n{src}"
            except Exception as e:
                answer = f"Произошла ошибка при обработке запроса: {e}"

        vk.messages.send(user_id=user_id, message=answer, random_id=0)