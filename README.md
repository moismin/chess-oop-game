# Chess Question: Multi-Piece Random Board Game

一个用 Python 实现的可扩展随机棋盘游戏。项目在 `8 x 8` 棋盘上管理 Knight、Bishop、Queen，每一回合随机选择一枚可移动棋子和一个合法目标并执行移动。

## 项目特点

- `Board` 聚合管理棋盘状态与单格单棋子不变量；
- Knight 通过适配器复用不可修改的 `ChessLib`；
- Bishop、Queen 使用独立的射线移动规则；
- 支持注入初始布局、随机数生成器和输出接收器；
- 包含 12 个单元测试和集成测试，便于复现。

## 文档

- [工程说明](工程说明.md)：问题分析、设计思路、实现说明、测试矩阵和运行方式。

## 快速运行

```powershell
cd Question
python -m sampleProgram.program
python -m unittest discover -s programTests -p "*test.py" -v
```

Python 版本要求：3.10+，仅依赖标准库。

## 项目结构

```text
.
├── README.md
├── 工程说明.md
└── Question/
    ├── chessLib/          # 题目提供的第三方库，未修改
    ├── sampleProgram/     # 实现代码和示例程序
    └── programTests/      # 原始测试与新增测试
```
