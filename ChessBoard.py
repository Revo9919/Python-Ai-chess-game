class ChessBoard:
    """8x8 grid of piece letters. Row 0 is rank 8; upper case is White; a space is an empty square."""

    def __init__(self):
        self.data = [[' '] * 8 for _ in range(8)]

    def update(self, fen):
        for row, rank in enumerate(fen.split(' ')[0].split('/')):
            self.data[row] = list(''.join(' ' * int(c) if c.isdigit() else c for c in rank))

    def pieces(self):
        return [piece for row in self.data for piece in row if piece != ' ']
