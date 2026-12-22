from dataclasses import dataclass


@dataclass(frozen=True)
class CollisionEvent:
    """@brief Unveränderliches Ereignis für eine Kollision zweier Entitäten."""

    entity_a: object
    entity_b: object
