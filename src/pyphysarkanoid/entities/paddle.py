import math
from typing import Any

from Box2D import b2PolygonShape

from ..config import CONFIG
from ..interfaces import IRenderable
from .entity import Entity


class Paddle(Entity, IRenderable):
    """@brief Bewegbares, gekrümmtes Paddle."""

    def __init__(self) -> None:
        """@brief Initialisiert Zielposition und obere Oberflächenpunkte."""

        super().__init__()
        self.target_x = 0.0
        self.top_surface_points = self._create_top_surface_points()

    def _create_top_surface_points(self) -> tuple[tuple[float, float], ...]:
        """@brief Erzeugt die acht Punkte der sieben-segmentigen Krümmung.

        @return Lokale Punkte der oberen Paddle-Fläche.
        @exception ValueError Wenn der Radius kleiner als die halbe Breite ist.
        """

        radius = CONFIG.paddle_curve_radius
        half_width = CONFIG.paddle_half_width
        if radius < half_width:
            raise ValueError(
                "Paddle-Krümmungsradius muss mindestens halb so groß "
                "wie das Paddle sein"
            )

        radius_at_edge = math.sqrt(radius**2 - half_width**2)
        points = []
        for index in range(8):
            x = -half_width + index * 2 * half_width / 7
            y = (
                CONFIG.paddle_half_height
                + math.sqrt(radius**2 - x**2)
                - radius_at_edge
            )
            points.append((x, y))
        return tuple(points)

    def create_physics_body(self, world: Any) -> Any:
        """@brief Erstellt das Paddle aus sieben konvexen Fixtures.

        @param world Box2D-Welt für den neuen Körper.
        @return Der erzeugte Box2D-Körper.
        """

        self._ensure_body_not_created()

        self.body = world.CreateKinematicBody(position=(0, CONFIG.paddle_y))
        bottom = -CONFIG.paddle_half_height
        for left, right in zip(
            self.top_surface_points,
            self.top_surface_points[1:],
        ):
            shape = b2PolygonShape(
                vertices=(
                    left,
                    right,
                    (right[0], bottom),
                    (left[0], bottom),
                )
            )
            self.body.CreateFixture(
                shape=shape,
                friction=0.7,
                restitution=1.0,
            )
        return self.body

    def update_physics(self, time_step: float) -> None:
        """@brief Setzt die Paddle-Geschwindigkeit zur Zielposition.

        @param time_step Dauer des aktuellen Physik-Schritts.
        """

        body = self._require_body()
        delta_x = self.target_x - body.position.x
        velocity_x = max(-CONFIG.paddle_speed, min(CONFIG.paddle_speed, delta_x * 12))
        body.linearVelocity = (velocity_x, 0)

    def set_target_x(self, target_x: float) -> None:
        """@brief Setzt und begrenzt die horizontale Zielposition.

        @param target_x Gewünschte horizontale Weltposition.
        """

        limit = CONFIG.world_width / 2 - CONFIG.paddle_half_width
        self.target_x = max(-limit, min(limit, target_x))

    def render(self, renderer: Any) -> None:
        """@brief Zeichnet das Paddle über den Renderer.

        @param renderer Zielrenderer.
        """

        renderer.draw_paddle(
            self.position,
            self.body.angle,
            self.top_surface_points,
        )
