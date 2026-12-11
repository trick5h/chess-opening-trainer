"""Opening book: each repertoire is a set of textbook lines (SAN, separated by spaces).

Rules:
- On the player's own turn there can be only one correct move per position (the textbook move).
- The bot's moves can branch (several common replies), and one is chosen at random during training.
"""

from __future__ import annotations

import json
import os
import random
from dataclasses import dataclass, field

import chess


@dataclass
class Repertoire:
    key: str
    title: str
    color: chess.Color          # the side the player plays
    lines: list[tuple[str, str]]  # (variation name, moves)
    note: str = ""


# Scotch Game: hidden from the menu (add SCOTCH back to REPERTOIRES to use it)
SCOTCH = Repertoire(
    key="scotch",
    title="White: Scotch Game",
    color=chess.WHITE,
    note="3.d4 opens the center right away. Against 4...Nf6 you play 5.Nc3 (Scotch Four Knights): Bd3, castle, then Bg5 pins the knight and Qf3 adds pressure on f6. Piece play, no fixed pawn chains.",
    lines=[
        ("Scotch Four Knights 7...d5 8...cxd5",
         "e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Nf6 Nc3 Bb4 Nxc6 bxc6 Bd3 d5 exd5 cxd5 O-O O-O Bg5 c6 Qf3"),
        ("Scotch Four Knights 7...d5 8...O-O",
         "e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Nf6 Nc3 Bb4 Nxc6 bxc6 Bd3 d5 exd5 O-O O-O cxd5 Bg5 c6 Qf3"),
        ("Scotch Four Knights 9...Bg4",
         "e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Nf6 Nc3 Bb4 Nxc6 bxc6 Bd3 d5 exd5 O-O O-O Bg4 f3"),
        ("Scotch Four Knights 7...O-O 8...d5",
         "e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Nf6 Nc3 Bb4 Nxc6 bxc6 Bd3 O-O O-O d5 exd5 cxd5 Bg5 c6 Qf3"),
        ("Scotch Four Knights 8...Re8",
         "e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Nf6 Nc3 Bb4 Nxc6 bxc6 Bd3 O-O O-O Re8 Bg5 h6 Bh4"),
        ("Classical Variation 4...Bc5 7...O-O",
         "e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Bc5 Be3 Qf6 c3 Nge7 Bc4 O-O O-O Bb6 Na3"),
        ("Classical Variation 4...Bc5 7...Ne5",
         "e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Bc5 Be3 Qf6 c3 Nge7 Bc4 Ne5 Be2 Qg6 O-O"),
        ("Beginner trade 4...Nxd4",
         "e4 e5 Nf3 Nc6 d4 exd4 Nxd4 Nxd4 Qxd4 d6 Nc3 Nf6 Bc4 Be7 O-O O-O Bg5"),
        ("Passive 4...d6",
         "e4 e5 Nf3 Nc6 d4 exd4 Nxd4 d6 Nc3 Nf6 Bb5 Bd7 O-O"),
    ],
)


