"""
多棋子随机棋盘游戏的领域模型与游戏引擎。
第三方 chessLib 由 Knight 适配器调用。
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Callable, Iterable, Optional, Sequence
import random

from chessLib.move import KnightMove
from chessLib.position import Position


@dataclass(frozen=True, order=True)
class Coordinate:
    """使用 1-based 坐标的不可变、可哈希坐标值对象。"""

    x: int
    y: int

    def to_position(self) -> Position:
        """将领域坐标转换为 ChessLib 需要的 Position 对象。"""
        return Position(self.x, self.y)

    def to_string(self) -> str:
        """返回用于日志和控制台输出的 ``x,y`` 字符串。"""
        return f"{self.x},{self.y}"


class Piece:
    """棋子基类。

    子类只生成符合自身几何规则的候选坐标；边界检查、占用检查和移动
    合法性由 Board 统一处理，避免棋子类和棋盘状态强耦合。
    """

    name = "Piece"

    def __init__(self, position: Coordinate):
        """创建棋子并保存其初始坐标。"""
        self._position = _as_coordinate(position)

    @property
    def position(self) -> Coordinate:
        """返回棋子当前坐标。"""
        return self._position

    def _set_position(self, position: Coordinate) -> None:
        """由 Board 在完成合法移动后更新棋子坐标。"""
        self._position = _as_coordinate(position)

    def candidate_positions(self) -> list[Coordinate]:
        """返回棋子按几何规则可能到达的坐标，由子类实现。"""
        raise NotImplementedError

    def __repr__(self) -> str:
        """返回便于调试的棋子描述。"""
        return f"{self.name}({self.position.to_string()})"


class Knight(Piece):
    """Knight 适配器；移动规则委托给未修改的 ChessLib。"""

    name = "Knight"

    def __init__(self, position: Coordinate, movement: Optional[KnightMove] = None):
        """创建 Knight，可选注入 ChessLib 移动对象以便测试替换。"""
        super().__init__(position)
        self._movement = movement or KnightMove()

    def candidate_positions(self) -> list[Coordinate]:
        """调用 ChessLib 生成 Knight 候选位置并转换为 Coordinate。"""
        library_positions = self._movement.valid_moves(self.position.to_position())
        return [Coordinate(p.x, p.y) for p in library_positions]


class RayPiece(Piece):
    """沿一个或多个直线方向移动的棋子基类。"""

    directions: Sequence[tuple[int, int]] = ()

    def candidate_positions(self) -> list[Coordinate]:
        """沿每个方向生成射线候选点；越界点稍后由 Board 过滤。"""
        result: list[Coordinate] = []
        for dx, dy in self.directions:
            for distance in range(1, Board.SIZE + 1):
                result.append(
                    Coordinate(
                        self.position.x + dx * distance,
                        self.position.y + dy * distance,
                    )
                )
        return result


class Bishop(RayPiece):
    """只能沿四条对角线方向移动的棋子。"""

    name = "Bishop"
    directions = ((1, 1), (1, -1), (-1, 1), (-1, -1))


class Queen(RayPiece):
    """可以沿横、竖和四条对角线移动的棋子。"""

    name = "Queen"
    directions = (
        (1, 0), (-1, 0), (0, 1), (0, -1),
        (1, 1), (1, -1), (-1, 1), (-1, -1),
    )


def _as_coordinate(value: Coordinate | Position | tuple[int, int]) -> Coordinate:
    """把外部坐标输入统一转换成不可变的 Coordinate。

    支持领域坐标、ChessLib Position 和 ``(x, y)`` 元组，便于 Board 和
    工厂函数对外提供简洁接口。
    """
    if isinstance(value, Coordinate):
        return value
    if isinstance(value, Position):
        return Coordinate(value.x, value.y)
    if isinstance(value, tuple) and len(value) == 2:
        return Coordinate(value[0], value[1])
    raise TypeError("position must be Coordinate, Position, or (x, y)")


class Board:
    """8x8 棋盘，集中维护棋子位置和单位置单棋子不变量。"""

    SIZE = 8

    def __init__(self) -> None:
        """创建空棋盘。"""
        self._pieces_by_position: dict[tuple[int, int], Piece] = {}
        self._pieces: list[Piece] = []

    @staticmethod
    def _key(position: Coordinate | Position | tuple[int, int]) -> tuple[int, int]:
        """将任意支持的坐标表示转换为字典索引元组。"""
        coordinate = _as_coordinate(position)
        return coordinate.x, coordinate.y

    def is_inside(self, position: Coordinate | Position | tuple[int, int]) -> bool:
        """判断坐标是否位于 1..8 的棋盘边界内。"""
        x, y = self._key(position)
        return 1 <= x <= self.SIZE and 1 <= y <= self.SIZE

    def is_occupied(self, position: Coordinate | Position | tuple[int, int]) -> bool:
        """判断坐标当前是否已有棋子。"""
        return self._key(position) in self._pieces_by_position

    def pieces(self) -> tuple[Piece, ...]:
        """以只读元组返回棋盘上的棋子快照。"""
        return tuple(self._pieces)

    def piece_at(self, position: Coordinate | Position | tuple[int, int]) -> Optional[Piece]:
        """返回指定位置的棋子；空位返回 None。"""
        return self._pieces_by_position.get(self._key(position))

    def clear(self) -> None:
        """清空棋盘，供重新 setup 时使用。"""
        self._pieces_by_position.clear()
        self._pieces.clear()

    def place(self, piece: Piece, position: Coordinate | Position | tuple[int, int] | None = None) -> None:
        """将棋子放入棋盘并检查边界、重复位置和重复归属。"""
        target = _as_coordinate(position if position is not None else piece.position)
        self._validate_inside(target)
        key = self._key(target)
        if key in self._pieces_by_position:
            raise ValueError(f"position {target.to_string()} is already occupied")
        if piece in self._pieces:
            raise ValueError("piece is already on this board")
        piece._set_position(target)
        self._pieces_by_position[key] = piece
        self._pieces.append(piece)

    def legal_destinations(self, piece: Piece) -> list[Coordinate]:
        """返回棋子当前所有合法目标。

        候选点需要满足：位于棋盘内、不是原位置、不是重复点且目标未被
        占用。中间路径是否有棋子不影响结果，因为本题允许棋子跳过占用点。
        """
        self._assert_member(piece)
        current_key = self._key(piece.position)
        result: list[Coordinate] = []
        seen: set[tuple[int, int]] = set()
        for candidate in piece.candidate_positions():
            if not self.is_inside(candidate):
                continue
            key = self._key(candidate)
            if key == current_key or key in seen or key in self._pieces_by_position:
                continue
            seen.add(key)
            result.append(candidate)
        return result

    def move(self, piece: Piece, destination: Coordinate | Position | tuple[int, int]) -> None:
        """验证并原子执行一次棋子移动。"""
        self._assert_member(piece)
        target = _as_coordinate(destination)
        self._validate_inside(target)
        old_key = self._key(piece.position)
        new_key = self._key(target)
        occupant = self._pieces_by_position.get(new_key)
        if occupant is not None and occupant is not piece:
            raise ValueError(f"position {target.to_string()} is already occupied")
        if new_key == old_key:
            raise ValueError("destination must differ from current position")
        if target not in self.legal_destinations(piece):
            raise ValueError(f"{target.to_string()} is not a legal destination")
        del self._pieces_by_position[old_key]
        piece._set_position(target)
        self._pieces_by_position[new_key] = piece

    def _validate_inside(self, position: Coordinate) -> None:
        """校验坐标边界，越界时抛出统一的 ValueError。"""
        if not self.is_inside(position):
            raise ValueError(f"position {position.to_string()} is outside the 8x8 board")

    def _assert_member(self, piece: Piece) -> None:
        """确认棋子属于当前棋盘且索引位置未被破坏。"""
        if piece not in self._pieces or self._pieces_by_position.get(self._key(piece.position)) is not piece:
            raise ValueError("piece does not belong to this board")


@dataclass(frozen=True)
class MoveEvent:
    """一次移动的不可变事件记录。"""

    turn: int
    piece_name: str
    source: Coordinate
    destination: Coordinate


@dataclass(frozen=True)
class GameResult:
    """游戏运行结果，包含移动事件和停止原因。"""

    events: tuple[MoveEvent, ...]
    stopped_reason: str


class GameEngine:
    """对 Board 执行随机回合的应用服务。"""

    def __init__(self, board: Board, rng: Optional[random.Random] = None,
                 sink: Optional[Callable[[MoveEvent], None]] = None):
        """创建引擎，可注入随机数生成器和移动事件接收器。"""
        self.board = board
        self.rng = rng or random.Random()
        self.sink = sink

    def play(self, moves: int) -> GameResult:
        """最多执行指定回合数，并在无合法移动时提前结束。"""
        if not isinstance(moves, int):
            raise TypeError("moves must be an integer")
        if moves < 0:
            raise ValueError("moves cannot be negative")

        events: list[MoveEvent] = []
        reason = "requested_moves_completed"
        for turn in range(1, moves + 1):
            movable: list[tuple[Piece, list[Coordinate]]] = []
            for piece in self.board.pieces():
                destinations = self.board.legal_destinations(piece)
                if destinations:
                    movable.append((piece, destinations))
            if not movable:
                reason = "no_legal_moves"
                break

            piece, destinations = self.rng.choice(movable)
            destination = self.rng.choice(destinations)
            source = piece.position
            self.board.move(piece, destination)
            event = MoveEvent(turn, piece.name, source, destination)
            events.append(event)
            if self.sink is not None:
                self.sink(event)

        return GameResult(tuple(events), reason)


# 题目未规定固定布局，因此提供一套可被构造函数覆盖的默认布局。
DEFAULT_LAYOUT = (
    ("Knight", (2, 2)),
    ("Bishop", (4, 4)),
    ("Queen", (7, 7)),
)


def create_piece(name: str, position: Coordinate | tuple[int, int]) -> Piece:
    """根据名称创建具体棋子，并拒绝未支持的类型。"""
    types = {"Knight": Knight, "Bishop": Bishop, "Queen": Queen}
    try:
        piece_type = types[name]
    except KeyError as exc:
        raise ValueError(f"unsupported piece type: {name}") from exc
    return piece_type(_as_coordinate(position))


def create_layout(layout: Iterable[tuple[str, Coordinate | tuple[int, int]]] = DEFAULT_LAYOUT) -> list[Piece]:
    """将布局配置转换为尚未放入棋盘的棋子对象列表。"""
    return [create_piece(name, position) for name, position in layout]


class ConsoleSink:
    """将移动事件转换为控制台文本的展示适配器。"""

    def __call__(self, event: MoveEvent) -> None:
        """打印一条 ``回合: 棋子 起点 -> 终点`` 移动记录。"""
        print(f"{event.turn}: {event.piece_name} {event.source.to_string()} -> {event.destination.to_string()}")
