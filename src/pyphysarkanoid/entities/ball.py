import math
from typing import Any

from Box2D import b2CircleShape

from ..config import CONFIG
from ..interfaces import IRenderable
from .entity import Entity


class Ball(Entity, IRenderable):
    """@brief Physikalischer und darstellbarer Ball."""

    def __init__(self) -> None:
        """@brief Initialisiert den Ballzustand."""

        super().__init__()
        self.low_vertical_duration = 0.0
        self.vertical_kick_pending = False

    def create_physics_body(self, world: Any) -> Any:
        """@brief Erstellt den dynamischen Box2D-Ballkörper.

        @param world Box2D-Welt für den neuen Körper.
        @return Der erzeugte Box2D-Körper.
        """

        self._ensure_body_not_created()

        self.body = world.CreateDynamicBody(
            position=(CONFIG.ball_start_x, CONFIG.ball_start_y),
        )
        self.body.CreateFixture(
            shape=b2CircleShape(radius=CONFIG.ball_radius),
            density=1.0,
            friction=0.1,
            restitution=1.0,
        )
        self.reset()
        return self.body

    def reset(self) -> None:
        """@brief Setzt Position, Winkel und Geschwindigkeit zurück."""

        body = self._require_body()
        body.position = (CONFIG.ball_start_x, CONFIG.ball_start_y)
        body.angle = 0.0
        body.linearVelocity = (CONFIG.ball_speed_x, CONFIG.ball_speed_y)
        body.angularVelocity = 0.0
        self.low_vertical_duration = 0.0
        self.vertical_kick_pending = False

    def update_physics(self, time_step: float) -> None:
        """@brief Prüft Grenzen und verwaltet den Vertical-Kick-Timer.

        @param time_step Dauer des aktuellen Physik-Schritts.
        """

        body = self._require_body()
        position = body.position
        half_width = CONFIG.world_width / 2 + 1
        half_height = CONFIG.world_height / 2 + 1
        if (
            position.x < -half_width
            or position.x > half_width
            or position.y < 0
        ):
            self.reset()
            return

        velocity = body.linearVelocity
        if abs(velocity.y) < CONFIG.ball_speed_y / 2:
            self.low_vertical_duration += time_step
            if (
                self.low_vertical_duration
                >= CONFIG.ball_vertical_kick_duration - 1e-9
            ):
                self.vertical_kick_pending = True
                self.low_vertical_duration = 0.0
        else:
            self.low_vertical_duration = 0.0

    def update_physics_after_step(self) -> None:
        """@brief Wendet einen ausstehenden Vertical-Kick nach dem Solver an."""

        if not self.vertical_kick_pending:
            return

        print("kick")
        body = self._require_body()
        velocity = body.linearVelocity
        vertical_direction = math.copysign(1.0, velocity.y)
        body.linearVelocity = (
            velocity.x,
            vertical_direction * CONFIG.ball_speed_y,
        )
        self.vertical_kick_pending = False

    @property
    def speed(self) -> float:
        """@brief Liefert die aktuelle Betragsgeschwindigkeit.

        @return Geschwindigkeit des Balls.
        """

        velocity = self._require_body().linearVelocity
        return math.hypot(velocity.x, velocity.y)

    def render(self, renderer: Any) -> None:
        """@brief Zeichnet den Ball über den Renderer.

        @param renderer Zielrenderer.
        """

        renderer.draw_ball(self.position, self.body.angle)
