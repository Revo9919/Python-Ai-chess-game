import os
from concurrent.futures import ThreadPoolExecutor

import pygame
from Chessnut import Game

from ChessBoard import ChessBoard
from ChessGame import DIFFICULTIES, PIECE_VALUES, select_ai_move

HERE = os.path.dirname(os.path.abspath(__file__))
SAVE_FILE = os.path.join(HERE, "saved_game.txt")

SQUARE = 72
MARGIN = 24
BOARD = SQUARE * 8
PANEL_X = MARGIN * 2 + BOARD
WIDTH, HEIGHT = PANEL_X + 300, BOARD + MARGIN * 2
CONTENT_X, CONTENT_RIGHT = PANEL_X + 24, WIDTH - 24
START_SECONDS = 600
AI_DELAY = 0.5  # seconds, so an instant reply is still visible

PAPER = (247, 244, 238)
RAISED = (239, 233, 223)
HAIRLINE = (229, 225, 217)
INK = (31, 27, 22)
INK_SECONDARY = (94, 85, 74)
FELT = (47, 93, 70)
TABLE = (58, 46, 37)
LIGHT_SQUARE = (236, 219, 188)
DARK_SQUARE = (176, 132, 94)
IVORY = (252, 248, 238)

GLYPHS = {'k': '♚', 'q': '♛', 'r': '♜', 'b': '♝', 'n': '♞', 'p': '♟'}
START_COUNT = {'p': 8, 'n': 2, 'b': 2, 'r': 2, 'q': 1, 'k': 1}


def square_name(row, col):
    return chr(97 + col) + str(8 - row)


def square_position(name):
    return 8 - int(name[1]), ord(name[0]) - 97


