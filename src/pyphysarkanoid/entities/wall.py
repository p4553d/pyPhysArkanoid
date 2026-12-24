from collections.abc import Sequence
from typing import Any

from Box2D import b2EdgeShape, b2PolygonShape

from ..interfaces import IRenderable
from .entity import Entity


class Wall(Entity, IRenderable):
    """@brief Statische, darstellbare Spielwand."""

    def __init__(
        self,
        position: tuple[float, float],
        half_width: float,
        half_height: float,
        path_points: Sequence[tuple[float, float]] | None = None,
    ) -> None:
        """@brief Initialisiert eine Wand.

        @param position Startposition in Weltkoordinaten.
        @param half_width Halbe Breite der Wand.
        @param half_height Halbe Höhe der Wand.
        @param path_points Optionaler Linienpfad der Wand.
        """

        super().__init__()
        self._position = position
        self.half_width = half_width
        self.half_height = half_height
        self.path_points = tuple(path_points) if path_points is not None else None
        if self.path_points is not None and len(self.path_points) < 2:
            raise ValueError("Ein Wandpfad muss mindestens zwei Punkte haben.")

    def create_physics_body(self, world: Any) -> Any:
        """@brief Erstellt den statischen Box2D-Wandkörper.

        @param world Box2D-Welt für den neuen Körper.
        @return Der erzeugte Box2D-Körper.
        """

        self._ensure_body_not_created()

        self.body = world.CreateStaticBody(position=self._position)
        if self.path_points is None:
            self.body.CreateFixture(
                shape=b2PolygonShape(box=(self.half_width, self.half_height)),
                restitution=1.0,
            )
        else:
            for start, end in zip(
                self.path_points,
                self.path_points[1:],
            ):
                self.body.CreateFixture(
                    shape=b2EdgeShape(vertices=(start, end)),
                    restitution=1.0,
                )
        return self.body

    def render(self, renderer: Any) -> None:
        """@brief Zeichnet die Wand als orange Linie.

        @param renderer Zielrenderer.
        """

        renderer.draw_wall(
            self.position,
            self.body.angle,
            self.half_width,
            self.half_height,
            self.path_points,
        )
