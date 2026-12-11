"""Neon Rift Pong - a polished, feature-rich pygame game."""

from __future__ import annotations

import math
import random
import sys
from dataclasses import dataclass
from enum import Enum
from typing import Iterable

import pygame

pygame.init()
_display_info = pygame.display.Info()
WIDTH = min(1280, max(720, _display_info.current_w - 120))
HEIGHT = min(720, max(500, _display_info.current_h - 100))
FPS = 60
STARTING_LIVES = 3
PADDLE_WIDTH, PADDLE_HEIGHT = 16, 112
BALL_SIZE = 15
PADDLE_SPEED = 540
BALL_SPEED = 430
RIFT_MAX = 100
RIFT_COST = 100
RIFT_DURATION = 5.0


def clamp(value: float, low: float, high: float) -> float:
    return max(low, min(high, value))


class GameState(Enum):
    MENU = "menu"
    PLAYING = "playing"
    PAUSED = "paused"
    GAME_OVER = "game_over"


@dataclass
class Paddle:
    x: float
    y: float
    width: int = PADDLE_WIDTH
    height: int = PADDLE_HEIGHT
    rift: float = 0.0
    rift_time: float = 0.0
    color: tuple[int, int, int] = (66, 220, 255)

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(round(self.x), round(self.y), self.width, self.height)

    def move(self, amount: float, dt: float) -> None:
        self.y = clamp(self.y + amount * dt, 24, HEIGHT - 24 - self.height)

    def add_rift(self, amount: float = 25.0) -> None:
        self.rift = clamp(self.rift + amount, 0.0, RIFT_MAX)

    def activate_rift(self) -> bool:
        if self.rift < RIFT_COST:
            return False
        self.rift = 0.0
        self.rift_time = RIFT_DURATION
        return True

    def update(self, dt: float) -> None:
        self.rift_time = max(0.0, self.rift_time - dt)

    def echo_rects(self) -> Iterable[pygame.Rect]:
        if self.rift_time <= 0:
            return ()
        return tuple(
            pygame.Rect(
                round(self.x),
                round(clamp(self.y + offset, 24, HEIGHT - 24 - self.height)),
                self.width,
                self.height,
            )
            for offset in (-88, 88)
        )


@dataclass
class Ball:
    x: float
    y: float
    radius: int = BALL_SIZE
    vx: float = BALL_SPEED
    vy: float = 0.0
    trail: list[tuple[int, int]] | None = None

    def __post_init__(self) -> None:
        if self.trail is None:
            self.trail = []

    @property
    def rect(self) -> pygame.Rect:
        return pygame.Rect(
            round(self.x - self.radius),
            round(self.y - self.radius),
            self.radius * 2,
            self.radius * 2,
        )

    def reset(self, direction: int = 1) -> None:
        self.x = WIDTH // 2
        self.y = HEIGHT // 2
        angle = random.uniform(-0.48, 0.48)
        speed = BALL_SPEED
        self.vx = direction * speed * math.cos(angle)
        self.vy = speed * math.sin(angle)
        self.trail = []

    def update(self, dt: float) -> None:
        self.trail.insert(0, (round(self.x), round(self.y)))
        if len(self.trail) > 12:
            self.trail.pop()
        self.x += self.vx * dt
        self.y += self.vy * dt
        if self.y - self.radius <= 24:
            self.y = 24 + self.radius
            self.vy = abs(self.vy)
        elif self.y + self.radius >= HEIGHT - 24:
            self.y = HEIGHT - 24 - self.radius
            self.vy = -abs(self.vy)

    def bounce_from_paddle(self, paddle: Paddle) -> None:
        relative = (self.y - (paddle.y + paddle.height / 2)) / (paddle.height / 2)
        relative = clamp(relative, -1.0, 1.0)
        direction = 1 if paddle.x < WIDTH / 2 else -1
        angle = relative * 1.05
        speed = min(math.hypot(self.vx, self.vy) * 1.055, 780)
        self.vx = direction * abs(speed * math.cos(angle))
        self.vy = speed * math.sin(angle)


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    color: tuple[int, int, int]

    def update(self, dt: float) -> None:
        self.x += self.vx * dt
        self.y += self.vy * dt
        self.vy += 160 * dt
        self.life -= dt


