import colorsys
import math
from dataclasses import dataclass

import pygame

from .config import CONFIG
from .interfaces import IRenderable, Position


@dataclass(frozen=True)
class ControlState:
    """@brief Unveränderlicher Zustand der aktuellen Eingabe."""

    quit_requested: bool = False
    paddle_direction: int = 0
    paddle_target_x: float | None = None


class PygameRenderer:
    """@brief Steuert pygame-Eingaben und rendert den aktuellen Spielzustand."""

    def __init__(self) -> None:
        """@brief Initialisiert pygame, Fenster, Uhr und Schriftarten."""

        pygame.init()
        self.screen = pygame.display.set_mode(
            (CONFIG.screen_width, CONFIG.screen_height)
        )
        pygame.display.set_caption("pyPhysArkanoid")
        self.clock = pygame.time.Clock()
        self.font = pygame.font.Font(None, 28)
        self.health_font = pygame.font.Font(None, 12)
        self.damage_font = pygame.font.Font(None, 18)
        self.renderables: list[IRenderable] = []
        self.damage_effects: list[tuple[tuple[float, float], float, float]] = []

    def tick(self) -> float:
        """@brief Begrenzte Frame-Zeit seit dem letzten Tick.

        @return Vergangene Zeit in Sekunden.
        """

        return min(self.clock.tick(CONFIG.fps) / 1000.0, 0.25)

    def add_damage_effect(
        self,
        position: tuple[float, float],
        damage: float,
    ) -> None:
        """@brief Fügt eine animierte Schadenszahl hinzu."""

        self.damage_effects.append((position, damage, 0.0))

    def poll_control(self) -> ControlState:
        """@brief Liest Ereignisse und Tastaturzustand.

        @return Aktueller Steuerungszustand.
        """

        quit_requested = False
        paddle_target_x = None

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                quit_requested = True
            elif event.type == pygame.MOUSEMOTION:
                paddle_target_x = self._mouse_to_world_x(event.pos[0])

        keys = pygame.key.get_pressed()
        right_pressed = keys[pygame.K_RIGHT] or keys[pygame.K_d]
        left_pressed = keys[pygame.K_LEFT] or keys[pygame.K_a]
        paddle_direction = int(right_pressed) - int(left_pressed)
        return ControlState(
            quit_requested=quit_requested,
            paddle_direction=paddle_direction,
            paddle_target_x=paddle_target_x,
        )

    def on_entity_added(self, entity: object) -> None:
        """@brief Registriert eine neue darstellbare Entität.

        @param entity Neu hinzugefügte Entität.
        """

        if isinstance(entity, IRenderable):
            self.renderables.append(entity)

    def on_entity_removed(self, entity: object) -> None:
        """@brief Entfernt eine darstellbare Entität.

        @param entity Zu entfernende Entität.
        """

        if entity in self.renderables:
            self.renderables.remove(entity)

    def render(self) -> None:
        """@brief Zeichnet Hintergrund und alle registrierten Entitäten."""

        self.screen.fill((18, 24, 38))
        pygame.draw.rect(
            self.screen,
            (70, 90, 130),
            pygame.Rect(0, 0, CONFIG.screen_width, CONFIG.screen_height),
            3,
        )

        for entity in self.renderables:
            entity.render(self)

        self._draw_damage_effects()

        hint = self.font.render("A/D oder Maus bewegen", True, (190, 200, 220))
        self.screen.blit(hint, (16, 16))
        pygame.display.flip()

    def _draw_damage_effects(self) -> None:
        """@brief Aktualisiert und zeichnet alle Schadenszahlen."""

        active_effects = []
        for position, damage, age in self.damage_effects:
            progress = age
            if progress >= 1.0:
                continue
            surface = self.damage_font.render(
                self.format_health(damage),
                True,
                (255, 255, 255),
            )
            scale = 1.0 + progress
            width = max(1, round(surface.get_width() * scale))
            height = max(1, round(surface.get_height() * scale))
            surface = pygame.transform.smoothscale(surface, (width, height))
            surface.set_alpha(round(255 * (1.0 - progress)))
            text_rect = surface.get_rect(
                center=self._world_to_screen(position)
            )
            self.screen.blit(surface, text_rect)
            active_effects.append((position, damage, age + 1 / CONFIG.fps))
        self.damage_effects = active_effects

    def draw_ball(self, position: Position, angle: float) -> None:
        """@brief Zeichnet einen Ball mit seiner Rotationslinie.

        @param position Weltposition des Balls.
        @param angle Box2D-Rotation in Radiant.
        """

        ball_x, ball_y = self._world_to_screen(position)
        ball_radius = int(CONFIG.ball_radius * CONFIG.pixels_per_meter)
        pygame.draw.circle(
            self.screen,
            (255, 205, 92),
            (ball_x, ball_y),
            ball_radius,
        )
        pygame.draw.line(
            self.screen,
            (0, 0, 0),
            (ball_x, ball_y),
            (
                ball_x + int(math.cos(angle) * ball_radius),
                ball_y - int(math.sin(angle) * ball_radius),
            ),
            2,
        )

    def draw_paddle(
        self,
        position: Position,
        angle: float,
        top_surface_points: tuple[tuple[float, float], ...],
    ) -> None:
        """@brief Zeichnet das gekrümmte Paddle.

        @param position Weltposition des Paddles.
        @param angle Box2D-Rotation in Radiant.
        @param top_surface_points Lokale Punkte der oberen Oberfläche.
        """

        points = [
            self._world_to_screen(
                (
                    position.x + self._rotate_x(point_x, point_y, angle),
                    position.y + self._rotate_y(point_x, point_y, angle),
                )
            )
            for point_x, point_y in top_surface_points
        ]
        points.extend(
            (
                self._world_to_screen(
                    (
                        position.x
                        + self._rotate_x(
                            CONFIG.paddle_half_width,
                            -CONFIG.paddle_half_height,
                            angle,
                        ),
                        position.y
                        + self._rotate_y(
                            CONFIG.paddle_half_width,
                            -CONFIG.paddle_half_height,
                            angle,
                        ),
                    )
                ),
                self._world_to_screen(
                    (
                        position.x
                        + self._rotate_x(
                            -CONFIG.paddle_half_width,
                            -CONFIG.paddle_half_height,
                            angle,
                        ),
                        position.y
                        + self._rotate_y(
                            -CONFIG.paddle_half_width,
                            -CONFIG.paddle_half_height,
                            angle,
                        ),
                    )
                ),
            )
        )
        pygame.draw.polygon(
            self.screen,
            (90, 220, 180),
            points,
        )

    def draw_block(
        self,
        position: Position,
        half_width: float,
        half_height: float,
        health: float,
        angle: float,
        initial_health: float | None = None,
        reflection_progress: float | None = None,
    ) -> None:
        """@brief Zeichnet einen Block mit Outline und Health-Zahl.

        @param position Weltposition des Blocks.
        @param half_width Halbe Blockbreite.
        @param half_height Halbe Blockhöhe.
        @param health Aktuelle Lebenspunkte.
        @param angle Box2D-Rotation in Radiant.
        @param initial_health Anfangslebenspunkte für die Randfarbe.
        @param reflection_progress Fortschritt der weißen Spiegelung.
        """

        block_x, block_y = self._world_to_screen(position)
        block_points = [
            self._world_to_screen(
                (
                    position.x + self._rotate_x(x, y, angle),
                    position.y + self._rotate_y(x, y, angle),
                )
            )
            for x, y in (
                (-half_width, -half_height),
                (half_width, -half_height),
                (half_width, half_height),
                (-half_width, half_height),
            )
        ]
        initial_health = initial_health if initial_health is not None else health
        border_color = self.health_to_color(initial_health)
        brightness = health / initial_health if initial_health > 0 else 0.0
        fill_color = self.health_to_color(
            initial_health,
            brightness,
        )
        pygame.draw.polygon(
            self.screen,
            fill_color,
            block_points,
        )
        pygame.draw.polygon(
            self.screen,
            border_color,
            block_points,
            width=2,
        )
        if reflection_progress is not None:
            left = min(point[0] for point in block_points)
            right = max(point[0] for point in block_points)
            top = min(point[1] for point in block_points)
            bottom = max(point[1] for point in block_points)
            stripe_height = bottom - top
            travel = max(0, right - left - stripe_height)
            offset = reflection_progress * travel
            pygame.draw.line(
                self.screen,
                (255, 255, 255),
                (int(left + offset), int(bottom)),
                (int(left + offset + stripe_height), int(top)),
                5,
            )
        if CONFIG.show_block_health:
            health_text = self.health_font.render(
                self.format_health(health),
                True,
                (255, 255, 255),
            )
            text_rect = health_text.get_rect(center=(block_x, block_y))
            self.screen.blit(health_text, text_rect)

    @staticmethod
    def health_to_color(
        initial_health: float,
        brightness: float = 1.0,
    ) -> tuple[int, int, int]:
        """@brief Wandelt Anfangshealth in eine HSV-Farbe um.

        @param initial_health Anfangslebenspunkte.
        @param brightness Helligkeitsfaktor zwischen 0 und 1.
        @return RGB-Farbwert.
        """

        normalized = max(0.0, min(1.0, (initial_health - 10) / 250))
        hue = normalized * 300 / 360
        value = max(0.0, min(1.0, brightness))
        red, green, blue = colorsys.hsv_to_rgb(hue, 0.75, value)
        return (
            round(red * 255),
            round(green * 255),
            round(blue * 255),
        )

    def draw_bounce_line(
        self,
        position: Position,
        angle: float,
        length: float,
    ) -> None:
        """@brief Zeichnet eine grüne gestrichelte Bounce-Line.

        @param position Weltposition der Linie.
        @param angle Box2D-Rotation in Radiant.
        @param length Gesamtlänge der Linie.
        """

        half_length = length / 2
        start = self._world_to_screen(
            (
                position.x + self._rotate_x(-half_length, 0, angle),
                position.y + self._rotate_y(-half_length, 0, angle),
            )
        )
        end = self._world_to_screen(
            (
                position.x + self._rotate_x(half_length, 0, angle),
                position.y + self._rotate_y(half_length, 0, angle),
            )
        )
        distance = math.hypot(end[0] - start[0], end[1] - start[1])
        dash_length = 12
        gap_length = 8
        segment_length = dash_length + gap_length
        for offset in range(0, int(distance), segment_length):
            dash_start = min(offset, distance)
            dash_end = min(offset + dash_length, distance)
            ratio_start = dash_start / distance
            ratio_end = dash_end / distance
            pygame.draw.line(
                self.screen,
                (0, 255, 0),
                (
                    int(start[0] + (end[0] - start[0]) * ratio_start),
                    int(start[1] + (end[1] - start[1]) * ratio_start),
                ),
                (
                    int(start[0] + (end[0] - start[0]) * ratio_end),
                    int(start[1] + (end[1] - start[1]) * ratio_end),
                ),
                2,
            )

    def draw_wall(
        self,
        position: Position,
        angle: float,
        half_width: float,
        half_height: float,
        path_points: tuple[tuple[float, float], ...] | None = None,
    ) -> None:
        """@brief Zeichnet eine Wand als blaue Linienbox.

        @param position Weltposition der Wand.
        @param angle Box2D-Rotation in Radiant.
        @param half_width Halbe Wandbreite.
        @param half_height Halbe Wandhöhe.
        @param path_points Optionaler Linienpfad der Wand.
        """

        wall_points = [
            self._world_to_screen(
                (
                    position.x + self._rotate_x(x, y, angle),
                    position.y + self._rotate_y(x, y, angle),
                )
            )
            for x, y in (
                (-half_width, -half_height),
                (half_width, -half_height),
                (half_width, half_height),
                (-half_width, half_height),
            )
        ]
        if path_points is not None:
            wall_points = [
                self._world_to_screen(
                    (
                        position.x + self._rotate_x(x, y, angle),
                        position.y + self._rotate_y(x, y, angle),
                    )
                )
                for x, y in path_points
            ]

        color = (255, 165, 0) if path_points is not None else (0, 100, 255)
        width = 2 if path_points is not None else 3
        for start, end in zip(wall_points, wall_points[1:]):
            pygame.draw.line(
                self.screen,
                color,
                start,
                end,
                width,
            )
        if path_points is None:
            pygame.draw.line(
                self.screen,
                color,
                wall_points[-1],
                wall_points[0],
                width,
            )

    @staticmethod
    def format_health(health: float) -> str:
        """@brief Formatiert Health als Ganzzahlzeichenkette.

        @param health Zu formatierende Lebenspunkte.
        @return Ganzzahl als Zeichenkette.
        """

        return str(int(health))

    def close(self) -> None:
        """@brief Beendet pygame."""

        pygame.quit()

    def _world_to_screen(
        self,
        position: Position | tuple[float, float],
    ) -> tuple[int, int]:
        """@brief Wandelt Weltkoordinaten in Bildschirmkoordinaten.

        @param position Weltposition oder Koordinatenpaar.
        @return Pixelkoordinaten auf dem Bildschirm.
        """

        if isinstance(position, tuple):
            world_x, world_y = position
        else:
            world_x, world_y = position.x, position.y
        x = int(world_x * CONFIG.pixels_per_meter + CONFIG.screen_width / 2)
        y = int(CONFIG.screen_height - world_y * CONFIG.pixels_per_meter)
        return x, y

    @staticmethod
    def _rotate_x(x: float, y: float, angle: float) -> float:
        """@brief Rotiert eine lokale x-Koordinate.

        @param x Lokale x-Koordinate.
        @param y Lokale y-Koordinate.
        @param angle Rotationswinkel in Radiant.
        @return Rotierte x-Koordinate.
        """

        return math.cos(angle) * x - math.sin(angle) * y

    @staticmethod
    def _rotate_y(x: float, y: float, angle: float) -> float:
        """@brief Rotiert eine lokale y-Koordinate.

        @param x Lokale x-Koordinate.
        @param y Lokale y-Koordinate.
        @param angle Rotationswinkel in Radiant.
        @return Rotierte y-Koordinate.
        """

        return math.sin(angle) * x + math.cos(angle) * y

    def _mouse_to_world_x(self, mouse_x: int) -> float:
        """@brief Wandelt eine Maus-x-Koordinate in Weltkoordinaten.

        @param mouse_x Horizontale Bildschirmposition.
        @return Horizontale Weltposition.
        """

        return (mouse_x - CONFIG.screen_width / 2) / CONFIG.pixels_per_meter
