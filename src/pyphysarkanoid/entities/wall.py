from typing import Any

from Box2D import b2PolygonShape

from ..interfaces import IRenderable
from .entity import Entity


class Wall(Entity, IRenderable):
    """@brief Statische, darstellbare Spielwand."""

    def __init__(
        self,
        position: tuple[float, float],
        half_width: float,
        half_height: float,
    ) -> None:
        """@brief Initialisiert eine Wand.

        @param position Startposition in Weltkoordinaten.
        @param half_width Halbe Breite der Wand.
        @param half_height Halbe Höhe der Wand.
        """

        super().__init__()
        self._position = position
        self.half_width = half_width
        self.half_height = half_height

    def create_physics_body(self, world: Any) -> Any:
        """@brief Erstellt den statischen Box2D-Wandkörper.

        @param world Box2D-Welt für den neuen Körper.
        @return Der erzeugte Box2D-Körper.
        """

        self._ensure_body_not_created()

        self.body = world.CreateStaticBody(position=self._position)
        self.body.CreateFixture(
            shape=b2PolygonShape(box=(self.half_width, self.half_height)),
            restitution=1.0,
        )
        return self.body

    def render(self, renderer: Any) -> None:
        """@brief Zeichnet die Wand als blaue Linie.

        @param renderer Zielrenderer.
        """

        renderer.draw_wall(
            self.position,
            self.body.angle,
            self.half_width,
            self.half_height,
        )
