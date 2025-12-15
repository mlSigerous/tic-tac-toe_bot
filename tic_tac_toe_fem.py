"""
Backend logic for a Telegram tic-tac-toe mini-game aimed at a 25-40 y.o.
female audience. It keeps game state per chat, renders a friendly board,
and returns message text the bot can send back to the user.
"""

from __future__ import annotations

import random
import string
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple


EMPTY = " "
USER_MARK = "X"
BOT_MARK = "O"

EMOJI_BY_MARK = {
    EMPTY: "▫️",
    "X": "💖",
    "O": "🌸",
}

WIN_LINES: Tuple[Tuple[int, int, int], ...] = (
    (0, 1, 2),
    (3, 4, 5),
    (6, 7, 8),
    (0, 3, 6),
    (1, 4, 7),
    (2, 5, 8),
    (0, 4, 8),
    (2, 4, 6),
)


def generate_promo_code(length: int = 5) -> str:
    """Return a random promo code mixing letters and digits."""
    alphabet = string.ascii_uppercase + string.digits
    return "".join(random.choices(alphabet, k=length))


def render_board(board: List[str]) -> str:
    """
    Очень простой и «чистый» рендер: только эмодзи без рамок и палочек.
    Так в Telegram почти не плывёт верстка.
    """
    cells = [EMOJI_BY_MARK.get(mark, "▫️") for mark in board]

    row1 = " ".join(cells[0:3])
    row2 = " ".join(cells[3:6])
    row3 = " ".join(cells[6:9])

    return "\n".join([row1, row2, row3])


def check_winner(board: List[str]) -> Optional[str]:
    """Return USER_MARK, BOT_MARK, or None if no winner yet."""
    for a, b, c in WIN_LINES:
        if board[a] != EMPTY and board[a] == board[b] == board[c]:
            return board[a]
    return None


def board_full(board: List[str]) -> bool:
    return all(cell != EMPTY for cell in board)


def pick_bot_move(board: List[str], bot_mark: str, user_mark: str) -> int:
    """
    Чуть умный, но не слишком сложный бот:
    1) Если центр свободен — занимаем его.
    2) Иначе пробуем занять один из углов.
    3) В остальных случаях выбираем случайную свободную клетку.
    """
    # 1. Центр
    if board[4] == EMPTY:
        return 4

    # 2. Любой свободный угол
    corners = [i for i in (0, 2, 6, 8) if board[i] == EMPTY]
    if corners:
        return random.choice(corners)

    # 3. Любая оставшаяся клетка
    free = [idx for idx, cell in enumerate(board) if cell == EMPTY]
    return random.choice(free)


@dataclass
class GameSession:
    chat_id: int
    board: List[str] = field(default_factory=lambda: [EMPTY] * 9)
    current_turn: str = USER_MARK
    finished: bool = False
    winner: Optional[str] = None
    promo_code: Optional[str] = None
    user_mark: str = USER_MARK
    bot_mark: str = BOT_MARK

    def reset(self, starting_player: str = "user") -> None:
        self.board = [EMPTY] * 9
        if starting_player == "user":
            self.user_mark = USER_MARK
            self.bot_mark = BOT_MARK
            self.current_turn = self.user_mark
        else:
            self.user_mark = BOT_MARK
            self.bot_mark = USER_MARK
            self.current_turn = self.bot_mark
        self.finished = False
        self.winner = None
        self.promo_code = None


class TicTacToeService:
    """
    Stateful service storing sessions per chat.

    Integrate with your Telegram framework (e.g. aiogram/pyTelegramBotAPI)
    by calling:
      - start(chat_id) when user sends /start or "play"
      - player_move(chat_id, position) when user sends a cell number 1-9
    The methods return text that can be sent back as a message.
    """

    def __init__(self) -> None:
        self.sessions: Dict[int, GameSession] = {}

    def start(self, chat_id: int) -> str:
        session = self.sessions.get(chat_id) or GameSession(chat_id=chat_id)
        # Случайно выбираем, кто ходит первый: пользователь или бот.
        starting_player = random.choice(["user", "bot"])
        session.reset(starting_player=starting_player)
        self.sessions[chat_id] = session

        intro: str
        # Если первая ходит бот, делаем начальный ход за него.
        if starting_player == "bot":
            bot_idx = pick_bot_move(session.board, session.bot_mark, session.user_mark)
            session.board[bot_idx] = session.bot_mark
            session.current_turn = session.user_mark
            user_symbol = session.user_mark
            bot_symbol = session.bot_mark
            user_emoji = EMOJI_BY_MARK[session.user_mark]
            bot_emoji = EMOJI_BY_MARK[session.bot_mark]
            intro = (
                f"Сыграем в крестики-нолики! Ты играешь за {user_emoji} ({user_symbol}), "
                f"а я - за {bot_emoji} ({bot_symbol}).\n"
                "Я сделал первый ход, теперь ходи ты - выбирай любую свободную клетку."
            )
        else:
            user_symbol = session.user_mark
            bot_symbol = session.bot_mark
            user_emoji = EMOJI_BY_MARK[session.user_mark]
            bot_emoji = EMOJI_BY_MARK[session.bot_mark]
            intro = (
                f"Сыграем в крестики-нолики! Ты играешь за {user_emoji} ({user_symbol}), "
                f"а я - за {bot_emoji} ({bot_symbol}).\n"
                "Ты ходишь первой! Выбери любую свободную клетку."
            )

        return f"{intro}\n\n{render_board(session.board)}"

    def player_move(self, chat_id: int, position: int) -> str:
        session = self.sessions.get(chat_id)
        if session is None:
            return "Отправь /start, чтобы начать новую игру."

        if session.finished:
            return (
                "Игра уже закончена. Отправь /start, чтобы сыграть снова.\n\n"
                f"{render_board(session.board)}"
            )

        if session.current_turn != session.user_mark:
            return (
                "Сейчас мой ход, подожди чуть-чуть 😊\n\n"
                f"{render_board(session.board)}"
            )

        if position < 1 or position > 9:
            return "Выбери любую свободную клетку"

        idx = position - 1
        if session.board[idx] != EMPTY:
            return (
                "Эта клетка уже занята. Выбери другую.\n\n"
                f"{render_board(session.board)}"
            )

        session.board[idx] = session.user_mark
        session.current_turn = session.bot_mark

        outcome = self._evaluate(session)
        if outcome:
            return outcome

        bot_idx = pick_bot_move(session.board, session.bot_mark, session.user_mark)
        session.board[bot_idx] = session.bot_mark
        session.current_turn = session.user_mark
        return self._evaluate(session) or (
            "Твой ход!\n\n" f"{render_board(session.board)}"
        )

    def _evaluate(self, session: GameSession) -> Optional[str]:
        winner = check_winner(session.board)
        if winner:
            session.finished = True
            session.winner = winner
            if winner == session.user_mark:
                session.promo_code = generate_promo_code()
                return (
                    "Победа! 🎉 промокод выдан: "
                    f"{session.promo_code}\n\n"
                    f"{render_board(session.board)}"
                )
            return (
                "В этот раз победил я, но ты была в шаге от победы! "
                "Хочешь сыграть еще раз?\n\n"
                f"{render_board(session.board)}"
            )

        if board_full(session.board):
            session.finished = True
            return (
                "Ничья! Было очень близко. Хочешь реванш?\n\n"
                f"{render_board(session.board)}"
            )

        return None


# Example usage (to be wired into your Telegram bot handlers):
# service = TicTacToeService()
# message_text = service.start(chat_id)
# message_text = service.player_move(chat_id, user_sent_number)