REPERTOIRES: list[Repertoire] = [
    Repertoire(
        key="italian",
        title="White: Italian Game",
        color=chess.WHITE,
        note="3.Bc4 aims at f7. Against 3...Nf6, 4.Ng5 hits f7 right away (Qf3 is the queen's square). "
             "Against 3...Bc5, 4.c3 + 5.d4 + 6.e5 opens the center fast instead of slow c3/d3 play.",
        lines=[
            ("4.Ng5 main line 8.Qf3 8...Be7",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Na5 Bb5+ c6 dxc6 bxc6 Qf3 Be7 Bd3 O-O Nc3"),
            ("4.Ng5 main line 8.Qf3 8...Be7 9...h6",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Na5 Bb5+ c6 dxc6 bxc6 Qf3 Be7 Bd3 h6 Ne4"),
            ("4.Ng5 main line 8.Qf3 8...Rb8",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Na5 Bb5+ c6 dxc6 bxc6 Qf3 Rb8 Bd3 Be7 O-O"),
            ("4.Ng5 main line 8.Qf3 8...Rb8 9...h6",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Na5 Bb5+ c6 dxc6 bxc6 Qf3 Rb8 Bd3 h6 Ne4"),
            ("4.Ng5 main line 8.Qf3 8...cxb5 (win the rook)",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Na5 Bb5+ c6 dxc6 bxc6 Qf3 cxb5 Qxa8 Qc7 Qf3"),
            ("Fried Liver 5...Nxd5 main line",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Nxd5 Nxf7 Kxf7 Qf3+ Ke6 Nc3 Ncb4 O-O c6 d4"),
            ("Fried Liver 8...Nce7",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Nxd5 Nxf7 Kxf7 Qf3+ Ke6 Nc3 Nce7 d4"),
            ("Fried Liver 7...Ke7",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Nxd5 Nxf7 Kxf7 Qf3+ Ke7 Bxd5"),
            ("Fried Liver 7...Ke8",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Nxd5 Nxf7 Kxf7 Qf3+ Ke8 Bxd5"),
            ("Fried Liver 7...Kg8 (mate)",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Nxd5 Nxf7 Kxf7 Qf3+ Kg8 Bxd5+"),
            ("Fried Liver 7...Kg6",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Nxd5 Nxf7 Kxf7 Qf3+ Kg6 Bxd5"),
            ("Beginner error 4...h6",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 h6 Nxf7"),
            ("Beginner error 4...Be7",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 Be7 Nxf7"),
            ("Traxler 4...Bc5",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 Bc5 Bxf7+ Ke7 Bc4"),
            ("3...Bc5 6.e5 main line",
             "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4 e5 d5 Bb5 Ne4 cxd4 Bb6 Nc3 O-O Be3"),
            ("3...Bc5 6.e5 8...Bb4+ 9...Nxd2",
             "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4 e5 d5 Bb5 Ne4 cxd4 Bb4+ Bd2 Nxd2 Nbxd2"),
            ("3...Bc5 6.e5 8...Bb4+ 9...Bxd2+",
             "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4 e5 d5 Bb5 Ne4 cxd4 Bb4+ Bd2 Bxd2+ Nbxd2"),
            ("3...Bc5 6.e5 beginner error 6...Ng4",
             "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4 e5 Ng4 cxd4"),
            ("3...Bc5 6.e5 beginner error 6...Ne4",
             "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 exd4 e5 Ne4 Bd5"),
            ("3...Bc5 5...Bb6 beginner error",
             "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Nf6 d4 Bb6 dxe5"),
            ("3...Bc5 4...Qe7",
             "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 Qe7 d4 Bb6 Bg5"),
            ("3...Bc5 4...d6",
             "e4 e5 Nf3 Nc6 Bc4 Bc5 c3 d6 d4 exd4 cxd4 Bb6 Nc3"),
            ("Blackburne Shilling trap 3...Nd4 (don't take e5!)",
             "e4 e5 Nf3 Nc6 Bc4 Nd4 Nxd4 exd4 O-O"),
            ("3...d6 4...exd4",
             "e4 e5 Nf3 Nc6 Bc4 d6 d4 exd4 Nxd4 Nf6 Nc3"),
            ("3...d6 4...Bg4",
             "e4 e5 Nf3 Nc6 Bc4 d6 d4 Bg4 h3"),
            ("3...h6",
             "e4 e5 Nf3 Nc6 Bc4 h6 d4 exd4 Nxd4"),
            ("Hungarian 3...Be7",
             "e4 e5 Nf3 Nc6 Bc4 Be7 d4 exd4 Nxd4"),
        ],
    ),
    Repertoire(
        key="jobava",
        title="White: Jobava London",
        color=chess.WHITE,
        note="London with Nc3 (Jobava). Nb5 hits c7, h4/g4 pawn thrusts chase Black's pieces. "
             "Lines checked against the Lichess masters database.",
        lines=[
            ("3...e6 4.Nb5 main line",
             "d4 d5 Nc3 Nf6 Bf4 e6 Nb5 Na6 e3 Be7 Nf3 O-O h4 c6 Nc3 Qb6 a3 c5 Ne5"),
            ("3...e6 4.Nb5 8...Qa5",
             "d4 d5 Nc3 Nf6 Bf4 e6 Nb5 Na6 e3 Be7 Nf3 O-O h4 c6 Nc3 Qa5"),
            ("3...e6 4.Nb5 5...c6 6...Nc7",
             "d4 d5 Nc3 Nf6 Bf4 e6 Nb5 Na6 e3 c6 Nc3 Nc7 Nf3"),
            ("3...e6 4.Nb5 5...c6 6...Qb6",
             "d4 d5 Nc3 Nf6 Bf4 e6 Nb5 Na6 e3 c6 Nc3 Qb6 a3 c5 Nf3"),
            ("3...e6 4.Nb5 5...c6 6...Bb4",
             "d4 d5 Nc3 Nf6 Bf4 e6 Nb5 Na6 e3 c6 Nc3 Bb4 Bxa6 bxa6 Ne2"),
            ("3...e6 4.Nb5 Bb4+ (trap the bishop with a4-b4)",
             "d4 d5 Nc3 Nf6 Bf4 e6 Nb5 Bb4+ c3 Ba5 a4 a6 b4 Bxb4 cxb4 axb5 axb5"),
            ("3...c5 5...a6 6...Nc6",
             "d4 d5 Nc3 Nf6 Bf4 c5 e3 cxd4 exd4 a6 Nf3 Nc6 Ne5"),
            ("3...c5 5...a6 6...Bg4",
             "d4 d5 Nc3 Nf6 Bf4 c5 e3 cxd4 exd4 a6 Nf3 Bg4 h3 Bxf3 Qxf3 Nc6"),
            ("3...a6 5.g4 5...Bb4",
             "d4 d5 Nc3 Nf6 Bf4 a6 e3 e6 g4 Bb4 Ne2 O-O a3 Be7"),
            ("3...a6 5.g4 5...c5",
             "d4 d5 Nc3 Nf6 Bf4 a6 e3 e6 g4 c5 g5 Nfd7 Nf3"),
            ("3...a6 5.g4 5...h6",
             "d4 d5 Nc3 Nf6 Bf4 a6 e3 e6 g4 h6 h4 c5 Qf3"),
            ("3...g6 5.h4 5...h5",
             "d4 d5 Nc3 Nf6 Bf4 g6 e3 Bg7 h4 h5 Nf3 O-O Ne5"),
            ("3...g6 5.h4 5...c6",
             "d4 d5 Nc3 Nf6 Bf4 g6 e3 Bg7 h4 c6 Be2 h5 Nf3"),
            ("3...g6 5.h4 5...c5",
             "d4 d5 Nc3 Nf6 Bf4 g6 e3 Bg7 h4 c5 Nb5 Na6 c3"),
            ("3...c6 e3-f3-g4 7...h5",
             "d4 d5 Nc3 Nf6 Bf4 c6 e3 Bf5 f3 e6 g4 Bg6 h4 h5 g5 Nfd7 Bd3"),
            ("3...c6 e3-f3-g4 8...Ng8",
             "d4 d5 Nc3 Nf6 Bf4 c6 e3 Bf5 f3 e6 g4 Bg6 h4 h5 g5 Ng8 Bd3"),
            ("3...c6 e3-f3-g4 7...h6",
             "d4 d5 Nc3 Nf6 Bf4 c6 e3 Bf5 f3 e6 g4 Bg6 h4 h6 Bd3 Bxd3 Qxd3"),
            ("3...Bf5 5.Bd3 bishop trade",
             "d4 d5 Nc3 Nf6 Bf4 Bf5 e3 e6 Bd3 Bxd3 cxd3 Bd6 Qb3"),
            ("3...Bf5 5.Bd3 5...Bg6",
             "d4 d5 Nc3 Nf6 Bf4 Bf5 e3 e6 Bd3 Bg6 Nf3"),
        ],
    ),
    Repertoire(
        key="twoknights",
        title="Black: Two Knights Defense (vs 1.e4)",
        color=chess.BLACK,
        note="3...Nf6 counterattacks e4 right away. A beginner who greedily plays 4.Ng5 or carelessly plays 4.Nc3 runs into strong counterplay.",
        lines=[
            ("4.Ng5 main line 6.Bb5+",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Na5 Bb5+ c6 dxc6 bxc6 Be2 h6 Nf3 e4 Ne5 Bd6"),
            ("4.Ng5 6.d3",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Ng5 d5 exd5 Na5 d3 h6 Nf3 e4 Qe2 Nxc4 dxc4 Bc5"),
            ("Quiet 4.d3 4...Bc5",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 d3 Bc5 c3 d6 O-O O-O Re1 a6"),
            ("4.d4 5.O-O (Modern)",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 d4 exd4 O-O Nxe4 Re1 d5 Bxd5 Qxd5 Nc3 Qa5 Nxe4 Be6"),
            ("4.d4 5.e5",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 d4 exd4 e5 d5 Bb5 Ne4 Nxd4 Bd7 Bxc6 bxc6 O-O Bc5"),
            ("4.Nc3 fork trick",
             "e4 e5 Nf3 Nc6 Bc4 Nf6 Nc3 Nxe4 Nxe4 d5 Bd3 dxe4 Bxe4 Bd6"),
        ],
    ),
    Repertoire(
        key="chigorin",
        title="Black: Chigorin Defense (vs 1.d4)",
        color=chess.BLACK,
        note="2...Nc6 develops pieces fast and goes for active piece play, with no long pawn-structure fights. Beginners don't know what to do against it.",
        lines=[
            ("3.Nf3 Bg4 4.cxd5",
             "d4 d5 c4 Nc6 Nf3 Bg4 cxd5 Bxf3 gxf3 Qxd5 e3 e5 Nc3 Bb4 Bd2 Bxc3 bxc3 Qd6"),
            ("3.Nf3 Bg4 4.Nc3",
             "d4 d5 c4 Nc6 Nf3 Bg4 Nc3 e6 Bg5 Be7 Bxe7 Ngxe7 e3 O-O"),
            ("3.Nc3 dxc4",
             "d4 d5 c4 Nc6 Nc3 dxc4 Nf3 Nf6 e4 Bg4 Be3 e6 Bxc4 Bb4"),
            ("3.Nc3 dxc4 4.d5",
             "d4 d5 c4 Nc6 Nc3 dxc4 d5 Ne5 f4 Nd7 e4"),
            ("3.cxd5",
             "d4 d5 c4 Nc6 cxd5 Qxd5 e3 e5 Nc3 Bb4 Bd2 Bxc3 Bxc3 exd4 Ne2 Nf6 Nxd4 O-O"),
            ("3.e3",
             "d4 d5 c4 Nc6 e3 e5 cxd5 Qxd5 Nc3 Bb4 Bd2 Bxc3 Bxc3 exd4 Ne2 Nf6"),
        ],
    ),
]

# Jobava: 1...Nf6 2.Nc3 d5 3.Bf4 reaches the same positions; generate that move order automatically
_jb = next(r for r in REPERTOIRES if r.key == "jobava")
_jb.lines += [(n + " (1...Nf6 order)", m.replace("d4 d5 Nc3 Nf6", "d4 Nf6 Nc3 d5", 1))
              for n, m in list(_jb.lines)]

# Amateur data (built by tmp_scripts/chess_research/build_amateur.py from Lichess 1000-1400 games):
# - weights: how often amateurs play each bot reply, so practice matches real 800-1000 opponents
# - extra_lines: common amateur moves (including mistakes) missing from the book, plus the best reply
_AMATEUR_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "amateur_book.json")
AMATEUR: dict = json.load(open(_AMATEUR_PATH, encoding="utf-8")) if os.path.exists(_AMATEUR_PATH) else {}
for _r in REPERTOIRES:
    _r.lines += [tuple(x) for x in AMATEUR.get(_r.key, {}).get("extra_lines", [])]

# Black random: the bot picks 1.e4 or 1.d4 (as often as amateurs do)
_black_mix = Repertoire(
    key="black_mix",
    title="Black: random (1.e4 Two Knights / 1.d4 Chigorin)",
    color=chess.BLACK,
    note="The bot picks 1.e4 or 1.d4 at random. Practice both Black openings together.",
    lines=[l for r in REPERTOIRES if r.color == chess.BLACK for l in r.lines],
)
REPERTOIRES.append(_black_mix)


@dataclass
class Node:
    children: dict[str, "Node"] = field(default_factory=dict)  # uci -> Node
    names: set[str] = field(default_factory=set)               # names of the variations passing through this node


class Book:
    """Builds a move tree from a repertoire, keyed by the UCI move sequence."""

    def __init__(self, rep: Repertoire):
        self.rep = rep
        self.root = Node()
        # Bot reply weights keyed by the comma-joined UCI move sequence
        if rep.key == "black_mix":
            self.weights = {}
            for r in REPERTOIRES:
                if r.color == chess.BLACK and r.key != "black_mix":
                    self.weights.update(AMATEUR.get(r.key, {}).get("weights", {}))
            self.weights.update(AMATEUR.get("black_mix", {}).get("weights", {}))
        else:
            self.weights = AMATEUR.get(rep.key, {}).get("weights", {})
        for name, moves in rep.lines:
            board = chess.Board()
            node = self.root
            node.names.add(name)
            for san in moves.split():
                mv = board.parse_san(san)  # raises an error if illegal
                uci = mv.uci()
                if board.turn == rep.color and node.children and uci not in node.children:
                    raise ValueError(f"[{rep.title}] {name}: the player has two different book moves in the same position ({san})")
                board.push(mv)
                node = node.children.setdefault(uci, Node())
                node.names.add(name)

    def node_for(self, moves: list[chess.Move]) -> Node | None:
        node = self.root
        for mv in moves:
            node = node.children.get(mv.uci())
            if node is None:
                return None
        return node

    def book_moves(self, moves: list[chess.Move]) -> list[chess.Move]:
        node = self.node_for(moves)
        if node is None:
            return []
        return [chess.Move.from_uci(u) for u in node.children]

    def random_reply(self, moves: list[chess.Move]) -> chess.Move | None:
        node = self.node_for(moves)
        if node is None or not node.children:
            return None
        ucis = list(node.children)
        am = self.weights.get(",".join(m.uci() for m in moves))
        if am:
            weights = [am.get(u, 0.01) for u in ucis]  # how often 800-1000 players really play it
        else:
            weights = [len(node.children[u].names) for u in ucis]  # fallback: more sub-lines = more likely
        return chess.Move.from_uci(random.choices(ucis, weights=weights)[0])

    def line_names(self, moves: list[chess.Move]) -> list[str]:
        node = self.node_for(moves)
        return sorted(node.names) if node else []


if __name__ == "__main__":
    for r in REPERTOIRES:
        Book(r)
        print("OK", r.title, len(r.lines), "lines")