class PongGame:
    def __init__(self) -> None:
        pygame.display.set_caption("Neon Rift Pong")
        self.screen = pygame.display.set_mode(
            (WIDTH, HEIGHT),
            pygame.RESIZABLE,
        )
        self.clock = pygame.time.Clock()
        self.font = pygame.font.SysFont("Segoe UI", 38, bold=True)
        self.big_font = pygame.font.SysFont("Segoe UI", 76, bold=True)
        self.small_font = pygame.font.SysFont("Segoe UI", 22)
        self.mode_two_player = False
        self.ai_difficulty = "Medium"
        self.ai_target_error = 0.0
        self.ai_reaction_timer = 0.0
        self.state = GameState.MENU
        self.left_score = 0
        self.right_score = 0
        self.left_lives = STARTING_LIVES
        self.right_lives = STARTING_LIVES
        self.left = Paddle(56, HEIGHT // 2 - PADDLE_HEIGHT // 2)
        self.right = Paddle(
            WIDTH - 56 - PADDLE_WIDTH,
            HEIGHT // 2 - PADDLE_HEIGHT // 2,
            color=(255, 99, 219),
        )
        self.ball = Ball(WIDTH // 2, HEIGHT // 2)
        self.ball.reset(random.choice((-1, 1)))
        self.particles: list[Particle] = []
        self.countdown = 0.0
        self.pause_quit_rect: pygame.Rect | None = None
        self.mode_rects: dict[str, pygame.Rect] = {}
        self.difficulty_rects: dict[str, pygame.Rect] = {}
        self.menu_start_rect: pygame.Rect | None = None

    def reset_match(self) -> None:
        self.left_score = 0
        self.right_score = 0
        self.left_lives = STARTING_LIVES
        self.right_lives = STARTING_LIVES
        self.left = Paddle(56, HEIGHT // 2 - PADDLE_HEIGHT // 2)
        self.right = Paddle(
            WIDTH - 56 - PADDLE_WIDTH,
            HEIGHT // 2 - PADDLE_HEIGHT // 2,
            color=(255, 99, 219),
        )
        self.ball = Ball(WIDTH // 2, HEIGHT // 2)
        self.ball.reset(random.choice((-1, 1)))
        self.particles.clear()
        self.countdown = 0.75
        self.state = GameState.PLAYING


    def spawn_particles(
        self,
        x: float,
        y: float,
        color: tuple[int, int, int],
        count: int = 18,
    ) -> None:
        for _ in range(count):
            angle = random.uniform(0, math.tau)
            speed = random.uniform(40, 210)
            self.particles.append(
                Particle(
                    x,
                    y,
                    math.cos(angle) * speed,
                    math.sin(angle) * speed,
                    random.uniform(0.35, 0.75),
                    color,
                )
            )

    def handle_events(self) -> bool:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return False
            if event.type == pygame.VIDEORESIZE:
                global WIDTH, HEIGHT
                WIDTH = max(720, event.w)
                HEIGHT = max(500, event.h)
                self.screen = pygame.display.set_mode((WIDTH, HEIGHT), pygame.RESIZABLE)
                self.left.x = 56
                self.left.y = clamp(self.left.y, 24, HEIGHT - 24 - self.left.height)
                self.right.x = WIDTH - 56 - PADDLE_WIDTH
                self.right.y = clamp(self.right.y, 24, HEIGHT - 24 - self.right.height)
                self.ball.x = clamp(self.ball.x, 24, WIDTH - 24)
            if event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                if self.state == GameState.MENU:
                    for name, rect in self.mode_rects.items():
                        if rect.collidepoint(event.pos):
                            self.mode_two_player = name == "Two Player"
                    for name, rect in self.difficulty_rects.items():
                        if rect.collidepoint(event.pos):
                            self.ai_difficulty = name
                    if self.menu_start_rect is not None and self.menu_start_rect.collidepoint(event.pos):
                        self.reset_match()
                if (
                    self.state == GameState.PAUSED
                    and self.pause_quit_rect is not None
                    and self.pause_quit_rect.collidepoint(event.pos)
                ):
                    return False
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    if self.state == GameState.PLAYING:
                        self.state = GameState.PAUSED
                    elif self.state == GameState.PAUSED:
                        self.state = GameState.PLAYING
                    elif self.state == GameState.GAME_OVER:
                        self.state = GameState.MENU
                elif event.key == pygame.K_q and self.state == GameState.PAUSED:
                    return False
                elif event.key == pygame.K_RETURN:
                    if self.state in (GameState.MENU, GameState.GAME_OVER):
                        self.reset_match()
                elif event.key in (pygame.K_a, pygame.K_d) and self.state == GameState.MENU:
                    self.mode_two_player = event.key == pygame.K_d
                elif event.key == pygame.K_1 and self.state == GameState.MENU:
                    self.ai_difficulty = "Easy"
                elif event.key == pygame.K_2 and self.state == GameState.MENU:
                    self.ai_difficulty = "Medium"
                elif event.key == pygame.K_3 and self.state == GameState.MENU:
                    self.ai_difficulty = "Hard"
                elif event.key == pygame.K_e and self.state == GameState.PLAYING:
                    if self.left.activate_rift():
                        self.spawn_particles(
                            self.left.x + PADDLE_WIDTH,
                            self.left.y + PADDLE_HEIGHT / 2,
                            self.left.color,
                            24,
                        )
                elif event.key in (pygame.K_SLASH, pygame.K_RSHIFT) and self.state == GameState.PLAYING:
                    if self.mode_two_player and self.right.activate_rift():
                        self.spawn_particles(
                            self.right.x,
                            self.right.y + PADDLE_HEIGHT / 2,
                            self.right.color,
                            24,
                        )
        return True

    def update_paddles(self, dt: float) -> None:
        keys = pygame.key.get_pressed()
        if keys[pygame.K_w]:
            self.left.move(-PADDLE_SPEED, dt)
        if keys[pygame.K_s]:
            self.left.move(PADDLE_SPEED, dt)

        if self.mode_two_player:
            if keys[pygame.K_UP]:
                self.right.move(-PADDLE_SPEED, dt)
            if keys[pygame.K_DOWN]:
                self.right.move(PADDLE_SPEED, dt)
        else:
            difficulty_settings = {
                "Easy": (0.48, 48.0, 1.0),
                "Medium": (0.68, 26.0, 0.62),
                "Hard": (0.84, 10.0, 0.38),
            }
            speed_factor, error_range, reaction_time = difficulty_settings[self.ai_difficulty]
            self.ai_reaction_timer -= dt
            if self.ai_reaction_timer <= 0:
                self.ai_target_error = random.uniform(-error_range, error_range)
                self.ai_reaction_timer = reaction_time
            target = self.ball.y - PADDLE_HEIGHT / 2 + self.ai_target_error
            if abs(target - self.right.y) > 8:
                direction = 1 if target > self.right.y else -1
                self.right.move(direction * PADDLE_SPEED * speed_factor, dt)
            if self.right.rift >= RIFT_COST and random.random() < 0.012:
                self.right.activate_rift()
                self.spawn_particles(
                    self.right.x,
                    self.right.y + PADDLE_HEIGHT / 2,
                    self.right.color,
                    24,
                )

        self.left.update(dt)
        self.right.update(dt)

    def check_paddle_collisions(self) -> None:
        if self.ball.rect.colliderect(self.left.rect) and self.ball.vx < 0:
            self.ball.x = self.left.x + self.left.width + self.ball.radius
            self.ball.bounce_from_paddle(self.left)
            self.left.add_rift(25)
            self.spawn_particles(self.ball.x, self.ball.y, self.left.color)
        elif self.ball.rect.colliderect(self.right.rect) and self.ball.vx > 0:
            self.ball.x = self.right.x - self.ball.radius
            self.ball.bounce_from_paddle(self.right)
            self.right.add_rift(25)
            self.spawn_particles(self.ball.x, self.ball.y, self.right.color)

        for paddle in (self.left, self.right):
            if paddle.rift_time <= 0:
                continue
            for echo in paddle.echo_rects():
                if self.ball.rect.colliderect(echo):
                    paddle_direction = 1 if paddle.x < WIDTH / 2 else -1
                    moving_toward_echo = (
                        paddle_direction > 0 and self.ball.vx < 0
                    ) or (
                        paddle_direction < 0 and self.ball.vx > 0
                    )
                    if moving_toward_echo:
                        self.ball.bounce_from_paddle(paddle)
                        self.spawn_particles(self.ball.x, self.ball.y, paddle.color, 10)

    def update(self, dt: float) -> None:
        if self.state != GameState.PLAYING:
            return
        if self.countdown > 0:
            self.countdown -= dt
            return

        self.update_paddles(dt)
        self.ball.update(dt)
        self.check_paddle_collisions()

        if self.ball.x < -self.ball.radius:
            self.right_score += 1
            self.left_lives = max(0, self.left_lives - 1)
            self.spawn_particles(WIDTH // 2, self.ball.y, self.right.color, 38)
            self.finish_point(-1)
        elif self.ball.x > WIDTH + self.ball.radius:
            self.left_score += 1
            self.right_lives = max(0, self.right_lives - 1)
            self.spawn_particles(WIDTH // 2, self.ball.y, self.left.color, 38)
            self.finish_point(1)

        for particle in self.particles:
            particle.update(dt)
        self.particles = [particle for particle in self.particles if particle.life > 0]

    def finish_point(self, direction: int) -> None:
        if self.left_lives <= 0 or self.right_lives <= 0:
            self.state = GameState.GAME_OVER
        else:
            self.ball.reset(direction)
            self.countdown = 0.75

    def draw_center_text(
        self,
        text: str,
        y: int,
        font: pygame.font.Font,
        color: tuple[int, int, int],
    ) -> None:
        surface = font.render(text, True, color)
        rect = surface.get_rect(center=(WIDTH // 2, y))
        self.screen.blit(surface, rect)

    def draw_background(self, show_arena: bool) -> None:
        self.screen.fill((5, 8, 24))
        if not show_arena:
            time_ms = pygame.time.get_ticks()
            for radius in (92, 150, 210, 270):
                pulse = 1 + 0.035 * math.sin(time_ms * 0.0018 + radius)
                center = (WIDTH // 2, HEIGHT // 2 - 35)
                glow = pygame.Surface((radius * 2 + 30, radius * 2 + 30), pygame.SRCALPHA)
                ball_glow = pygame.Surface((44, 44), pygame.SRCALPHA)
                pygame.draw.circle(
                    ball_glow,
                    (255, 225, 135, 55),
                    (22, 22),
                    22,
                )
                self.screen.blit(
                    ball_glow,
                    (round(self.ball.x) - 22, round(self.ball.y) - 22),
                )
                pygame.draw.circle(
                    glow,
                    (72, 112, 205, 18),
                    (glow.get_width() // 2, glow.get_height() // 2),
                    int(radius * pulse),
                    2,
                )
                self.screen.blit(
                    glow,
                    (center[0] - glow.get_width() // 2, center[1] - glow.get_height() // 2),
                )

            horizon = HEIGHT // 2 + 100
            for offset in range(-WIDTH, WIDTH, 38):
                pygame.draw.line(
                    self.screen,
                    (22, 42, 82),
                    (WIDTH // 2 + offset, 24),
                    (WIDTH // 2 + offset // 3, horizon),
                    1,
                )
            for y in range(horizon, HEIGHT - 18, 24):
                pygame.draw.line(
                    self.screen,
                    (20, 38, 78),
                    (24, y),
                    (WIDTH - 24, y),
                    1,
                )
        for y in range(24, HEIGHT - 24, 4):
            shade = 12 + int(7 * (1 + math.sin(y * 0.028)))
            pygame.draw.line(
                self.screen,
                (shade, shade + 8, shade + 28),
                (24, y),
                (WIDTH - 24, y),
            )

        if show_arena:
            pygame.draw.rect(
                self.screen,
                (55, 67, 122),
                (24, 24, WIDTH - 48, HEIGHT - 48),
                2,
                border_radius=18,
            )
            inner = pygame.Rect(30, 30, WIDTH - 60, HEIGHT - 60)
            pygame.draw.rect(
                self.screen,
                (18, 34, 74),
                inner,
                1,
                border_radius=14,
            )
            center_x = WIDTH // 2
            for radius in (44, 76):
                pygame.draw.circle(
                    self.screen,
                    (38, 48, 92),
                    (center_x, HEIGHT // 2),
                    radius,
                    1,
                )
            pygame.draw.line(
                self.screen,
                (98, 112, 174),
                (WIDTH // 2, 36),
                (WIDTH // 2, HEIGHT - 36),
                2,
            )

    def draw_rift_meter(self, paddle: Paddle, left: bool) -> None:
        meter_x = 36 if left else WIDTH - 236
        meter_y = HEIGHT - 16
        pygame.draw.rect(
            self.screen,
            (28, 34, 66),
            (meter_x, meter_y - 10, 200, 10),
            border_radius=5,
        )
        if paddle.rift > 0:
            fill_width = int(200 * paddle.rift / RIFT_MAX)
            pygame.draw.rect(
                self.screen,
                paddle.color,
                (meter_x, meter_y - 10, fill_width, 10),
                border_radius=5,
            )
        label = "E  RIFT" if left else "/  RIFT"
        if paddle.rift < RIFT_COST:
            label = f"{int(paddle.rift)}%"
        surface = self.small_font.render(label, True, paddle.color)
        self.screen.blit(surface, (meter_x, meter_y - 42))

    def draw(self) -> None:
        self.draw_background(self.state != GameState.MENU)
        if self.state == GameState.MENU:
            self.draw_menu()
        else:
            for paddle in (self.left, self.right):
                if paddle.rift_time > 0:
                    for echo in paddle.echo_rects():
                        echo_surface = pygame.Surface(
                            (echo.width, echo.height),
                            pygame.SRCALPHA,
                        )
                        echo_surface.fill((*paddle.color, 85))
                        self.screen.blit(echo_surface, echo)
                pygame.draw.rect(
                    self.screen,
                    paddle.color,
                    paddle.rect,
                    border_radius=8,
                )
                glow_rect = paddle.rect.inflate(10, 10)
                glow = pygame.Surface((glow_rect.width, glow_rect.height), pygame.SRCALPHA)
                pygame.draw.rect(
                    glow,
                    (*paddle.color, 38),
                    glow.get_rect(),
                    4,
                    border_radius=12,
                )
                self.screen.blit(glow, glow_rect)

            if len(self.ball.trail) > 1:
                for index, point in enumerate(self.ball.trail):
                    alpha = max(20, 180 - index * 15)
                    radius = max(2, self.ball.radius - index)
                    trail_surface = pygame.Surface(
                        (radius * 2, radius * 2),
                        pygame.SRCALPHA,
                    )
                    pygame.draw.circle(
                        trail_surface,
                        (255, 241, 164, alpha),
                        (radius, radius),
                        radius,
                    )
                    self.screen.blit(
                        trail_surface,
                        (point[0] - radius, point[1] - radius),
                    )

            pygame.draw.circle(
                self.screen,
                (255, 246, 188),
                (round(self.ball.x), round(self.ball.y)),
                self.ball.radius,
            )
            for particle in self.particles:
                if particle.life > 0:
                    pygame.draw.circle(
                        self.screen,
                        particle.color,
                        (round(particle.x), round(particle.y)),
                        3,
                    )

            left_score = self.big_font.render(
                str(self.left_score),
                True,
                self.left.color,
            )
            right_score = self.big_font.render(
                str(self.right_score),
                True,
                self.right.color,
            )
            self.screen.blit(left_score, (WIDTH // 2 - 150, 55))
            self.screen.blit(right_score, (WIDTH // 2 + 110, 55))
            self.draw_rift_meter(self.left, True)
            self.draw_rift_meter(self.right, False)
            for index in range(STARTING_LIVES):
                left_active = index < self.left_lives
                right_active = index < self.right_lives
                pygame.draw.circle(
                    self.screen,
                    self.left.color if left_active else (48, 54, 78),
                    (52 + index * 24, 78),
                    8,
                )
                pygame.draw.circle(
                    self.screen,
                    self.right.color if right_active else (48, 54, 78),
                    (WIDTH - 52 - index * 24, 78),
                    8,
                )
            if self.countdown > 0:
                self.draw_center_text(
                    "GET READY",
                    HEIGHT // 2,
                    self.big_font,
                    (255, 255, 255),
                )
            if self.state == GameState.PAUSED:
                self.draw_overlay("PAUSED", "Press ESC to resume")
            elif self.state == GameState.GAME_OVER:
                winner = "CYAN WINS" if self.right_lives <= 0 else "PINK WINS"
                self.draw_overlay(winner, "Press ENTER to play again")
        pygame.display.flip()

    def draw_menu(self) -> None:
        mouse = pygame.mouse.get_pos()
        panel = pygame.Rect(64, 34, WIDTH - 128, HEIGHT - 68)
        panel_glow = pygame.Surface((panel.width + 24, panel.height + 24), pygame.SRCALPHA)
        pygame.draw.rect(
            panel_glow,
            (63, 112, 190, 24),
            panel_glow.get_rect(),
            border_radius=26,
        )
        self.screen.blit(panel_glow, (panel.x - 12, panel.y - 12))
        pygame.draw.rect(self.screen, (10, 15, 38), panel, border_radius=22)
        pygame.draw.rect(self.screen, (67, 94, 158), panel, 2, border_radius=22)

        pygame.draw.rect(
            self.screen,
            (82, 220, 255),
            (panel.x + 20, panel.y + 18, 88, 4),
            border_radius=2,
        )
        pygame.draw.rect(
            self.screen,
            (255, 99, 219),
            (panel.right - 108, panel.y + 18, 88, 4),
            border_radius=2,
        )

        title_y = panel.y + 58
        title_neon = self.big_font.render("NEON", True, (82, 220, 255))
        title_rift = self.big_font.render("RIFT", True, (245, 248, 255))
        title_pong = self.big_font.render("PONG", True, (255, 112, 211))
        title_gap = 18
        combined_width = (
            title_neon.get_width()
            + title_gap
            + title_rift.get_width()
            + title_gap
            + title_pong.get_width()
        )
        title_x = WIDTH // 2 - combined_width // 2
        title_y_rect = title_neon.get_rect(topleft=(title_x, title_y))
        title_y_rect_shadow = title_y_rect.move(0, 3)
        title_rift_rect = title_rift.get_rect(
            topleft=(title_x + title_neon.get_width() + title_gap, title_y)
        )
        title_pong_rect = title_pong.get_rect(
            topleft=(
                title_x + title_neon.get_width() + title_gap + title_rift.get_width() + title_gap,
                title_y,
            )
        )
        shadow = self.big_font.render("NEON RIFT PONG", True, (18, 38, 82))
        self.screen.blit(shadow, shadow.get_rect(center=(WIDTH // 2, title_y + 4)))
        self.screen.blit(title_neon, title_y_rect_shadow)
        self.screen.blit(title_rift, title_rift_rect)
        self.screen.blit(title_pong, title_pong_rect)

        section_y = panel.y + 150
        left_label = self.small_font.render("GAME MODE", True, (166, 180, 216))
        right_label = self.small_font.render("AI DIFFICULTY", True, (166, 180, 216))
        left_center = panel.x + (panel.width // 4)
        right_center = panel.x + (panel.width * 3 // 4)
        self.screen.blit(left_label, left_label.get_rect(center=(left_center, section_y)))
        self.screen.blit(right_label, right_label.get_rect(center=(right_center, section_y)))

        mode_y = section_y + 24
        mode_width = min(220, (panel.width - 90) // 4)
        self.mode_rects = {
            "Solo": pygame.Rect(left_center - mode_width - 6, mode_y, mode_width, 62),
            "Two Player": pygame.Rect(left_center + 6, mode_y, mode_width, 62),
        }
        for name, rect in self.mode_rects.items():
            selected = (name == "Solo" and not self.mode_two_player) or (
                name == "Two Player" and self.mode_two_player
            )
            hovered = rect.collidepoint(mouse)
            fill = (34, 84, 112) if selected else ((24, 34, 70) if hovered else (18, 24, 52))
            border = (92, 220, 255) if selected else (67, 82, 136)
            pygame.draw.rect(self.screen, fill, rect, border_radius=14)
            pygame.draw.rect(self.screen, border, rect, 2, border_radius=14)
            label = self.small_font.render(name.upper(), True, (238, 246, 255))
            self.screen.blit(label, label.get_rect(center=rect.center))

        difficulty_names = ("Easy", "Medium", "Hard")
        difficulty_width = min(150, (panel.width - 100) // 6)
        difficulty_y = mode_y
        difficulty_start = right_center - (difficulty_width * 3 + 16) // 2
        self.difficulty_rects = {}
        for index, name in enumerate(difficulty_names):
            rect = pygame.Rect(
                difficulty_start + index * (difficulty_width + 8),
                difficulty_y,
                difficulty_width,
                62,
            )
            self.difficulty_rects[name] = rect
            selected = self.ai_difficulty == name
            hovered = rect.collidepoint(mouse)
            fill = (87, 55, 143) if selected else ((24, 34, 70) if hovered else (18, 24, 52))
            border = (203, 155, 255) if selected else (67, 82, 136)
            pygame.draw.rect(self.screen, fill, rect, border_radius=14)
            pygame.draw.rect(self.screen, border, rect, 2, border_radius=14)
            label = self.small_font.render(name.upper(), True, (238, 246, 255))
            self.screen.blit(label, label.get_rect(center=rect.center))

        power_y = section_y + 120
        power_panel = pygame.Rect(panel.x + 46, power_y, panel.width - 92, 108)
        pygame.draw.rect(self.screen, (12, 20, 48), power_panel, border_radius=16)
        pygame.draw.rect(self.screen, (64, 82, 137), power_panel, 2, border_radius=16)
        power_title = self.small_font.render("POWER-UP LAB", True, (166, 180, 216))
        self.screen.blit(power_title, power_title.get_rect(center=(WIDTH // 2, power_y + 22)))

        rift_card = pygame.Rect(
            power_panel.x + (power_panel.width - 286) // 2,
            power_y + 40,
            286,
            52,
        )
        pygame.draw.rect(self.screen, (18, 29, 66), rift_card, border_radius=12)
        pygame.draw.rect(self.screen, (82, 220, 255), rift_card, 1, border_radius=12)
        rift_name = self.small_font.render("RIFT", True, (82, 220, 255))
        rift_detail = self.small_font.render(
            "Charge 100%  •  E / /",
            True,
            (198, 207, 230),
        )
        name_rect = rift_name.get_rect(midleft=(rift_card.x + 18, rift_card.centery))
        detail_rect = rift_detail.get_rect(midright=(rift_card.right - 18, rift_card.centery))
        self.screen.blit(rift_name, name_rect)
        self.screen.blit(rift_detail, detail_rect)

        start_rect = pygame.Rect(
            WIDTH // 2 - 145,
            min(panel.bottom - 70, power_panel.bottom + 18),
            290,
            58,
        )
        self.menu_start_rect = start_rect
        pygame.draw.rect(self.screen, (54, 179, 185), start_rect, border_radius=12)
        pygame.draw.rect(self.screen, (125, 231, 216), start_rect, 2, border_radius=12)
        start = self.font.render("START GAME", True, (8, 20, 35))
        self.screen.blit(start, start.get_rect(center=start_rect.center))

    def draw_overlay(self, title: str, subtitle: str) -> None:
        overlay = pygame.Surface((WIDTH, HEIGHT), pygame.SRCALPHA)
        overlay.fill((4, 6, 18, 175))
        self.screen.blit(overlay, (0, 0))
        self.draw_center_text(
            title,
            HEIGHT // 2 - 28,
            self.big_font,
            (255, 255, 255),
        )
        self.draw_center_text(
            subtitle,
            HEIGHT // 2 + 48,
            self.font,
            (255, 221, 103),
        )
        self.pause_quit_rect = None
        if title == "PAUSED":
            quit_rect = pygame.Rect(WIDTH // 2 - 110, HEIGHT // 2 + 105, 220, 48)
            mouse = pygame.mouse.get_pos()
            hovered = quit_rect.collidepoint(mouse)
            quit_color = (255, 119, 175) if hovered else (198, 70, 132)
            pygame.draw.rect(
                self.screen,
                quit_color,
                quit_rect,
                border_radius=12,
            )
            pygame.draw.rect(
                self.screen,
                (255, 183, 215),
                quit_rect,
                2,
                border_radius=12,
            )
            quit_label = self.font.render("QUIT GAME", True, (255, 255, 255))
            self.screen.blit(
                quit_label,
                quit_label.get_rect(center=quit_rect.center),
            )
            self.pause_quit_rect = quit_rect

    def run(self) -> None:
        running = True
        while running:
            dt = min(self.clock.tick(FPS) / 1000.0, 0.034)
            running = self.handle_events()
            self.update(dt)
            self.draw()
        pygame.quit()


def main() -> None:
    PongGame().run()


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pygame.quit()
        sys.exit(0)
