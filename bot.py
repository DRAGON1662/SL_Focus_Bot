import asyncio
import datetime
import json
from aiogram import Bot, Dispatcher, types
from aiogram.utils import executor
from apscheduler.schedulers.asyncio import AsyncIOScheduler

API_TOKEN = "7912359478:AAFNMeQLX4xgklNcgBEZ4zFd-yboIcyK3q8"

bot = Bot(token=API_TOKEN)
dp = Dispatcher(bot)
scheduler = AsyncIOScheduler()

# Зберігаємо дані у файлі
DATA_FILE = "data.json"

def load_data():
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except:
        return {}

def save_data(data):
    with open(DATA_FILE, "w") as f:
        json.dump(data, f, indent=2)

user_states = {}
evening_questions = [
    "Як ти оціниш свій стан (1-10)?",
    "Скільки сьогодні зробив дзвінків?",
    "Скільки провів особистих нових зустрічей?",
    "Скільки провів повторних особисто?",
    "Скільки зустрічей було в команді?",
    "Скільки нових контактів сьогодні додав?"
]

@dp.message_handler(commands=['start'])
async def start(message: types.Message):
    await message.answer("Привіт! Я твій мотиваційний бот 💪\nЯ щодня буду писати тобі зранку і ввечері.\nВечірнє опитування о 21:00, ранкове нагадування о 8:00.")

@dp.message_handler(commands=['setgoal'])
async def set_goal(message: types.Message):
    user_id = str(message.from_user.id)
    data = load_data()
    data[user_id] = data.get(user_id, {})
    data[user_id]['goal'] = message.text.replace('/setgoal ', '')
    save_data(data)
    await message.answer(f"Ціль збережено ✅: {data[user_id]['goal']}")

async def send_evening_message(user_id):
    now = datetime.datetime.now()
    data = load_data()
    data[user_id] = data.get(user_id, {})
    data[user_id]['answers'] = {}
    save_data(data)
    user_states[user_id] = {'index': 0}
    await bot.send_message(user_id, f"Хей, пора підвести підсумки цього дня ({now.strftime('%d.%m')}) 💭")
    await bot.send_message(user_id, evening_questions[0])

@dp.message_handler(lambda msg: msg.from_user.id in [int(uid) for uid in user_states.keys()])
async def handle_answers(message: types.Message):
    user_id = str(message.from_user.id)
    state = user_states[user_id]
    data = load_data()
    answers = data[user_id].get('answers', {})
    answers[evening_questions[state['index']]] = message.text
    data[user_id]['answers'] = answers
    save_data(data)

    state['index'] += 1
    if state['index'] < len(evening_questions):
        await message.answer(evening_questions[state['index']])
    else:
        user_states.pop(user_id)
        summary = f"Отож, день видався непоганий!\n\n"
        for q, a in answers.items():
            summary += f"{q} — {a}\n"
        summary += "\n💬 Який би ти сьогодні не був — завтра доклади трошки більше зусиль 💪"
        await message.answer(summary)

async def send_morning_message(user_id):
    data = load_data()
    user_data = data.get(user_id, {})
    answers = user_data.get('answers', {})
    goal = user_data.get('goal', 'Мета не задана 📝')

    msg = f"🌞 Добрий ранок, друже!\nОсь твоя ціль на цей місяць: {goal}\n\n"
    if answers:
        msg += "Дивись, що ти зробив вчора:\n"
        for q, a in answers.items():
            msg += f"{q} — {a}\n"
    else:
        msg += "Вчора ще не заповнював статистику 😅\n"

    msg += "\nВперед, Козаче, пора рухатись до цілі! 🚀"
    await bot.send_message(user_id, msg)

# Розклад повідомлень
def schedule_jobs():
    user_id = "396961963"  # заміни своїм ID (можна дізнатись через @userinfobot)
    scheduler.add_job(send_morning_message, 'cron', hour=8, minute=0, args=[user_id])
    scheduler.add_job(send_evening_message, 'cron', hour=21, minute=0, args=[user_id])
    scheduler.start()

if __name__ == "__main__":
    schedule_jobs()
    executor.start_polling(dp, skip_updates=True)
