"""Лабораторная работа № 4, вариант 27. Домашние животные."""

import json
from getpass import getpass
from pathlib import Path

import requests
import telebot
from telebot import types

SETTINGS = Path(__file__).with_name("settings.json")

TIPS = {
    "кошка": {
        "питание": "Подбирайте корм по возрасту кошки. Каждый день меняйте воду.",
        "уход": "Ежедневно убирайте лоток и регулярно вычёсывайте шерсть.",
        "игры": "Играйте с кошкой удочкой-дразнилкой. После игры уберите её."
    },
    "собака": {
        "питание": "Учитывайте вес и активность собаки при выборе порции. "
                   "Оставляйте в миске свежую воду.",
        "уход": "После прогулки осматривайте лапы и шерсть собаки.",
        "игры": "Спрячьте любимую игрушку и предложите собаке найти её."
    }
}

menu = types.ReplyKeyboardMarkup(resize_keyboard=True)
menu.row("Кошка", "Собака")
menu.row("Питание", "Уход", "Игры")
menu.row("Фото")


def get_photo(pet):
    """Получает случайное фото питомца через API."""
    if pet == "кошка":
        url = "https://cataas.com/cat"
    else:
        response = requests.get("https://dog.ceo/api/breeds/image/random", timeout=10)
        response.raise_for_status()
        url = response.json()["message"]

    photo = requests.get(url, timeout=10)
    photo.raise_for_status()
    return photo.content


def answer(bot, message):
    chat_id = message.chat.id
    user_id = str(message.from_user.id)
    text = message.text.strip().lower()

    # Загружаем выбор каждого пользователя из файла
    try:
        pets = json.loads(SETTINGS.read_text(encoding="utf-8"))
    except FileNotFoundError:
        pets = {}

    pet = pets.get(user_id)
    if text in ("/start", "/help"):
        reply = "Выберите питомца и тему кнопками или напишите их по очереди."
        if pet:
            reply += f"\nВаш питомец — {pet}."
    elif text in TIPS:
        pets[user_id] = text
        SETTINGS.write_text(json.dumps(pets, ensure_ascii=False), encoding="utf-8")
        reply = f"Ваш питомец — {text}. Выберите тему или нажмите «Фото»."
    elif not pet:
        reply = "Сначала выберите питомца — кошка или собака."
    elif text == "фото":
        try:
            bot.send_photo(chat_id, get_photo(pet))
            return
        except (requests.RequestException, ValueError, KeyError,
                telebot.apihelper.ApiTelegramException):
            reply = "Не удалось получить фото. Попробуйте позже."
    else:
        reply = TIPS[pet].get(text, "Выберите тему на клавиатуре.")

    bot.send_message(chat_id, reply, reply_markup=menu)


def main():
    token = getpass("Вставьте токен от BotFather и нажмите Enter: ").strip()
    try:
        bot = telebot.TeleBot(token, threaded=False)
        info = bot.get_me()
    except (ValueError, telebot.apihelper.ApiException, requests.RequestException):
        print("Не удалось подключиться. Проверьте токен и интернет.")
        return

    @bot.message_handler(func=lambda message: True)
    def handle_message(message):
        try:
            answer(bot, message)
        except (OSError, json.JSONDecodeError):
            bot.send_message(message.chat.id, "Ошибка чтения или записи настроек.")

    print(f"Бот @{info.username} запущен. Для остановки нажмите Ctrl+C.")
    bot.infinity_polling(skip_pending=True)


if __name__ == "__main__":
    main()
