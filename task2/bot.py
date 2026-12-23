import time
import chess


piece_values = {
    chess.PAWN: 100,
    chess.KNIGHT: 320,
    chess.BISHOP: 330,
    chess.ROOK: 500,
    chess.QUEEN: 900,
    chess.KING: 0
}

limit = 0.75
mate = 100000
infinity = 1000000


def evaluate(board):
    score = 0

    for square, piece in board.piece_map().items():
        value = piece_values[piece.piece_type]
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

    if board.turn == chess.WHITE:
        return score
    return -score


def move_order(board, move):
    score = 0
    moving = board.piece_at(move.from_square)
    captured = board.piece_at(move.to_square)

    if board.is_en_passant(move):
        score += 1000
    elif captured is not None:
        score += 10 * piece_values[captured.piece_type]
        score -= piece_values[moving.piece_type]

    if move.promotion:
        score += piece_values[move.promotion]

    if board.gives_check(move):
        score += 30

    return score


def search(board, depth, alpha, beta, deadline, ply):
    if time.monotonic() >= deadline:
        raise TimeoutError

    moves = list(board.legal_moves)

    if not moves:
        if board.is_check():
            return -mate + ply
        return 0

    if board.is_insufficient_material():
        return 0

    if depth == 0:
        return evaluate(board)

    moves.sort(key=lambda move: move_order(board, move), reverse=True)
    best = -infinity

    for move in moves:
        board.push(move)
        try:
            score = -search(
                board, depth - 1, -beta, -alpha, deadline, ply + 1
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
    deadline = time.monotonic() + limit

    moves.sort(key=lambda move: move_order(board, move), reverse=True)

    for depth in range(1, 8):
        chosen = best_move
        chosen_score = -infinity

        try:
            for move in moves:
                if time.monotonic() >= deadline:
                    raise TimeoutError

                board.push(move)
                try:
                    score = -search(
                        board, depth - 1, -infinity, -chosen_score,
                        deadline, 1
                    )
                finally:
                    board.pop()

                if score > chosen_score:
                    chosen_score = score
                    chosen = move

            best_move = chosen
            moves.remove(best_move)
            moves.insert(0, best_move)

        except TimeoutError:
            break

    return best_move.uci()
