from .config import CONFIG
from .entities import Ball, Block, BounceLine, Entity, Paddle, Wall
from .events import CollisionEvent
from .interfaces import IEntityObserver
from .physics import PhysicsWorld
from .renderer import PygameRenderer


class Game:
    """@brief Koordiniert Spiellogik, Physik und Rendering."""

    def __init__(
        self,
        renderer: PygameRenderer | None = None,
        physics: PhysicsWorld | None = None,
    ) -> None:
        """@brief Erstellt Spiel, Renderer und Physik-Welt.

        @param renderer Optionaler Renderer für Eingabe und Ausgabe.
        @param physics Optionale Physik-Welt.
        """

        self.renderer = renderer or PygameRenderer()
        self.physics = physics or PhysicsWorld()
        self.entity_observers: list[IEntityObserver] = [
            self.renderer,
            self.physics,
        ]
        self.entities: list[Entity] = []
        self.physics.register_collision_observer(self)
        self.running = True
        self._create_entities()

    def _create_entities(self) -> None:
        """@brief Erstellt und registriert alle Anfangsentitäten."""

        self.ball = Ball()
        self.paddle = Paddle()
        self.bounce_line = BounceLine(
            (0, CONFIG.bounce_line_y),
            CONFIG.bounce_line_length,
        )
        self.bounce_line2 = BounceLine(
                    (0, CONFIG.world_height - CONFIG.bounce_line_y),
                    CONFIG.bounce_line_length,
                )
        self.walls = self._create_walls()
        self.blocks = self._create_blocks()

        self.add_entity(self.ball)
        self.add_entity(self.paddle)
        self.add_entity(self.bounce_line)
        self.add_entity(self.bounce_line2)
        for wall in self.walls:
            self.add_entity(wall)
        for block in self.blocks:
            self.add_entity(block)

    def add_entity(self, entity: Entity) -> None:
        """@brief Fügt eine Entität zur Liste und allen Observern hinzu.

        @param entity Hinzuzufügende Entität.
        """

        self.entities.append(entity)
        for observer in self.entity_observers:
            observer.on_entity_added(entity)

    def register_entity_observer(self, observer: IEntityObserver) -> None:
        """@brief Registriert einen Entitäts-Observer.

        @param observer Beobachter für Entitätsänderungen.
        """

        self.entity_observers.append(observer)
        for entity in self.entities:
            observer.on_entity_added(entity)

    def remove_entity(self, entity: Entity) -> None:
        """@brief Entfernt eine Entität aus Spiel und Observern.

        @param entity Zu entfernende Entität.
        """

        if entity not in self.entities:
            return

        self.entities.remove(entity)
        if isinstance(entity, Block) and entity in self.blocks:
            self.blocks.remove(entity)
        for observer in self.entity_observers:
            observer.on_entity_removed(entity)

    def _create_walls(self) -> list[Wall]:
        """@brief Erstellt die drei statischen Begrenzungswände.

        @return Liste der neuen Wand-Entitäten.
        """

        half_width = CONFIG.world_width / 2
        half_height = CONFIG.world_height / 2
        wall_thickness = 1.0
        return [
            Wall(
                (-half_width - wall_thickness / 2, half_height),
                wall_thickness / 2,
                half_height,
            ),
            Wall(
                (half_width + wall_thickness / 2, half_height),
                wall_thickness / 2,
                half_height,
            ),
            Wall(
                (0, CONFIG.world_height + wall_thickness / 2),
                half_width,
                wall_thickness / 2,
            ),
        ]

    def _create_blocks(self) -> list[Block]:
        """@brief Erstellt das Raster der Spielblöcke.

        @return Liste der neuen Block-Entitäten.
        """

        blocks = []
        column_step = CONFIG.block_half_width * 2 + CONFIG.block_spacing_x
        row_step = CONFIG.block_half_height * 2 + CONFIG.block_spacing_y
        first_column_x = -(CONFIG.block_columns - 1) * column_step / 2

        for row in range(CONFIG.block_rows):
            for column in range(CONFIG.block_columns):
                position = (
                    first_column_x + column * column_step,
                    CONFIG.block_start_y - row * row_step,
                )
                blocks.append(
                    Block(
                        position,
                        CONFIG.block_half_width,
                        CONFIG.block_half_height,
                    )
                )
        return blocks

    def run(self) -> None:
        """@brief Startet die Hauptschleife und beendet sie sauber."""

        accumulator = 0.0
        try:
            while self.running:
                accumulator += self.renderer.tick()
                control = self.renderer.poll_control()
                if control.quit_requested:
                    self.running = False
                if control.paddle_target_x is not None:
                    self.paddle.set_target_x(control.paddle_target_x)

                while accumulator >= CONFIG.time_step:
                    self._update(CONFIG.time_step, control.paddle_direction)
                    accumulator -= CONFIG.time_step

                self.renderer.render()
        finally:
            self.renderer.close()

    def _update(self, time_step: float, paddle_direction: int) -> None:
        """@brief Aktualisiert Paddle und Physik für einen festen Schritt.

        @param time_step Dauer des Physik-Schritts.
        @param paddle_direction Eingaberichtung des Paddles.
        """

        if paddle_direction:
            target_x = (
                self.paddle.target_x
                + paddle_direction * CONFIG.paddle_speed * time_step
            )
            self.paddle.set_target_x(target_x)

        self.physics.step(time_step)

    def on_collision(self, event: CollisionEvent) -> None:
        """@brief Interpretiert ein Kollisionsereignis als Spiellogik.

        @param event Kollisionsereignis mit beteiligten Entitäten.
        """

        if isinstance(event.entity_a, Ball) and isinstance(event.entity_b, Block):
            event.entity_b.take_damage(event.entity_a.speed * CONFIG.ball_damage_multiplier)
            if event.entity_b.health < 0:
                self.remove_entity(event.entity_b)
        elif isinstance(event.entity_a, Block) and isinstance(event.entity_b, BounceLine):
            event.entity_b.bounce_block(event.entity_a)
        elif isinstance(event.entity_a, BounceLine) and isinstance(event.entity_b, Block):
            event.entity_a.bounce_block(event.entity_b)
        elif isinstance(event.entity_a, Block) and isinstance(event.entity_b, Ball):
            event.entity_a.take_damage(event.entity_b.speed * CONFIG.ball_damage_multiplier)
            if event.entity_a.health < 0:
                self.remove_entity(event.entity_a)
        elif isinstance(event.entity_a, Block) and isinstance(event.entity_b, Block):
            event.entity_a.take_damage(event.entity_b.speed * CONFIG.block_damage_multiplier)
            event.entity_b.take_damage(event.entity_a.speed * CONFIG.block_damage_multiplier)
            if event.entity_a.health < 0:
                self.remove_entity(event.entity_a)
            if event.entity_b.health < 0:
                self.remove_entity(event.entity_b)
