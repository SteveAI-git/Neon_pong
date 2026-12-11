import unittest

import pygame

from main import (
    HEIGHT,
    PADDLE_HEIGHT,
    Paddle,
    Ball,
    PongGame,
    GameState,
    RIFT_MAX,
    STARTING_LIVES,
    WIDTH,
    clamp,
)


class PaddleTests(unittest.TestCase):
    def test_movement_is_clamped_inside_arena(self):
        paddle = Paddle(20, HEIGHT - PADDLE_HEIGHT - 24)
        paddle.move(1000, 1.0)
        self.assertEqual(paddle.y, HEIGHT - 24 - PADDLE_HEIGHT)

    def test_rift_activation_requires_full_charge(self):
        paddle = Paddle(20, 100)
        paddle.add_rift(50)
        self.assertFalse(paddle.activate_rift())
        paddle.add_rift(RIFT_MAX)
        self.assertTrue(paddle.activate_rift())
        self.assertEqual(paddle.rift, 0)
        self.assertGreater(paddle.rift_time, 0)

class BallTests(unittest.TestCase):
    def test_reset_places_ball_at_center_and_moving(self):
        ball = Ball(WIDTH // 2, HEIGHT // 2)
        ball.reset(1)
        self.assertEqual(ball.x, WIDTH // 2)
        self.assertEqual(ball.y, HEIGHT // 2)
        self.assertGreater(ball.vx, 0)

    def test_paddle_bounce_reverses_horizontal_direction(self):
        paddle = Paddle(56, HEIGHT // 2 - PADDLE_HEIGHT // 2)
        ball = Ball(WIDTH // 2, HEIGHT // 2, vx=-430)
        ball.bounce_from_paddle(paddle)
        self.assertGreater(ball.vx, 0)


class UtilityTests(unittest.TestCase):
    def test_clamp(self):
        self.assertEqual(clamp(-5, 0, 10), 0)
        self.assertEqual(clamp(15, 0, 10), 10)
        self.assertEqual(clamp(7, 0, 10), 7)


class AIAndMenuTests(unittest.TestCase):
    def test_ai_keeps_moving_during_rift_echo(self):
        game = PongGame()
        game.state = GameState.PLAYING
        game.mode_two_player = False
        game.right.y = 100
        game.right.rift_time = 5.0
        game.ball.y = 500

        game.update_paddles(0.1)

        self.assertGreater(game.right.y, 100)

    def test_ai_difficulty_changes_movement_profile(self):
        game = PongGame()
        game.state = GameState.PLAYING
        game.mode_two_player = False
        game.right.y = 200
        game.ball.y = 500

        game.ai_difficulty = "Easy"
        game.update_paddles(0.1)
        easy_y = game.right.y

        game.right.y = 200
        game.ai_difficulty = "Hard"
        game.update_paddles(0.1)

        self.assertGreater(game.right.y, easy_y)

    def test_lives_end_match(self):
        game = PongGame()
        game.left_lives = STARTING_LIVES
        game.right_lives = 1
        game.finish_point(1)
        self.assertEqual(game.right_lives, 1)
        game.right_lives = 0
        game.finish_point(1)
        self.assertEqual(game.state, GameState.GAME_OVER)


if __name__ == "__main__":
    pygame.init()
    unittest.main()
