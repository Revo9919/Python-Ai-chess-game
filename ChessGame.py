"""Computer opponent. Every function works on the game it is given and leaves it unchanged."""

import random

from Chessnut import Game

PIECE_VALUES = {'p': 1, 'n': 3, 'b': 3, 'r': 5, 'q': 9, 'k': 1000}
DIFFICULTIES = {"1": "Easy", "2": "Medium", "3": "Hard"}
SEARCH_DEPTH = 3  # half-moves the Hard level looks ahead


def select_ai_move(fen, difficulty):
    """Return a legal move for the side to move, or None if there is none."""
    game = Game(fen)
    moves = game.get_moves()
    if not moves:
        return None
    if difficulty == "1":
        return random.choice(moves)
    if difficulty == "2":
        return greedy_move(game, moves)
    return minimax_move(game, moves)


def greedy_move(game, moves):
    """Take the most valuable piece on offer, without looking at the reply."""
    def gain(move):
        target = game.board.get_piece(Game.xy2i(move[2:4])).lower()
        return PIECE_VALUES.get(target, 0) + (PIECE_VALUES[move[4]] if len(move) == 5 else 0)

    best = max(map(gain, moves))
    return random.choice([m for m in moves if gain(m) == best])


def minimax_move(game, moves):
    fen = game.get_fen()
    best_score, best_moves = -float('inf'), []
    for move in moves:
        child = Game(fen)
        child.apply_move(move)
        status = child.status
        if status == Game.CHECKMATE:
            return move
        if status == Game.STALEMATE:
            score = 0
        else:
            # best_score - 1 keeps the scores of equally good moves exact, so ties stay ties
            score = -search(child.get_fen(), SEARCH_DEPTH - 1, -float('inf'), -(best_score - 1))
        if score > best_score:
            best_score, best_moves = score, [move]
        elif score == best_score:
            best_moves.append(move)
    return random.choice(best_moves)


def search(fen, depth, alpha, beta):
    """Minimax with alpha-beta pruning: material balance for the side to move after best play.

    shortcut: inside the tree, moves are not checked for legality and losing the king scores -1000,
    so a stalemate deeper than one move is misjudged. Use legal moves here if the engine gets faster.
    """
    game = Game(fen, validate=False)
    if depth == 0:
        return material(game)

    def victim(move):
        return PIECE_VALUES.get(game.board.get_piece(Game.xy2i(move[2:4])).lower(), 0)

    best = -float('inf')
    for move in sorted(game.get_moves(), key=victim, reverse=True):
        if victim(move) == PIECE_VALUES['k']:
            return PIECE_VALUES['k'] + depth
        game.apply_move(move)
        best = max(best, -search(game.get_fen(), depth - 1, -beta, -alpha))
        game.reset(fen)
        alpha = max(alpha, best)
        if alpha >= beta:
            break
    return best if best > -float('inf') else 0


def material(game):
    placement = game.get_fen().split(' ')[0]
    score = sum(PIECE_VALUES[c.lower()] * (1 if c.isupper() else -1) for c in placement if c.isalpha())
    return score if game.state.player == 'w' else -score
