import logging
import random
from aiogram import Bot, Dispatcher, types, F
from aiogram.filters import Command
from aiogram.types import ReplyKeyboardMarkup, KeyboardButton, InlineKeyboardMarkup, InlineKeyboardButton
import requests
from config import KINOPOISK_API_KEY

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

bot = Bot(token="8363108192:AAFLjcifc1RCtA7j_sfWg0PDCCXC8FgFre4")
dp = Dispatcher()

KINOPOISK_URL = "https://kinopoiskapiunofficial.tech/api/v2.2/films/"
KINOPOISK_STAFF_URL = "https://kinopoiskapiunofficial.tech/api/v1/staff"
HEADERS = {
    "X-API-KEY": KINOPOISK_API_KEY,
    "Content-Type": "application/json"
}

user_data = {}


def get_main_keyboard():
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text="🎲 Случайный фильм"), KeyboardButton(text="🏆 Топ 250")],
            [KeyboardButton(text="🔍 Поиск фильма"), KeyboardButton(text="💯 Топ 100")],
            [KeyboardButton(text="📅 Премьеры"), KeyboardButton(text="🎭 По актеру")],
            [KeyboardButton(text="🎥 Киноновости")]
        ],
        resize_keyboard=True
    )


def get_pagination_keyboard(current_page, total_pages):
    buttons = []
    if current_page > 1:
        buttons.append(InlineKeyboardButton(text="⬅️ Назад", callback_data=f"page_{current_page - 1}"))
    if current_page < total_pages:
        buttons.append(InlineKeyboardButton(text="Вперед ➡️", callback_data=f"page_{current_page + 1}"))
    return InlineKeyboardMarkup(inline_keyboard=[buttons])


async def get_movie_details(film_id):
    try:
        film_url = f"{KINOPOISK_URL}{film_id}"
        film_response = requests.get(film_url, headers=HEADERS)

        if film_response.status_code != 200:
            return None

        film_data = film_response.json()

        details = {
            'videos': await get_movie_videos(film_id),
            'staff': await get_movie_staff(film_id),
            'facts': await get_movie_facts(film_id),
            'box_office': await get_movie_box_office(film_id),
            'similars': await get_similar_movies(film_id)
        }

        return {**film_data, **details}
    except Exception as e:
        logger.error(f"Ошибка при получении деталей фильма: {e}")
        return None


async def get_movie_videos(film_id):
    try:
        url = f"{KINOPOISK_URL}{film_id}/videos"
        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            return response.json().get("items", [])
    except Exception as e:
        logger.error(f"Ошибка при получении видео: {e}")
    return []


async def get_movie_staff(film_id):
    try:
        url = f"{KINOPOISK_STAFF_URL}?filmId={film_id}"
        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            return response.json()
    except Exception as e:
        logger.error(f"Ошибка при получении актеров: {e}")
    return []


async def get_movie_facts(film_id):
    try:
        url = f"{KINOPOISK_URL}{film_id}/facts"
        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            return response.json().get("items", [])
    except Exception as e:
        logger.error(f"Ошибка при получении фактов: {e}")
    return []


async def get_movie_box_office(film_id):
    try:
        url = f"{KINOPOISK_URL}{film_id}/box_office"
        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            return response.json().get("items", [])
    except Exception as e:
        logger.error(f"Ошибка при получении бюджета: {e}")
    return []


async def get_similar_movies(film_id):
    try:
        url = f"{KINOPOISK_URL}{film_id}/similars"
        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            return response.json().get("items", [])
    except Exception as e:
        logger.error(f"Ошибка при получении похожих фильмов: {e}")
    return []


