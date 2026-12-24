
import time
import chess

TIME_LIMIT = 0.85
MATE_SCORE = 100000
INFINITY = 1000000

PIECE_VALUES = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0
}


class SearchTimeout(Exception):
    pass


def evaluate(board):
    score = 0

    for square, piece in board.piece_map().items():
        value = PIECE_VALUES[piece.piece_type]
        file_no = chess.square_file(square)
        rank_no = chess.square_rank(square)

        if piece.color == chess.WHITE:
            relative_rank = rank_no
        else:
            relative_rank = 7 - rank_no

        middle = 7 - abs(file_no - 3.5) - abs(rank_no - 3.5)

        if piece.piece_type == chess.PAWN:
            value += relative_rank * 5
        elif piece.piece_type == chess.KNIGHT:
            value += middle * 8
        elif piece.piece_type == chess.BISHOP:
            value += middle * 4

        if piece.color == chess.WHITE:
            score += value
        else:
            score -= value

    return score if board.turn == chess.WHITE else -score


def is_draw(board):
    return (
        board.is_insufficient_material()
        or board.halfmove_clock >= 100
        or board.is_repetition(3)
    )


def move_order(board, move):
    score = 0
    moving = board.piece_at(move.from_square)
    captured = board.piece_at(move.to_square)

    if board.is_en_passant(move):
        score += 1000
    elif captured is not None and moving is not None:
        score += 10 * PIECE_VALUES[captured.piece_type]
        score -= PIECE_VALUES[moving.piece_type]

    if move.promotion:
        score += PIECE_VALUES[move.promotion]

    if board.gives_check(move):
        score += 30

    return score


def quiescence(board, alpha, beta, deadline, ply):
    if time.monotonic() >= deadline:
        raise SearchTimeout

    if is_draw(board):
        return 0

    if board.is_checkmate():
        return -MATE_SCORE + ply

    in_check = board.is_check()

    if not in_check:
        stand_pat = evaluate(board)

        if stand_pat >= beta:
            return beta

        if stand_pat > alpha:
            alpha = stand_pat

        if ply >= 8:
            return alpha

        moves = [
            move for move in board.legal_moves
            if board.is_capture(move) or move.promotion
        ]
    else:
        moves = list(board.legal_moves)

    moves.sort(
        key=lambda move: move_order(board, move),
        reverse=True
    )

    for move in moves:
        board.push(move)

        try:
            score = -quiescence(
                board, -beta, -alpha, deadline, ply + 1
            )
        finally:
            board.pop()

        if score >= beta:
            return beta

        if score > alpha:
            alpha = score

    return alpha


def search(board, depth, alpha, beta, deadline, ply):
    if time.monotonic() >= deadline:
        raise SearchTimeout

    if is_draw(board):
        return 0

    if board.is_checkmate():
        return -MATE_SCORE + ply

    if depth <= 0:
        return quiescence(board, alpha, beta, deadline, ply)

    moves = list(board.legal_moves)

    if not moves:
        return 0

    moves.sort(
        key=lambda move: move_order(board, move),
        reverse=True
    )

    best = -INFINITY

    for move in moves:
        board.push(move)

        try:
            score = -search(
                board, depth - 1, -beta, -alpha,
                deadline, ply + 1
            )
        finally:
            board.pop()

        if score > best:
            best = score

        if score > alpha:
            alpha = score

        if alpha >= beta:
            break

    return best


def get_move(fen: str) -> str:
    board = chess.Board(fen)
    moves = list(board.legal_moves)

    if not moves:
        return ""

    best_move = moves[0]
    deadline = time.monotonic() + TIME_LIMIT

    moves.sort(
        key=lambda move: move_order(board, move),
        reverse=True
    )

    for depth in range(1, 20):
        chosen = best_move
        chosen_score = -INFINITY

        try:
            for move in moves:
                if time.monotonic() >= deadline:
                    raise SearchTimeout

                board.push(move)

                try:
                    score = -search(
                        board, depth - 1, -INFINITY,
                        -chosen_score, deadline, 1
                    )
                finally:
                    board.pop()

                if score > chosen_score:
                    chosen_score = score
                    chosen = move

            best_move = chosen
            moves.remove(best_move)
            moves.insert(0, best_move)

        except SearchTimeout:
            break

    return best_move.uci()