def draw_piece(piece, size):
    """Draw a piece from a system font, or as a letter when the font has no chess symbols."""
    font = pygame.font.SysFont("segoeuisymbol,dejavusans,applesymbols,freeserif", int(size * 0.74))
    symbol = GLYPHS[piece.lower()]
    if not font.metrics(symbol) or font.metrics(symbol)[0] is None:
        font, symbol = pygame.font.Font(None, size), piece.upper()
    fill, edge = (IVORY, INK) if piece.isupper() else (INK, IVORY)
    surface = pygame.Surface((size, size), pygame.SRCALPHA)
    outline, body = font.render(symbol, True, edge), font.render(symbol, True, fill)
    ink = body.get_bounding_rect()
    x, y = (size - ink.width) // 2 - ink.x, (size - ink.height) // 2 - ink.y
    width = max(1, size // 40)
    for dx in (-width, 0, width):
        for dy in (-width, 0, width):
            surface.blit(outline, (x + dx, y + dy))
    surface.blit(body, (x, y))
    return surface


class Button:
    def __init__(self, rect, text, action, primary=False):
        self.rect = pygame.Rect(rect)
        self.text = text
        self.action = action
        self.primary = primary

    def draw(self, surface, font, mouse):
        hovered = self.rect.collidepoint(mouse)
        if self.primary:
            fill, ink = ((37, 75, 56) if hovered else FELT), IVORY
        else:
            fill, ink = (HAIRLINE if hovered else RAISED), INK
        pygame.draw.rect(surface, fill, self.rect, border_radius=8)
        text = font.render(self.text, True, ink)
        surface.blit(text, text.get_rect(center=self.rect.center))


class ChessGUI:
    def __init__(self):
        pygame.init()
        self.screen = pygame.display.set_mode((WIDTH, HEIGHT))
        pygame.display.set_caption("Chess")
        interface = "segoeui,helveticaneue,dejavusans,arial"
        self.small = pygame.font.SysFont(interface, 14)
        self.body = pygame.font.SysFont(interface, 16)
        self.title = pygame.font.SysFont(interface, 26)
        letters = 'pnbrqkPNBRQK'
        self.images = {p: draw_piece(p, SQUARE) for p in letters}
        self.small_images = {p: draw_piece(p, 22) for p in letters}
        self.sounds = self.load_sounds()

        self.board = ChessBoard()
        self.difficulty = "2"
        self.human_vs_human = False
        self.flipped = False
        self.message = ""
        self.pool = ThreadPoolExecutor(max_workers=1)

        half, gap, top = 122, 8, HEIGHT - MARGIN - 3 * 36 - 2 * 8
        right = CONTENT_X + half + gap
        self.mode_button = Button((CONTENT_X, top + 44, half, 36), "", self.toggle_mode)
        self.difficulty_button = Button((right, top + 44, half, 36), "", self.change_difficulty)
        self.buttons = [
            Button((CONTENT_X, top, half, 36), "New game", self.new_game, primary=True),
            Button((right, top, half, 36), "Flip board", self.flip_board),
            self.mode_button,
            self.difficulty_button,
            Button((CONTENT_X, top + 88, half, 36), "Save", self.save_game),
            Button((right, top + 88, half, 36), "Load", self.load_game),
        ]
        self.new_game()

    @staticmethod
    def load_sounds():
        if not pygame.mixer.get_init():  # no audio device
            return {}
        folder = os.path.join(HERE, "sounds")
        return {name: pygame.mixer.Sound(os.path.join(folder, name + ".wav"))
                for name in ("move", "capture", "check", "game_over")}

    def play(self, name):
        if name in self.sounds:
            self.sounds[name].play()

    # Game state

    def start(self, fen=Game.default_fen, moves=(), clocks=(START_SECONDS, START_SECONDS)):
        self.game = Game(fen)
        self.moves = list(moves)
        self.clocks = {"w": clocks[0], "b": clocks[1]}
        self.selected = None
        self.targets = []
        self.pending = None  # the computer's move while it is being worked out
        self.after_change()

    def after_change(self):
        self.board.update(self.game.get_fen())
        self.status = self.game.status
        self.timed_out = min(self.clocks.values()) <= 0
        self.game_over = self.timed_out or self.status in (Game.CHECKMATE, Game.STALEMATE)
        self.update_captures()
        if not self.game_over and not self.human_vs_human and self.game.state.player == 'b':
            self.pending = self.pool.submit(select_ai_move, self.game.get_fen(), self.difficulty)
            self.waited = 0

    def new_game(self):
        self.message = ""
        self.start()

    def flip_board(self):
        self.flipped = not self.flipped

    def change_difficulty(self):
        self.difficulty = {"1": "2", "2": "3", "3": "1"}[self.difficulty]

    def toggle_mode(self):
        self.human_vs_human = not self.human_vs_human
        self.new_game()

    def update_captures(self):
        on_board = self.board.pieces()
        self.captured = {"w": [], "b": []}  # what each side has taken
        for piece in 'qrbnp':
            count = START_COUNT[piece]
            self.captured["w"] += [piece] * (count - on_board.count(piece))
            self.captured["b"] += [piece.upper()] * (count - on_board.count(piece.upper()))
        self.scores = {side: sum(PIECE_VALUES[p.lower()] for p in taken) for side, taken in self.captured.items()}

    def make_move(self, move):
        row, col = square_position(move[2:4])
        capture = self.board.data[row][col] != ' '
        self.game.apply_move(move)
        self.moves.append(move)
        self.message = ""
        self.selected, self.targets = None, []
        self.after_change()
        self.play("game_over" if self.game_over else "check" if self.status == Game.CHECK
                  else "capture" if capture else "move")

    def save_game(self):
        lines = [self.game.get_fen(), self.difficulty, ','.join(self.moves),
                 f"{self.clocks['w']},{self.clocks['b']}", str(int(self.human_vs_human))]
        try:
            with open(SAVE_FILE, "w", encoding="utf-8") as f:
                f.write('\n'.join(lines) + '\n')
            self.message = "Game saved"
        except OSError as error:
            self.message = f"Could not save: {error.strerror}"

    def load_game(self):
        try:
            with open(SAVE_FILE, encoding="utf-8") as f:
                fen, difficulty, moves, clocks, mode = f.read().splitlines()[:5]
            white, black = map(float, clocks.split(','))
            Game(fen).status  # raises on a damaged position
            DIFFICULTIES[difficulty]
            mode = bool(int(mode))
        except FileNotFoundError:
            self.message = "No saved game yet"
            return
        except Exception:  # Chessnut raises many different errors for a bad position
            self.message = "The saved game is damaged"
            return
        self.difficulty, self.human_vs_human = difficulty, mode
        self.start(fen, [m for m in moves.split(',') if m], (white, black))
        self.message = "Game loaded"

    def update(self, dt):
        if self.moves and not self.game_over:
            side = self.game.state.player
            self.clocks[side] = max(0, self.clocks[side] - dt)
            if not self.clocks[side]:
                self.timed_out = self.game_over = True
                self.pending = None
                self.play("game_over")
        if self.pending:
            self.waited += dt
            if self.waited >= AI_DELAY and self.pending.done():
                move, self.pending = self.pending.result(), None
                self.make_move(move)

    # Input

    def click(self, pos):
        for button in self.buttons:
            if button.rect.collidepoint(pos):
                button.action()
                return
        x, y = pos[0] - MARGIN, pos[1] - MARGIN
        if self.game_over or self.pending or not (0 <= x < BOARD and 0 <= y < BOARD):
            return
        row, col = y // SQUARE, x // SQUARE
        if self.flipped:
            row, col = 7 - row, 7 - col

        name = square_name(row, col)
        matching = [m for m in self.targets if m[2:4] == name]
        if matching:
            # shortcut: a pawn always becomes a queen; add a picker if players want other pieces
            self.make_move(next((m for m in matching if m.endswith('q')), matching[0]))
            return
        piece = self.board.data[row][col]
        if piece != ' ' and piece.isupper() == (self.game.state.player == 'w'):
            self.selected = (row, col)
            self.targets = self.game.get_moves(idx_list=[row * 8 + col])
        else:
            self.selected, self.targets = None, []

    # Drawing

    def square_rect(self, row, col):
        if self.flipped:
            row, col = 7 - row, 7 - col
        return pygame.Rect(MARGIN + col * SQUARE, MARGIN + row * SQUARE, SQUARE, SQUARE)

    def tint(self, rect, color, alpha):
        layer = pygame.Surface(rect.size, pygame.SRCALPHA)
        layer.fill((*color, alpha))
        self.screen.blit(layer, rect)

    def text(self, font, value, color, x, y, right=False):
        surface = font.render(value, True, color)
        self.screen.blit(surface, surface.get_rect(**{"topright" if right else "topleft": (x, y)}))

    def draw_board(self):
        pygame.draw.rect(self.screen, TABLE, (0, 0, PANEL_X, HEIGHT))
        last = [square_position(self.moves[-1][i:i + 2]) for i in (0, 2)] if self.moves else []
        for row in range(8):
            for col in range(8):
                rect = self.square_rect(row, col)
                light = (row + col) % 2 == 0
                pygame.draw.rect(self.screen, LIGHT_SQUARE if light else DARK_SQUARE, rect)
                if (row, col) in last:
                    self.tint(rect, (214, 170, 60), 110)
                if (row, col) == self.selected:
                    self.tint(rect, FELT, 150)
                piece = self.board.data[row][col]
                if piece != ' ':
                    self.screen.blit(self.images[piece], rect)
        for move in self.targets:
            row, col = square_position(move[2:4])
            rect = self.square_rect(row, col)
            if self.board.data[row][col] != ' ':
                pygame.draw.rect(self.screen, FELT, rect, 4)
            else:
                pygame.draw.circle(self.screen, FELT, rect.center, 9)
        for i in range(8):
            rank, file = (i + 1, 7 - i) if self.flipped else (8 - i, i)
            label = self.small.render(str(rank), True, LIGHT_SQUARE)
            self.screen.blit(label, label.get_rect(center=(MARGIN // 2, MARGIN + i * SQUARE + SQUARE // 2)))
            label = self.small.render(chr(97 + file), True, LIGHT_SQUARE)
            self.screen.blit(label, label.get_rect(center=(MARGIN + i * SQUARE + SQUARE // 2, HEIGHT - MARGIN // 2)))

    def headline(self):
        side, other = ("White", "Black") if self.game.state.player == 'w' else ("Black", "White")
        if self.timed_out:
            return f"{other} wins on time"
        if self.status == Game.CHECKMATE:
            return f"Checkmate, {other} wins"
        if self.status == Game.STALEMATE:
            return "Draw by stalemate"
        if self.status == Game.CHECK:
            return f"{side} is in check"
        return f"{side} to move"

    def draw_player(self, side, y):
        name = "White" if side == 'w' else "Computer" if not self.human_vs_human else "Black"
        active = side == self.game.state.player and not self.game_over
        if active:
            pygame.draw.rect(self.screen, FELT, (CONTENT_X - 12, y + 2, 3, 20))
        self.text(self.body, name, INK if active else INK_SECONDARY, CONTENT_X, y)
        minutes, seconds = divmod(int(self.clocks[side]), 60)
        self.text(self.body, f"{minutes}:{seconds:02}", INK if active else INK_SECONDARY, CONTENT_RIGHT, y, right=True)
        for i, piece in enumerate(self.captured[side]):
            self.screen.blit(self.small_images[piece], (CONTENT_X + i * 13 - 4, y + 24))
        if self.scores[side]:
            self.text(self.small, str(self.scores[side]), INK_SECONDARY, CONTENT_RIGHT, y + 26, right=True)

    def draw_score_sheet(self, top, bottom):
        self.text(self.small, "White", INK_SECONDARY, CONTENT_X + 40, top)
        self.text(self.small, "Black", INK_SECONDARY, CONTENT_X + 148, top)
        rows = [self.moves[i:i + 2] for i in range(0, len(self.moves), 2)]
        visible = (bottom - top - 24) // 24
        first = max(0, len(rows) - visible)
        for line in range(visible):
            y = top + 24 + line * 24
            pygame.draw.line(self.screen, HAIRLINE, (CONTENT_X, y), (CONTENT_RIGHT, y))
            if first + line < len(rows):
                self.text(self.small, str(first + line + 1), INK_SECONDARY, CONTENT_X + 24, y + 3, right=True)
                for i, move in enumerate(rows[first + line]):
                    self.text(self.small, f"{move[:2]} {move[2:4]}{' =Q' if len(move) == 5 else ''}",
                              INK, CONTENT_X + 40 + i * 108, y + 3)

    def draw(self):
        self.screen.fill(PAPER)
        self.draw_board()
        self.text(self.title, self.headline(), INK, CONTENT_X, 20)
        note = self.message or ("Thinking" if self.pending else "")
        self.text(self.small, note, INK_SECONDARY, CONTENT_X, 56)
        sides = "wb" if self.flipped else "bw"  # same order as on the board
        self.draw_player(sides[0], 88)
        self.draw_player(sides[1], 148)
        self.draw_score_sheet(212, self.buttons[0].rect.top - 16)
        self.mode_button.text = "Two players" if self.human_vs_human else "vs computer"
        self.difficulty_button.text = f"Level: {DIFFICULTIES[self.difficulty].lower()}"
        for button in self.buttons:
            button.draw(self.screen, self.body, pygame.mouse.get_pos())
        pygame.display.flip()

    def run(self):
        keys = {pygame.K_n: self.new_game, pygame.K_f: self.flip_board,
                pygame.K_s: self.save_game, pygame.K_l: self.load_game}
        clock = pygame.time.Clock()
        running = True
        while running:
            for event in pygame.event.get():
                if event.type == pygame.QUIT:
                    running = False
                elif event.type == pygame.KEYDOWN and event.key in keys:
                    keys[event.key]()
                elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                    self.click(event.pos)
            self.update(clock.tick(60) / 1000)
            self.draw()
        self.pool.shutdown(cancel_futures=True)
        pygame.quit()


if __name__ == "__main__":
    ChessGUI().run()