async def send_movie_info(message: types.Message, movie: dict):
    try:
        name = movie.get('nameRu') or movie.get('nameEn') or 'Без названия'
        year = movie.get('year', 'неизвестен')
        rating_kp = movie.get('ratingKinopoisk', 'нет')
        rating_imdb = movie.get('ratingImdb', 'нет')
        description = (movie.get('description', 'нет описания')[:300] +
                       ('...' if len(movie.get('description', '')) > 300 else ''))

        text = (
            f"🎬 <b>{name}</b>\n"
            f"📅 Год: {year}\n"
            f"⭐ Кинопоиск: {rating_kp}\n"
            f"⭐ IMDb: {rating_imdb}\n"
            f"📖 Описание: {description}"
        )
        videos = movie.get('videos', [])
        if videos:
            text += "\n\n🎥 Видео:"
            for video in videos[:3]:
                text += f"\n- {video.get('name')}: {video.get('url')}"

        staff = movie.get('staff', [])
        if staff:
            actors = [p for p in staff if p.get('professionKey') == 'ACTOR'][:5]
            if actors:
                text += "\n\n🎭 В ролях: " + ", ".join([a.get('nameRu') or a.get('nameEn') for a in actors])

        box_office = movie.get('box_office', [])
        if box_office:
            budget = next((item for item in box_office if item['type'] == 'BUDGET'), None)
            if budget:
                text += f"\n\n💰 Бюджет: {budget.get('amount')} {budget.get('symbol')}"

        poster_url = movie.get('posterUrlPreview') or movie.get('posterUrl')
        if poster_url:
            try:
                await message.answer_photo(
                    photo=poster_url,
                    caption=text,
                    parse_mode="HTML"
                )
                return
            except Exception as e:
                logger.warning(f"Не удалось отправить постер: {e}")

        await message.answer(text, parse_mode="HTML")
    except Exception as e:
        logger.error(f"Ошибка при отправке информации о фильме: {e}")
        await message.answer(f"🎬 {name}\n📅 {year}\n⭐ {rating_kp} (КП) | {rating_imdb} (IMDb)")


@dp.message(Command("start"))
async def start(message: types.Message):
    await message.answer(
        "🍿 <b>Кино-бот</b>\n\nЯ помогу найти лучшие фильмы!\nВыберите действие:",
        reply_markup=get_main_keyboard(),
        parse_mode="HTML"
    )


@dp.message(F.text == "🎲 Случайный фильм")
async def random_movie(message: types.Message):
    try:
        url = f"{KINOPOISK_URL}top?type=TOP_250_BEST_FILMS"
        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            movies = response.json().get("films", [])
            if movies:
                movie = random.choice(movies)
                movie_details = await get_movie_details(movie['filmId'])
                if movie_details:
                    await send_movie_info(message, movie_details)
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await message.answer("Произошла ошибка")


@dp.message(F.text == "🏆 Топ 250")
async def top250(message: types.Message):
    try:
        url = f"{KINOPOISK_URL}top?type=TOP_250_BEST_FILMS&page=1"
        response = requests.get(url, headers=HEADERS)

        if response.status_code == 200:
            movies = response.json().get("films", [])
            if movies:
                user_data[message.from_user.id] = {
                    "current_page": 1,
                    "movies": movies,
                    "type": "top250",
                    "total_pages": len(movies) // 5 + (1 if len(movies) % 5 else 0)
                }

                for movie in movies[:5]:
                    movie_details = await get_movie_details(movie['filmId'])
                    if movie_details:
                        await send_movie_info(message, movie_details)

                await message.answer(
                    f"Топ 250 фильмов\nСтраница 1/{user_data[message.from_user.id]['total_pages']}",
                    reply_markup=get_pagination_keyboard(1, user_data[message.from_user.id]['total_pages'])
                )
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await message.answer("Произошла ошибка")


@dp.message(F.text == "💯 Топ 100")
async def top100(message: types.Message):
    try:
        url = f"{KINOPOISK_URL}top?type=TOP_100_POPULAR_FILMS&page=1"
        response = requests.get(url, headers=HEADERS)

        if response.status_code == 200:
            movies = response.json().get("films", [])
            if movies:
                user_data[message.from_user.id] = {
                    "current_page": 1,
                    "movies": movies,
                    "type": "top100",
                    "total_pages": len(movies) // 5 + (1 if len(movies) % 5 else 0)
                }

                for movie in movies[:5]:
                    movie_details = await get_movie_details(movie['filmId'])
                    if movie_details:
                        await send_movie_info(message, movie_details)

                await message.answer(
                    f"Топ 100 популярных фильмов\nСтраница 1/{user_data[message.from_user.id]['total_pages']}",
                    reply_markup=get_pagination_keyboard(1, user_data[message.from_user.id]['total_pages'])
                )
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await message.answer("Произошла ошибка")


@dp.message(F.text == "📅 Премьеры")
async def premieres(message: types.Message):
    try:
        url = f"{KINOPOISK_URL}premieres?year=2024&month=JANUARY"
        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            movies = response.json().get("items", [])
            if movies:
                for movie in movies[:5]:
                    movie_details = await get_movie_details(movie['kinopoiskId'])
                    if movie_details:
                        await send_movie_info(message, movie_details)
            else:
                await message.answer("Премьеры не найдены")
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await message.answer("Произошла ошибка")


