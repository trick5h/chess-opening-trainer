# Chess Opening Trainer

A simple, clickable terminal app built with Python Textual for learning and drilling chess openings.

## Features

- **Compact text board**: plain table lines, one line per rank, and pieces shown as single English notation letters (K, Q, R, B, N, P). White pieces are white text and Black pieces are blue text.
- **Mouse control**: click a piece, then click its target square. Legal moves are highlighted.
- **Textbook first, then a real game**: the opening must follow the textbook moves exactly. Wrong moves are rejected, and after three misses the correct move is highlighted. Once the book line ends, a bot rated somewhere between 800 and 1000 (picked at random) takes over and plays until the game is decided.
- **Realistic opponents**: in the book phase, the bot picks its replies as often as real 1000-1400 rated Lichess players do. It also plays their common mistakes and deviations, each answered with the engine-best reply.
- **Aggressive repertoire**: aimed at a roughly 1200 player who wants to attack and beat 800-1000 opponents. The lines favor punishing mistakes and winning material fast, and avoid slow pawn-structure play and risky, unforced sacrifices.

## Openings

| Side | Opening | Ideas |
|---|---|---|
| White | Italian Game | 4.Ng5 against the Two Knights, including the Fried Liver; 4.c3, 5.d4, 6.e5 against 3...Bc5 |
| White | Jobava London | d4, Nc3, Bf4 setup with Nb5 hitting c7 and h4/g4/f3 pawn thrusts |
| Black | Two Knights Defense | 3...Nf6 against 1.e4 e5 2.Nf3 Nc6 3.Bc4 |
| Black | Chigorin Defense | 2...Nc6 against 1.d4 d5 2.c4 |
| Black | Random | The bot opens 1.e4 or 1.d4 as often as amateurs do |

## Requirements

- Python 3.10+
- `pip install -r requirements.txt` (Textual and python-chess)

## Run

```
python app.py
```

## Controls

| Key | Button | Action |
|---|---|---|
| h | Hint | Show the book move |
| u | Undo | Take back a move (after the book phase only) |
| r | Restart | Start the same opening again |
| | Resign | Resign the current game |
| Esc | Menu | Back to the opening menu |
| q | | Quit |

## Files

- `app.py`: the Textual user interface
- `openings.py`: the opening books
- `engine.py`: the weak 800-1000 bot
- `amateur_book.json`: reply frequencies and extra lines from Lichess amateur games
