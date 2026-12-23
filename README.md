# Chess game with a computer opponent

A desktop chess game in Python. Play against the computer at three levels, or against a friend on the same screen.

![The chess board with the score sheet next to it](docs/screenshot.png)

## Run it

You need Python 3.9 or newer.

```
pip install -r requirements.txt
python ChessGUI.py
```

On Windows you can double-click `PlayChess.bat` instead.

## How to play

Click a piece to see where it can go, then click a marked square. White always starts, and each side has 10 minutes. The clocks start after the first move.

| Key | Action |
| --- | --- |
| N | New game |
| F | Flip the board |
| S | Save |
| L | Load the saved game |

## Computer levels

| Level | How it chooses a move |
| --- | --- |
| Easy | Any legal move, at random |
| Medium | Takes the most valuable piece it can, without looking at your reply |
| Hard | Minimax with alpha-beta pruning, three half-moves deep, counting material |

## Known limits

- Pawns always promote to a queen.
- Draws by repetition, by the 50-move rule or by insufficient material are not detected.
- There is one save slot, `saved_game.txt`.

## Code

| File | Purpose |
| --- | --- |
| `ChessGUI.py` | Window, clocks, saving and the score sheet |
| `ChessGame.py` | The three computer levels |
| `ChessBoard.py` | Turns a FEN position into a grid of pieces |
| `test_chess.py` | Tests, run with `python -m unittest` |

The rules of chess come from [Chessnut](https://github.com/cgearhart/Chessnut) by Chris Gearhart. The window uses [pygame](https://www.pygame.org/).
