"""Weak engine that simulates an 800-1000 beginner.

Approach:
- A 2-ply alpha-beta search plus a short capture search (quiescence), so it "mostly sees" simple threats.
- Gaussian noise is added to each move's score; the lower the Elo, the more noise.
- With some probability it "blunders": it uses a 1-ply look that ignores the opponent's reply (it leaves pieces hanging and walks into forks).
"""

from __future__ import annotations

import random

import chess

VAL = {chess.PAWN: 100, chess.KNIGHT: 300, chess.BISHOP: 320,
       chess.ROOK: 500, chess.QUEEN: 900, chess.KING: 0}
MATE = 100_000

# Simplified piece-square tables (from White's point of view, a8..h1 = index 0..63, rank 8 first)
_PST_RAW = {
    chess.PAWN: [
        0, 0, 0, 0, 0, 0, 0, 0,
        50, 50, 50, 50, 50, 50, 50, 50,
        10, 10, 20, 30, 30, 20, 10, 10,
        5, 5, 10, 25, 25, 10, 5, 5,
        0, 0, 0, 20, 20, 0, 0, 0,
        5, -5, -10, 0, 0, -10, -5, 5,
        5, 10, 10, -20, -20, 10, 10, 5,
        0, 0, 0, 0, 0, 0, 0, 0],
    chess.KNIGHT: [
        -50, -40, -30, -30, -30, -30, -40, -50,
        -40, -20, 0, 0, 0, 0, -20, -40,
        -30, 0, 10, 15, 15, 10, 0, -30,
        -30, 5, 15, 20, 20, 15, 5, -30,
        -30, 0, 15, 20, 20, 15, 0, -30,
        -30, 5, 10, 15, 15, 10, 5, -30,
        -40, -20, 0, 5, 5, 0, -20, -40,
        -50, -40, -30, -30, -30, -30, -40, -50],
    chess.BISHOP: [
        -20, -10, -10, -10, -10, -10, -10, -20,
        -10, 0, 0, 0, 0, 0, 0, -10,
        -10, 0, 5, 10, 10, 5, 0, -10,
        -10, 5, 5, 10, 10, 5, 5, -10,
        -10, 0, 10, 10, 10, 10, 0, -10,
        -10, 10, 10, 10, 10, 10, 10, -10,
        -10, 5, 0, 0, 0, 0, 5, -10,
        -20, -10, -10, -10, -10, -10, -10, -20],
    chess.ROOK: [
        0, 0, 0, 0, 0, 0, 0, 0,
        5, 10, 10, 10, 10, 10, 10, 5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        -5, 0, 0, 0, 0, 0, 0, -5,
        0, 0, 0, 5, 5, 0, 0, 0],
    chess.QUEEN: [
        -20, -10, -10, -5, -5, -10, -10, -20,
        -10, 0, 0, 0, 0, 0, 0, -10,
        -10, 0, 5, 5, 5, 5, 0, -10,
        -5, 0, 5, 5, 5, 5, 0, -5,
        0, 0, 5, 5, 5, 5, 0, -5,
        -10, 5, 5, 5, 5, 5, 0, -10,
        -10, 0, 5, 0, 0, 0, 0, -10,
        -20, -10, -10, -5, -5, -10, -10, -20],
    chess.KING: [
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -30, -40, -40, -50, -50, -40, -40, -30,
        -20, -30, -30, -40, -40, -30, -30, -20,
        -10, -20, -20, -20, -20, -20, -20, -10,
        20, 20, 0, 0, 0, 0, 20, 20,
        20, 30, 10, 0, 0, 10, 30, 20],
}


def _pst(piece_type: int, color: chess.Color, sq: int) -> int:
    table = _PST_RAW[piece_type]
    if color == chess.WHITE:
        return table[chess.square_mirror(sq)]  # square 0=a1 -> table index 56
    return table[sq]


def evaluate(board: chess.Board) -> int:
    """Score from the side to move's point of view (centipawns)."""
    score = 0
    for sq, pc in board.piece_map().items():
        v = VAL[pc.piece_type] + _pst(pc.piece_type, pc.color, sq)
        score += v if pc.color == chess.WHITE else -v
    return score if board.turn == chess.WHITE else -score


def _capture_order(board: chess.Board, mv: chess.Move) -> int:
    victim = board.piece_type_at(mv.to_square)
    if victim is None:  # en passant
        victim = chess.PAWN
    attacker = board.piece_type_at(mv.from_square) or chess.PAWN
    return VAL[victim] * 10 - VAL[attacker]


def _quiesce(board: chess.Board, alpha: int, beta: int, depth: int) -> int:
    stand = evaluate(board)
    if stand >= beta or depth == 0:
        return stand
    alpha = max(alpha, stand)
    caps = sorted(board.generate_legal_captures(), key=lambda m: -_capture_order(board, m))
    for mv in caps:
        board.push(mv)
        score = -_quiesce(board, -beta, -alpha, depth - 1)
        board.pop()
        if score >= beta:
            return score
        alpha = max(alpha, score)
    return alpha


def _negamax(board: chess.Board, depth: int, alpha: int, beta: int, ply: int) -> int:
    if board.is_checkmate():
        return -MATE + ply
    if board.is_stalemate() or board.is_insufficient_material():
        return 0
    if depth == 0:
        return _quiesce(board, alpha, beta, 4)
    moves = sorted(board.legal_moves,
                   key=lambda m: -_capture_order(board, m) if board.is_capture(m) else 0)
    best = -MATE
    for mv in moves:
        board.push(mv)
        score = -_negamax(board, depth - 1, -beta, -alpha, ply + 1)
        board.pop()
        best = max(best, score)
        alpha = max(alpha, score)
        if alpha >= beta:
            break
    return best


class WeakBot:
    def __init__(self, elo: int):
        self.elo = elo
        t = (max(800, min(1000, elo)) - 800) / 200  # 0 (800) .. 1 (1000)
        self.noise = 100 - 50 * t        # stddev of the score noise (centipawns)
        self.blunder_rate = 0.18 - 0.10 * t  # probability of a 1-ply "careless" move

    def choose(self, board: chess.Board) -> chess.Move:
        b = board.copy(stack=False)
        moves = list(b.legal_moves)
        if len(moves) == 1:
            return moves[0]
        careless = random.random() < self.blunder_rate
        scored = []
        for mv in moves:
            b.push(mv)
            if b.is_checkmate():
                s = MATE
            elif careless:
                s = -evaluate(b)  # only looks at itself, ignores the opponent's reply
            else:
                s = -_negamax(b, 1, -MATE, MATE, 1)
            b.pop()
            # Beginner bias: likes captures and checks
            if b.is_capture(mv):
                s += 15
            if b.gives_check(mv):
                s += 10
            scored.append((s + random.gauss(0, self.noise), mv))
        scored.sort(key=lambda x: -x[0])
        return scored[0][1]
