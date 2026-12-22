from typing import Iterable

from Box2D import b2ContactListener, b2World

from .config import CONFIG
from .events import CollisionEvent
from .interfaces import ICollisionObserver, IPhysical


class CollisionListener(b2ContactListener):
    """@brief Box2D-Listener, der Kontakte in Spielereignisse umwandelt."""

    def __init__(self, physics: "PhysicsWorld") -> None:
        """@brief Verknüpft den Listener mit der Physik-Welt.

        @param physics Physik-Welt, die das Ereignis sammelt.
        """

        super().__init__()
        self.physics = physics

    def BeginContact(self, contact) -> None:
        """@brief Erfasst einen begonnenen Box2D-Kontakt.

        @param contact Box2D-Kontaktobjekt.
        """

        entity_a = contact.fixtureA.body.userData
        entity_b = contact.fixtureB.body.userData
        if entity_a is not None and entity_b is not None:
            self.physics.record_collision(CollisionEvent(entity_a, entity_b))


class PhysicsWorld:
    """@brief Enthält die Box2D-Welt und verwaltet ihre Spielkörper."""

    def __init__(self, physical_entities: Iterable[IPhysical] = ()) -> None:
        """@brief Erstellt die Box2D-Welt und registriert initiale Entitäten.

        @param physical_entities Anfangs zu registrierende physikalische Entitäten.
        """

        self.world = b2World(gravity=(0, 0), doSleep=True)
        self.physical_entities: list[IPhysical] = []
        self.collision_observers: list[ICollisionObserver] = []
        self.pending_collisions: list[CollisionEvent] = []
        self.collision_listener = CollisionListener(self)
        self.world.contactListener = self.collision_listener
        for entity in physical_entities:
            self.on_entity_added(entity)

    def on_entity_added(self, entity: object) -> None:
        """@brief Registriert eine neue physikalische Entität.

        @param entity Neu hinzugefügte Entität.
        """

        if isinstance(entity, IPhysical):
            self.add_physical(entity)

    def on_entity_removed(self, entity: object) -> None:
        """@brief Entfernt eine physikalische Entität aus der Welt.

        @param entity Zu entfernende Entität.
        """

        if entity in self.physical_entities:
            self.physical_entities.remove(entity)
            entity.body.active = False

    def add_physical(self, entity: IPhysical) -> None:
        """@brief Erstellt den Körper und registriert die Entität.

        @param entity Physikalische Entität.
        """

        body = entity.create_physics_body(self.world)
        body.userData = entity
        self.physical_entities.append(entity)

    def register_collision_observer(self, observer: ICollisionObserver) -> None:
        """@brief Registriert einen Kollisions-Observer.

        @param observer Beobachter für Kollisionsereignisse.
        """

        self.collision_observers.append(observer)

    def record_collision(self, event: CollisionEvent) -> None:
        """@brief Fügt ein Kollisionsereignis zur Ausgabeschlange hinzu.

        @param event Aufzuzeichnendes Kollisionsereignis.
        """

        self.pending_collisions.append(event)

    def step(self, time_step: float = CONFIG.time_step) -> None:
        """@brief Aktualisiert Entitäten und führt einen Box2D-Schritt aus.

        @param time_step Dauer des Physik-Schritts.
        """

        for entity in self.physical_entities:
            entity.update_physics(time_step)

        self.world.Step(
            time_step,
            CONFIG.velocity_iterations,
            CONFIG.position_iterations,
        )
        self.world.ClearForces()
        self._emit_collisions()
        for entity in self.physical_entities:
            entity.update_physics_after_step()

    def _emit_collisions(self) -> None:
        """@brief Meldet alle gesammelten Kollisionsereignisse an Observer."""

        pending_collisions = self.pending_collisions
        self.pending_collisions = []
        for event in pending_collisions:
            for observer in self.collision_observers:
                observer.on_collision(event)
