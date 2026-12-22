from abc import ABC, abstractmethod
from typing import Any, Protocol

from .events import CollisionEvent


class Position(Protocol):
    """@brief Minimaler Positionsvertrag für zweidimensionale Koordinaten."""

    x: float
    y: float


class IPhysical(ABC):
    """@brief Vertrag für Entitäten, die an der Box2D-Simulation teilnehmen."""

    @abstractmethod
    def create_physics_body(self, world: Any) -> Any:
        """@brief Erzeugt und registriert den Box2D-Körper.

        @param world Box2D-Welt, in der der Körper erstellt wird.
        @return Der erzeugte Box2D-Körper.
        """

    @abstractmethod
    def update_physics(self, time_step: float) -> None:
        """@brief Aktualisiert physikbezogene Werte vor dem Welt-Schritt.

        @param time_step Dauer des aktuellen Physik-Schritts.
        """

    @abstractmethod
    def update_physics_after_step(self) -> None:
        """@brief Aktualisiert Werte, die erst nach dem Welt-Schritt gelten."""

    @property
    @abstractmethod
    def position(self) -> Position:
        """@brief Liefert die aktuelle Position in Weltkoordinaten.

        @return Aktuelle Position des physikalischen Körpers.
        """


class IRenderable(ABC):
    """@brief Vertrag für Entitäten, die sich selbst darstellen."""

    @abstractmethod
    def render(self, renderer: Any) -> None:
        """@brief Zeichnet die Entität über den bereitgestellten Renderer.

        @param renderer Renderer, der die Zeichnungsoperationen bereitstellt.
        """


class IEntityObserver(Protocol):
    """@brief Beobachter für das Hinzufügen und Entfernen von Entitäten."""

    def on_entity_added(self, entity: object) -> None:
        """@brief Reagiert auf eine neu hinzugefügte Entität.

        @param entity Neu hinzugefügte Entität.
        """

    def on_entity_removed(self, entity: object) -> None:
        """@brief Reagiert auf eine entfernte Entität.

        @param entity Entfernte Entität.
        """


class ICollisionObserver(Protocol):
    """@brief Beobachter für physikalische Kollisionsereignisse."""

    def on_collision(self, event: CollisionEvent) -> None:
        """@brief Reagiert auf ein physikalisches Kollisionsereignis.

        @param event Kollisionsereignis mit den beteiligten Entitäten.
        """
