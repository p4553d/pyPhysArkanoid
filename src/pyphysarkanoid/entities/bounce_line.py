import random
from typing import Any

from Box2D import b2EdgeShape, b2Filter

from ..config import CONFIG
from ..interfaces import IRenderable
from .entity import Entity


class BounceLine(Entity, IRenderable):
    """@brief Physikalische Linie, die Blöcke zurückwirft."""

    def __init__(
        self,
        position: tuple[float, float],
        length: float,
    ) -> None:
        """@brief Initialisiert eine Bounce-Line.

        @param position Startposition in Weltkoordinaten.
        @param length Gesamtlänge der Linie.
        """

        super().__init__()
        self._position = position
        self.length = length

    def create_physics_body(self, world: Any) -> Any:
        """@brief Erstellt den statischen Box2D-Randkörper.

        @param world Box2D-Welt für den neuen Körper.
        @return Der erzeugte Box2D-Körper.
        """

        self._ensure_body_not_created()

        self.body = world.CreateStaticBody(position=self._position)
        self.body.CreateFixture(
            shape=b2EdgeShape(
                vertices=[
                    (-self.length / 2, 0),
                    (self.length / 2, 0),
                ],
            ),
            restitution=1.0,
            filter=b2Filter(maskBits=2),
        )
        return self.body

    def bounce_block(self, block: Entity) -> None:
        """@brief Wendet zufälligen linearen und rotierenden Impuls auf einen Block an.

        @param block Zu beeinflussender Block.
        """

        body = block._require_body()
        impulse = (
            random.uniform(
                -CONFIG.bounce_line_impulse,
                CONFIG.bounce_line_impulse,
            ),
            random.uniform(
                -CONFIG.bounce_line_impulse,
                CONFIG.bounce_line_impulse,
            ),
        )
        torque = random.uniform(
            -CONFIG.bounce_line_torque,
            CONFIG.bounce_line_torque,
        )
        body.ApplyLinearImpulse(impulse, body.worldCenter, True)
        body.ApplyAngularImpulse(torque, True)

    def render(self, renderer: Any) -> None:
        """@brief Zeichnet die Bounce-Line über den Renderer.

        @param renderer Zielrenderer.
        """

        renderer.draw_bounce_line(
            self.position,
            self.body.angle,
            self.length,
        )
