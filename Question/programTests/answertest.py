import random
import unittest

from chessLib.position import Position
from sampleProgram.game import Bishop, Board, Coordinate, Knight, Queen
from sampleProgram.answer import ComplexGame


class BoardAndPieceTests(unittest.TestCase):
    def test_bishop_center_and_corner_counts(self):
        """验证 Bishop 在中心和角落的对角线候选数量。"""
        center = Bishop(Coordinate(4, 4))
        corner = Bishop(Coordinate(1, 1))
        board = Board()
        board.place(center)
        self.assertEqual(13, len(board.legal_destinations(center)))
        board.clear()
        board.place(corner)
        self.assertEqual(7, len(board.legal_destinations(corner)))

    def test_queen_center_and_corner_counts(self):
        """验证 Queen 在中心和角落的八方向候选数量。"""
        center = Queen(Coordinate(4, 4))
        corner = Queen(Coordinate(1, 1))
        board = Board()
        board.place(center)
        self.assertEqual(27, len(board.legal_destinations(center)))
        board.clear()
        board.place(corner)
        self.assertEqual(21, len(board.legal_destinations(corner)))

    def test_occupied_path_can_be_jumped_but_occupied_target_is_filtered(self):
        """验证路径占用可跳过，但占用终点不会成为合法目标。"""
        queen = Queen(Coordinate(1, 1))
        blocker = Knight(Coordinate(2, 2))
        board = Board()
        board.place(queen)
        board.place(blocker)

        destinations = set(board.legal_destinations(queen))
        self.assertNotIn(Coordinate(2, 2), destinations)
        self.assertIn(Coordinate(3, 3), destinations)

    def test_knight_delegates_to_chesslib_and_filters_occupied_target(self):
        """验证 Knight 委托 ChessLib，并过滤被占用的目标。"""
        knight = Knight(Coordinate(3, 3))
        blocker = Bishop(Coordinate(4, 5))
        board = Board()
        board.place(knight)
        board.place(blocker)

        destinations = set(board.legal_destinations(knight))
        expected = {
            Coordinate(p.x, p.y)
            for p in knight._movement.valid_moves(Position(3, 3))
        }
        expected.remove(Coordinate(4, 5))
        self.assertEqual(expected, destinations)

    def test_board_rejects_duplicate_and_out_of_bounds_positions(self):
        """验证棋盘拒绝重复位置和越界位置。"""
        board = Board()
        board.place(Knight(Coordinate(1, 1)))
        with self.assertRaises(ValueError):
            board.place(Bishop(Coordinate(1, 1)))
        with self.assertRaises(ValueError):
            board.place(Queen(Coordinate(9, 1)))

    def test_move_updates_old_and_new_positions(self):
        """验证移动后原位置清空且目标位置指向同一枚棋子。"""
        board = Board()
        queen = Queen(Coordinate(1, 1))
        board.place(queen)
        board.move(queen, Coordinate(4, 4))
        self.assertIsNone(board.piece_at(Coordinate(1, 1)))
        self.assertIs(queen, board.piece_at(Coordinate(4, 4)))


class ComplexGameTests(unittest.TestCase):
    def test_play_executes_requested_number_and_is_reproducible(self):
        """验证固定随机种子时可完成指定回合且结果可复现。"""
        layout = (("Knight", (2, 2)), ("Bishop", (4, 4)), ("Queen", (7, 7)))
        first = ComplexGame(layout, random.Random(42))
        second = ComplexGame(layout, random.Random(42))
        first.setup()
        second.setup()

        first_result = first.play(15)
        second_result = second.play(15)
        self.assertEqual(first_result, second_result)
        self.assertEqual(15, len(first_result.events))

    def test_play_requires_setup_and_rejects_negative_moves(self):
        """验证 play 前必须 setup，且负回合数会被拒绝。"""
        game = ComplexGame(rng=random.Random(1))
        with self.assertRaises(RuntimeError):
            game.play(1)
        game.setup()
        with self.assertRaises(ValueError):
            game.play(-1)

    def test_zero_moves_does_not_change_board(self):
        """验证零回合不会改变棋盘状态。"""
        game = ComplexGame(rng=random.Random(1))
        game.setup()
        before = tuple((piece.name, piece.position) for piece in game.board.pieces())
        result = game.play(0)
        after = tuple((piece.name, piece.position) for piece in game.board.pieces())
        self.assertEqual((), result.events)
        self.assertEqual("requested_moves_completed", result.stopped_reason)
        self.assertEqual(before, after)


if __name__ == "__main__":
    unittest.main()
