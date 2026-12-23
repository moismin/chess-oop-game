"""命令行示例：运行默认布局的 15 回合随机棋盘游戏。"""

import os
import sys

# 直接执行本文件时，把 Question 根目录加入模块搜索路径，使 chessLib 可导入。
if __package__ in (None, ""):
    sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

try:
    from sample import SimpleGame
    from answer import ComplexGame, ConsoleSink
except ModuleNotFoundError:
    from .sample import SimpleGame
    from .answer import ComplexGame, ConsoleSink


if __name__ == '__main__':
    # 保留原始 SimpleGame 作为对比；交付示例默认运行完整 ComplexGame。
    # game = SimpleGame()
    game = ComplexGame(sink=ConsoleSink())
    game.setup()
    result = game.play(15)
    print(f"Stopped after {len(result.events)} move(s): {result.stopped_reason}")
