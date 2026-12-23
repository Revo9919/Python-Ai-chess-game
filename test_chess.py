"""Run with: python -m unittest"""

import os
import tempfile
import unittest

os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

import ChessGUI
from ChessGame import select_ai_move


class ComputerMoves(unittest.TestCase):
    def test_every_level_answers_the_position_it_is_given(self):
        fen = "4k3/8/8/8/8/8/8/4K3 b - - 0 1"
        for level in "123":
            self.assertEqual(select_ai_move(fen, level)[:2], "e8")

    def test_hard_sees_the_recapture_that_medium_misses(self):
        fen = "3rk3/8/8/3p4/8/8/8/3QK3 w - - 0 1"  # the pawn is protected
        self.assertEqual(select_ai_move(fen, "2"), "d1d5")
        self.assertNotEqual(select_ai_move(fen, "3"), "d1d5")

    def test_hard_finds_mate_and_avoids_stalemate(self):
        self.assertEqual(select_ai_move("6k1/5ppp/8/8/8/8/8/R3K3 w - - 0 1", "3"), "a1a8")
        self.assertNotEqual(select_ai_move("7k/8/6K1/8/8/8/5Q2/8 w - - 0 1", "3"), "f2f7")

    def test_no_moves(self):
        self.assertIsNone(select_ai_move("7k/5Q2/6K1/8/8/8/8/8 b - - 0 1", "3"))


class Window(unittest.TestCase):
    def setUp(self):
        self.gui = ChessGUI.ChessGUI()

    def tearDown(self):
        self.gui.pool.shutdown()

    def click(self, square):
        row, col = ChessGUI.square_position(square)
        self.gui.click(self.gui.square_rect(row, col).center)

    def test_computer_replies_to_the_move_on_the_board(self):
        self.click("e2"); self.click("e4")
        self.gui.pending.result()
        self.gui.update(1)
        self.assertEqual(len(self.gui.moves), 2)
        self.assertEqual(self.gui.game.state.player, "w")
        self.assertLess(self.gui.clocks["b"], ChessGUI.START_SECONDS)

    def test_promotion_and_flipped_board(self):
        self.gui.human_vs_human = True
        self.gui.start("8/P6k/8/8/8/8/8/K7 w - - 0 1")
        self.gui.flip_board()
        self.click("a7"); self.click("a8")
        self.assertEqual(self.gui.board.data[0][0], "Q")

    def test_time_runs_out(self):
        self.gui.human_vs_human = True
        self.click("e2"); self.click("e4")
        self.gui.update(ChessGUI.START_SECONDS)
        self.assertEqual(self.gui.headline(), "White wins on time")

    def test_save_load_and_damaged_file(self):
        with tempfile.TemporaryDirectory() as folder:
            ChessGUI.SAVE_FILE = os.path.join(folder, "game.txt")
            self.gui.toggle_mode()
            self.click("e2"); self.click("e4")
            self.gui.save_game()
            fen = self.gui.game.get_fen()
            self.gui.new_game()
            self.gui.load_game()
            self.assertEqual((self.gui.game.get_fen(), self.gui.moves), (fen, ["e2e4"]))
            with open(ChessGUI.SAVE_FILE, "w") as f:
                f.write("nonsense\n9\n\n1,1\n0\n")
            self.gui.load_game()
            self.assertEqual(self.gui.message, "The saved game is damaged")
            self.assertEqual(self.gui.game.get_fen(), fen)


if __name__ == "__main__":
    unittest.main()
