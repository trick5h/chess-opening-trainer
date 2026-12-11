"""Chess opening trainer (Textual)

Run: python app.py
Click a piece, then click the target square. Keys: h = hint, u = undo (bot phase only), r = restart, Esc = back to menu, q = quit.
"""

from __future__ import annotations

import random
import time

import chess
from rich.text import Text
from textual import events, work
from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical, VerticalScroll
from textual.screen import Screen
from textual.widgets import Button, Static

from engine import WeakBot
from openings import REPERTOIRES, Book, Repertoire

CW = 3  # cell width (characters)
WHITE_STYLE = "bold bright_white"
BLACK_STYLE = "bold #3b9dff"

BG_SELECTED = "on #6b5a00"
BG_TARGET = "on #1f4d2b"
BG_LAST = "on #2e2e55"
BG_HINT = "on #7a1f1f"
BG_CHECK = "on #b00000"


class BoardView(Static):
    """A chessboard drawn with table lines; click events are mapped to squares."""

    DEFAULT_CSS = """
    BoardView { width: auto; height: auto; padding: 0; margin: 1 1; }
    """

    def __init__(self, game: "GameScreen"):
        super().__init__()
        self.game = game

    # --- coordinate conversion -------------------------------------------------
    def _square_at(self, x: int, y: int) -> int | None:
        if not (0 <= y <= 7) or not (3 <= x < 3 + 8 * (CW + 1)):
            return None
        row = y                     # 0 = top row on screen
        col = (x - 3) // (CW + 1)   # 0 = left column on screen
        if self.game.flipped:
            return chess.square(7 - col, row)
        return chess.square(col, 7 - row)

    def on_click(self, event: events.Click) -> None:
        sq = self._square_at(event.x, event.y)
        if sq is not None:
            self.game.on_square_click(sq)

    # --- drawing ----------------------------------------------------------
    def draw(self) -> None:
        g = self.game
        board = g.board
        t = Text()
        files = list(range(8))
        ranks = list(range(7, -1, -1))
        if g.flipped:
            files.reverse()
            ranks.reverse()

        targets = g.legal_targets()
        last = board.peek() if board.move_stack else None
        check_sq = board.king(board.turn) if board.is_check() else None

        for rank in ranks:
            t.append(f"{rank + 1} ", style="grey62")
            t.append("│", style="grey50")
            for f in files:
                sq = chess.square(f, rank)
                pc = board.piece_at(sq)
                bg = ""
                if last and sq in (last.from_square, last.to_square):
                    bg = BG_LAST
                if sq in g.hint_squares:
                    bg = BG_HINT
                if sq == g.selected:
                    bg = BG_SELECTED
                elif sq in targets:
                    bg = BG_TARGET
                if sq == check_sq:
                    bg = BG_CHECK
                if pc:
                    style = (WHITE_STYLE if pc.color == chess.WHITE else BLACK_STYLE) + (" " + bg if bg else "")
                    t.append(pc.symbol().upper().center(CW), style=style)
                else:
                    mark = "." if sq in targets else " "
                    t.append(mark.center(CW), style=("grey70 " + bg) if bg else "")
                t.append("│", style="grey50")
            t.append("\n")
        t.append("   " + "".join(chess.FILE_NAMES[f].center(CW + 1) for f in files), style="grey62")
        self.update(t)


class MenuScreen(Screen):
    BINDINGS = [("q", "app.quit", "Quit")]

    def compose(self) -> ComposeResult:
        with Vertical(id="menu"):
            yield Static("Chess Opening Trainer", id="menu-title")
            yield Static("Pick an opening to practice. You must follow the textbook moves exactly at first. "
                         "Once the opening is over, a bot rated 800-1000 takes over until the game is decided.",
                         id="menu-desc")
            for r in REPERTOIRES:
                yield Button(r.title, id=f"rep-{r.key}",
                             variant="primary" if r.color == chess.WHITE else "default")

    def on_button_pressed(self, event: Button.Pressed) -> None:
        key = event.button.id.removeprefix("rep-")
        rep = next(r for r in REPERTOIRES if r.key == key)
        self.app.push_screen(GameScreen(rep))


