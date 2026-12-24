from typing import Any

from Box2D import b2Filter, b2PolygonShape

from ..interfaces import IRenderable
from .entity import Entity


class StaticBlock(Entity, IRenderable):
    """@brief Unbeweglicher, darstellbarer Spielblock."""

    def __init__(
        self,
        position: tuple[float, float],
        half_width: float,
        half_height: float,
        health: float = 100,
    ) -> None:
        """@brief Initialisiert einen unbeweglichen Block.

        @param position Startposition in Weltkoordinaten.
        @param half_width Halbe Breite des Blocks.
        @param half_height Halbe Höhe des Blocks.
        @param health Anfangslebenspunkte.
        """

        super().__init__()
        self._position = position
        self.half_width = half_width
        self.half_height = half_height
        self.initial_health = health
        self.health = health
        self.reflection_progress: float | None = None

    def create_physics_body(self, world: Any) -> Any:
        """@brief Erstellt den statischen Box2D-Blockkörper.

        @param world Box2D-Welt für den neuen Körper.
        @return Der erzeugte Box2D-Körper.
        """

        self._ensure_body_not_created()

        self.body = world.CreateStaticBody(position=self._position)
        self.body.CreateFixture(
            shape=b2PolygonShape(box=(self.half_width, self.half_height)),
            restitution=0.9,
            filter=b2Filter(categoryBits=2),
        )
        return self.body

    def render(self, renderer: Any) -> None:
        """@brief Zeichnet den aktiven Block über den Renderer.

        @param renderer Zielrenderer.
        """

        if self.active:
            renderer.draw_block(
                self.position,
                self.half_width,
                self.half_height,
                self.health,
                self.body.angle,
                self.initial_health,
                self.reflection_progress,
            )

    def show_reflection(self) -> None:
        """@brief Startet die diagonale Spiegelung."""

        self.reflection_progress = 0.0

    def update_physics(self, time_step: float) -> None:
        """@brief Bewegt die Spiegelung von links nach rechts.

        @param time_step Dauer des aktuellen Physik-Schritts.
        """

        if self.reflection_progress is None:
            return
        self.reflection_progress += time_step / 0.35
        if self.reflection_progress >= 1.0:
            self.reflection_progress = None

    @property
    def active(self) -> bool:
        """@brief Prüft, ob der Block aktiv ist.

        @return Wahr, wenn der Block noch aktiv ist.
        """

        return self.body is None or self.body.active

    @property
    def speed(self) -> float:
        """@brief Liefert die konstante Geschwindigkeit des statischen Blocks.

        @return Immer 0.
        """

        return 0.0

    def destroy(self) -> None:
        """@brief Deaktiviert den Box2D-Körper des Blocks."""

        self._require_body().active = False

    def take_damage(self, amount: float) -> None:
        """@brief Zieht Schaden ab und deaktiviert den Block bei negativem Health.

        @param amount Abzuziehender Schadenswert.
        """

        self.health -= amount
        if self.health < 0:
            self.destroy()
