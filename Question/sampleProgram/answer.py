"""保留题目 BaseGame 接口的 ComplexGame 兼容层。"""

from __future__ import annotations

import random
from typing import Callable, Iterable, Optional

try:
    from sample import BaseGame
    from game import (
        DEFAULT_LAYOUT,
        Bishop,
        Board,
        ConsoleSink,
        Coordinate,
        GameEngine,
        GameResult,
        Knight,
        MoveEvent,
        Piece,
        Queen,
        create_layout,
    )
except ModuleNotFoundError:
    from .sample import BaseGame
    from .game import (
        DEFAULT_LAYOUT,
        Bishop,
        Board,
        ConsoleSink,
        Coordinate,
        GameEngine,
        GameResult,
        Knight,
        MoveEvent,
        Piece,
        Queen,
        create_layout,
    )


class ComplexGame(BaseGame):
    """多棋子游戏外观，保持题目提供的 BaseGame API。

    初始布局通过参数注入；题目未指定坐标时使用一枚 Knight、Bishop 和
    Queen 的默认布局。
    """

    def __init__(
        self,
        layout: Optional[Iterable[tuple[str, Coordinate | tuple[int, int]]]] = None,
        rng: Optional[random.Random] = None,
        sink: Optional[Callable[[MoveEvent], None]] = None,
    ) -> None:
        """创建游戏对象，可注入布局、随机数生成器和输出接收器。"""
        self._layout = tuple(layout if layout is not None else DEFAULT_LAYOUT)
        self._rng = rng or random.Random()
        self._sink = sink
        self.board = Board()
        self.last_result: Optional[GameResult] = None
        self._is_setup = False

    def setup(self) -> None:
        """清空棋盘，并按当前布局创建和放置所有棋子。"""
        self.board.clear()
        for piece in create_layout(self._layout):
            self.board.place(piece)
        self.last_result = None
        self._is_setup = True

    def play(self, moves: int) -> GameResult:
        """执行游戏回合并返回移动轨迹；调用前必须先完成 setup。"""
        if not self._is_setup:
            raise RuntimeError("game has not been setup")
        engine = GameEngine(self.board, self._rng, self._sink)
        self.last_result = engine.play(moves)
        return self.last_result


__all__ = [
    "Bishop", "Board", "ComplexGame", "ConsoleSink", "Coordinate",
    "GameEngine", "GameResult", "Knight", "MoveEvent", "Piece", "Queen",
]