@dp.message(F.text == "🎭 По актеру")
async def ask_actor(message: types.Message):
    await message.answer("Введите имя актера или режиссера:")


@dp.message(F.text == "🎥 Киноновости")
async def cinema_news(message: types.Message):
    try:
        url = "https://kinopoiskapiunofficial.tech/api/v1/media_posts"
        response = requests.get(url, headers=HEADERS)
        if response.status_code == 200:
            news_items = response.json().get("items", [])[:3]
            if news_items:
                for news in news_items:
                    text = f"📰 <b>{news.get('title')}</b>\n\n{news.get('description')}"
                    if news.get('imageUrl'):
                        try:
                            await message.answer_photo(
                                photo=news.get('imageUrl'),
                                caption=text,
                                parse_mode="HTML"
                            )
                        except:
                            await message.answer(text, parse_mode="HTML")
                    else:
                        await message.answer(text, parse_mode="HTML")
            else:
                await message.answer("Новости не найдены")
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await message.answer("Произошла ошибка")


@dp.message()
async def search_movie(message: types.Message):
    try:
        if message.text in ["🎲 Случайный фильм", "🏆 Топ 250", "💯 Топ 100",
                            "🔍 Поиск фильма", "📅 Премьеры", "🎭 По актеру", "🎥 Киноновости"]:
            return

        if user_data.get(message.from_user.id, {}).get('search_type') == 'actor':
            url = f"https://kinopoiskapiunofficial.tech/api/v1/persons?name={message.text}"
            response = requests.get(url, headers=HEADERS)

            if response.status_code == 200:
                persons = response.json()
                if persons:
                    person = persons[0]
                    staff_url = f"{KINOPOISK_STAFF_URL}?filmId={person['kinopoiskId']}"
                    staff_response = requests.get(staff_url, headers=HEADERS)

                    if staff_response.status_code == 200:
                        films = staff_response.json()
                        if films:
                            for film in films[:3]:
                                movie_details = await get_movie_details(film['filmId'])
                                if movie_details:
                                    await send_movie_info(message, movie_details)
                        else:
                            await message.answer(f"Фильмы с участием {message.text} не найдены")
                else:
                    await message.answer(f"Актер {message.text} не найден")

            if message.from_user.id in user_data:
                user_data[message.from_user.id]['search_type'] = None
            return

        search_url = f"https://kinopoiskapiunofficial.tech/api/v2.1/films/search-by-keyword?keyword={message.text}"
        response = requests.get(search_url, headers=HEADERS)

        if response.status_code == 200:
            films = response.json().get("films", [])
            if films:
                for film in films[:3]:
                    if film.get("filmId"):
                        movie_details = await get_movie_details(film['filmId'])
                        if movie_details:
                            await send_movie_info(message, movie_details)
            else:
                await message.answer("Фильмы не найдены")
    except Exception as e:
        logger.error(f"Ошибка: {e}")
        await message.answer("Произошла ошибка")


@dp.callback_query(F.data.startswith("page_"))
async def handle_pagination(callback: types.CallbackQuery):
    try:
        page = int(callback.data.split("_")[1])
        user_id = callback.from_user.id

        if user_id not in user_data:
            await callback.answer("Сессия истекла, начните заново")
            return

        movies = user_data[user_id]["movies"]
        total_pages = user_data[user_id]["total_pages"]

        if page < 1 or page > total_pages:
            await callback.answer("Неверная страница")
            return

        user_data[user_id]["current_page"] = page
        await callback.message.delete()

        start_index = (page - 1) * 5
        end_index = page * 5

        for movie in movies[start_index:end_index]:
            movie_details = await get_movie_details(movie['filmId'])
            if movie_details:
                await send_movie_info(callback.message, movie_details)

        title = "Топ 250 фильмов" if user_data[user_id]["type"] == "top250" else "Топ 100 популярных фильмов"
        await callback.message.answer(
            f"{title}\nСтраница {page}/{total_pages}",
            reply_markup=get_pagination_keyboard(page, total_pages)
        )
        await callback.answer()
    except Exception as e:
        logger.error(f"Ошибка пагинации: {e}")
        await callback.answer("Произошла ошибка")


if __name__ == "__main__":
    import asyncio

    asyncio.run(dp.start_polling(bot))