class GameScreen(Screen):
    BINDINGS = [
        ("h", "hint", "Hint"),
        ("u", "undo", "Undo"),
        ("r", "restart", "Restart"),
        ("escape", "menu", "Menu"),
        ("q", "app.quit", "Quit"),
    ]

    def __init__(self, rep: Repertoire):
        super().__init__()
        self.rep = rep
        self.book = Book(rep)
        self.player = rep.color
        self.flipped = rep.color == chess.BLACK
        self._reset_state()

    def _reset_state(self) -> None:
        self.board = chess.Board()
        self.phase = "book"          # book / bot / over
        self.selected: int | None = None
        self.hint_squares: set[int] = set()
        self.wrong = 0
        self.thinking = False
        self.elo = random.randint(800, 1000)
        self.bot = WeakBot(self.elo)
        self.book_plies = 0
        self.line_label = ""
        self.message = self.rep.note

    # --- layout ----------------------------------------------------------
    def compose(self) -> ComposeResult:
        with Horizontal():
            self.board_view = BoardView(self)
            yield self.board_view
            with VerticalScroll(id="side"):
                yield Static(id="title")
                yield Static(id="status")
                yield Static(id="msg")
                yield Static(id="moves")
                with Horizontal(id="buttons"):
                    yield Button("Hint", id="hint")
                    yield Button("Undo", id="undo")
                    yield Button("Restart", id="restart")
                    yield Button("Resign", id="resign", variant="error")
                    yield Button("Menu", id="menu")

    def on_mount(self) -> None:
        self.refresh_all()
        self.maybe_bot_turn()

    def on_button_pressed(self, event: Button.Pressed) -> None:
        bid = event.button.id
        if bid == "hint":
            self.action_hint()
        elif bid == "undo":
            self.action_undo()
        elif bid == "restart":
            self.action_restart()
        elif bid == "resign":
            self.action_resign()
        elif bid == "menu":
            self.action_menu()

    # --- display ----------------------------------------------------------
    def legal_targets(self) -> set[int]:
        if self.selected is None:
            return set()
        return {m.to_square for m in self.board.legal_moves if m.from_square == self.selected}

    def refresh_all(self) -> None:
        self.board_view.draw()
        side = "White" if self.player == chess.WHITE else "Black"
        self.query_one("#title", Static).update(
            Text.assemble((self.rep.title, "bold"), f"\nYou play {side} (",
                          ("white", WHITE_STYLE), " / ", ("blue", BLACK_STYLE), ")"))

        if self.phase == "book":
            names = self.book.line_names(self.board.move_stack)
            phase = Text.assemble(("Opening phase: follow the book", "bold yellow"),
                                  f"\nPossible lines: {', '.join(names) if names else '-'}")
        elif self.phase == "bot":
            phase = Text.assemble(("Play phase", "bold green"),
                                  f"\nBot Elo {self.elo}", f"\nLine: {self.line_label}" if self.line_label else "")
        else:
            phase = Text("Game over", style="bold red")
        if self.thinking:
            phase.append("\nBot is thinking...", style="italic grey70")
        elif self.phase != "over":
            turn = "Your move" if self.board.turn == self.player else "Opponent's move"
            phase.append(f"\n{turn}", style="bold")
        self.query_one("#status", Static).update(phase)
        self.query_one("#msg", Static).update(Text(self.message, style="cyan"))
        self.query_one("#moves", Static).update(self._move_text())

    def _move_text(self) -> Text:
        b = chess.Board()
        t = Text("Moves:\n", style="bold")
        for i, mv in enumerate(self.board.move_stack):
            san = b.san(mv)
            b.push(mv)
            if i % 2 == 0:
                t.append(f"{i // 2 + 1}. ", style="grey62")
            style = "yellow" if i < self.book_plies else ""
            t.append(san + " ", style=style)
            if i % 2 == 1:
                t.append("\n")
        if self.book_plies:
            t.append("\n(yellow = book moves)", style="grey50")
        return t

    def say(self, msg: str) -> None:
        self.message = msg

    # --- player actions ----------------------------------------------------------
    def on_square_click(self, sq: int) -> None:
        if self.phase == "over" or self.thinking or self.board.turn != self.player:
            return
        pc = self.board.piece_at(sq)
        if self.selected is None or (pc and pc.color == self.player):
            self.selected = sq if (pc and pc.color == self.player) else None
            self.refresh_all()
            return
        move = chess.Move(self.selected, sq)
        piece = self.board.piece_at(self.selected)
        if piece and piece.piece_type == chess.PAWN and chess.square_rank(sq) in (0, 7):
            move.promotion = chess.QUEEN  # auto-promote to a queen
        self.selected = None
        if move not in self.board.legal_moves:
            self.refresh_all()
            return
        self.player_move(move)

    def player_move(self, move: chess.Move) -> None:
        if self.phase == "book":
            expected = self.book.book_moves(self.board.move_stack)
            if expected and move not in expected:
                self.wrong += 1
                san = self.board.san(move)
                if self.wrong >= 3:
                    exp = expected[0]
                    self.hint_squares = {exp.from_square, exp.to_square}
                    self.say(f"{san} is not the book move (miss {self.wrong}). The correct move is highlighted in red: {self.board.san(exp)}")
                else:
                    self.say(f"{san} is not the book move (miss {self.wrong}). Try again. After 3 misses the answer is shown.")
                self.refresh_all()
                return
            if expected:
                self.say(f"{self.board.san(move)} is correct!" + ("" if self.wrong == 0 else f" ({self.wrong} misses)"))
                self.wrong = 0
                self.hint_squares = set()
                self.board.push(move)
                self.book_plies = len(self.board.move_stack)
                self._check_book_end()
            else:
                self.board.push(move)
        else:
            self.hint_squares = set()
            self.board.push(move)
        self.after_move()

    def _check_book_end(self) -> None:
        """If the book has nothing left at the current position, switch to the bot phase."""
        if self.phase == "book" and not self.book.book_moves(self.board.move_stack):
            names = self.book.line_names(self.board.move_stack)
            self.line_label = names[0] if names else ""
            self.phase = "bot"
            self.say(f"Opening done: {self.line_label}\nFrom here the bot (Elo {self.elo}) plays on its own. Punish its mistakes!")

    def after_move(self) -> None:
        self.refresh_all()
        if self.check_game_over():
            return
        self.maybe_bot_turn()

    def check_game_over(self) -> bool:
        outcome = self.board.outcome(claim_draw=True)
        if outcome is None:
            return False
        self.phase = "over"
        if outcome.winner is None:
            res = f"Draw ({outcome.termination.name.replace('_', ' ').lower()})"
        elif outcome.winner == self.player:
            res = "You win! " + ("Checkmate" if outcome.termination == chess.Termination.CHECKMATE else "")
        else:
            res = "You lost. " + ("Checkmated" if outcome.termination == chess.Termination.CHECKMATE else "")
        self.say(res + "\nPress Restart to play again, or Menu to switch openings.")
        self.refresh_all()
        return True

    # --- bot ----------------------------------------------------------
    def maybe_bot_turn(self) -> None:
        if self.phase == "over" or self.board.turn == self.player:
            return
        if self.phase == "book":
            reply = self.book.random_reply(self.board.move_stack)
            if reply is None:
                self._check_book_end()
            else:
                self.thinking = True
                self.refresh_all()
                self._delayed_book_move(reply, len(self.board.move_stack))
                return
        self.thinking = True
        self.refresh_all()
        self._engine_move(self.board.copy(), len(self.board.move_stack))

    @work(thread=True, exclusive=True)
    def _delayed_book_move(self, reply: chess.Move, ply: int) -> None:
        time.sleep(0.4)
        self.app.call_from_thread(self._apply_bot_move, reply, ply, True)

    @work(thread=True, exclusive=True)
    def _engine_move(self, board: chess.Board, ply: int) -> None:
        start = time.time()
        mv = self.bot.choose(board)
        time.sleep(max(0.0, 0.5 - (time.time() - start)))
        self.app.call_from_thread(self._apply_bot_move, mv, ply, False)

    def _apply_bot_move(self, mv: chess.Move, ply: int, from_book: bool) -> None:
        # Discard stale results (after undo / restart)
        if ply != len(self.board.move_stack):
            return
        if self.phase == "over" or self.board.turn == self.player:
            self.thinking = False
            return
        self.thinking = False
        self.board.push(mv)
        if from_book:
            self.book_plies = len(self.board.move_stack)
            self._check_book_end()
        self.refresh_all()
        self.check_game_over()

    # --- shortcuts / buttons -----------------------------------------------------
    def action_hint(self) -> None:
        if self.phase != "book" or self.board.turn != self.player:
            self.say("Hints only work on your turn during the opening phase.")
        else:
            expected = self.book.book_moves(self.board.move_stack)
            if expected:
                exp = expected[0]
                self.hint_squares = {exp.from_square, exp.to_square}
                self.say(f"Book move: {self.board.san(exp)}")
        self.refresh_all()

    def action_undo(self) -> None:
        if self.phase == "book":
            self.say("You can't undo during the opening phase. Just pick another move.")
        elif self.thinking:
            return
        else:
            # Take back to your previous turn, but never into the book moves
            n = 2 if self.board.turn == self.player else 1
            if len(self.board.move_stack) - n < self.book_plies:
                self.say("You can't take back any further (the book moves are before this).")
            else:
                for _ in range(n):
                    self.board.pop()
                self.phase = "bot"
                self.say("Took back one move.")
        self.selected = None
        self.hint_squares = set()
        self.refresh_all()

    def action_restart(self) -> None:
        self._reset_state()
        self.refresh_all()
        self.maybe_bot_turn()

    def action_resign(self) -> None:
        if self.phase != "over":
            self.phase = "over"
            self.thinking = False
            self.say("You resigned. Press Restart to play again.")
            self.refresh_all()

    def action_menu(self) -> None:
        self.app.pop_screen()


class ChessTrainer(App):
    TITLE = "Chess Opening Trainer"
    CSS = """
    #menu { align: center middle; width: 70; height: auto; margin: 2 4; }
    #menu-title { text-style: bold; color: $accent; margin-bottom: 1; }
    #menu-desc { margin-bottom: 1; color: $text-muted; }
    #menu Button { width: 100%; margin-bottom: 1; }
    #side { width: 1fr; padding: 1 2; }
    #side Static { margin-bottom: 1; }
    #buttons { height: auto; }
    #buttons Button { min-width: 8; margin-right: 1; }
    """

    def on_mount(self) -> None:
        self.push_screen(MenuScreen())


if __name__ == "__main__":
    ChessTrainer().run()
