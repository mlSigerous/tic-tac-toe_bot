from aiogram import Bot, Dispatcher, F
from aiogram.types import (
    Message,
    CallbackQuery,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.enums import ParseMode
from aiogram.filters import Command
from aiogram.client.default import DefaultBotProperties
import asyncio, os
from dotenv import load_dotenv

from tic_tac_toe_fem import TicTacToeService

load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN")
if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN is missing")

bot = Bot(
    BOT_TOKEN,
    default=DefaultBotProperties(parse_mode=ParseMode.HTML),
)
dp = Dispatcher()
service = TicTacToeService()


def build_board_keyboard(
    board: list[str], finished: bool = False
) -> InlineKeyboardMarkup:
    """Создаем inline-клавиатуру 3x3 под текущее состояние поля."""
    buttons_rows: list[list[InlineKeyboardButton]] = []
    for row in range(3):
        row_buttons: list[InlineKeyboardButton] = []
        for col in range(3):
            idx = row * 3 + col
            mark = board[idx]
            if mark == "X":
                text = "💖"
            elif mark == "O":
                text = "🌸"
            else:
                text = "⬜"

            # Всегда шлем индекс клетки, а проверяем занятость в обработчике
            cb_data = f"move:{idx}"
            row_buttons.append(InlineKeyboardButton(text=text, callback_data=cb_data))
        buttons_rows.append(row_buttons)

    return InlineKeyboardMarkup(inline_keyboard=buttons_rows)


@dp.message(Command("start"))
async def cmd_start(message: Message):
    text = service.start(message.chat.id)
    session = service.sessions.get(message.chat.id)
    board = session.board if session else [" "] * 9
    await message.answer(text, reply_markup=build_board_keyboard(board))


@dp.callback_query(F.data.startswith("move:"))
async def handle_move_callback(callback: CallbackQuery):
    print("MOVE callback:", callback.data)
    chat_id = callback.message.chat.id
    try:
        idx = int(callback.data.split(":", 1)[1])
    except (ValueError, AttributeError):
        await callback.answer()
        return

    session = service.sessions.get(chat_id)
    if session and session.finished:
        await callback.answer("Игра уже закончена. Нажми «Играть снова»")
        return

    if session and session.board[idx] != " ":
        await callback.message.answer(
            "Эта клетка уже занята. Выбери другую свободную клетку."
        )
        await callback.answer()
        return

    text = service.player_move(chat_id, idx + 1)
    session = service.sessions.get(chat_id)
    board = session.board if session else [" "] * 9
    finished = bool(session.finished) if session else False

    await callback.message.edit_text(
        text,
        reply_markup=build_board_keyboard(board, finished=finished),
    )
    await callback.answer()

    if finished:
        restart_kb = InlineKeyboardMarkup(
            inline_keyboard=[
                [InlineKeyboardButton(text="Играть снова 🔁", callback_data="restart")]
            ]
        )
        await callback.message.answer(
            "Игра закончена. Хочешь сыграть еще раз?",
            reply_markup=restart_kb,
        )


@dp.callback_query(F.data == "restart")
async def restart_game(callback: CallbackQuery):
    print("RESTART callback")
    chat_id = callback.message.chat.id
    text = service.start(chat_id)
    session = service.sessions.get(chat_id)
    board = session.board if session else [" "] * 9

    await callback.message.edit_text(
        text,
        reply_markup=build_board_keyboard(board),
    )
    await callback.answer()


@dp.message()
async def fallback(message: Message):
    await message.answer(
        "Нажми на кнопки под сообщением или отправь /start для новой игры."
    )


async def main():
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
