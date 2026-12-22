import math
import unittest
from unittest.mock import Mock, patch

from src.pyphysarkanoid.entities import Ball, Block, Entity, Paddle, Wall
from src.pyphysarkanoid.config import CONFIG
from src.pyphysarkanoid.events import CollisionEvent
from src.pyphysarkanoid.game import Game
from src.pyphysarkanoid.interfaces import IPhysical, IRenderable
from src.pyphysarkanoid.physics import PhysicsWorld
from src.pyphysarkanoid.renderer import PygameRenderer


class PhysicsWorldTest(unittest.TestCase):
    def test_ball_moves_during_physics_step(self) -> None:
        ball = Ball()
        physics = PhysicsWorld([ball])
        start_position = ball.position.copy()

        physics.step()

        self.assertNotEqual(start_position, ball.position)

    def test_ball_vertical_kick_after_seven_seconds(self) -> None:
        ball = Ball()
        PhysicsWorld([ball])
        ball.body.linearVelocity = (100.0, 2.0)

        ball.update_physics(6.999)
        self.assertEqual(ball.body.linearVelocity.y, 2.0)

        ball.update_physics(0.001)
        ball.update_physics_after_step()

        self.assertEqual(ball.body.linearVelocity.x, 100.0)
        self.assertEqual(ball.body.linearVelocity.y, CONFIG.ball_speed_y)

    def test_ball_vertical_kick_timer_resets_above_threshold(self) -> None:
        ball = Ball()
        PhysicsWorld([ball])
        ball.body.linearVelocity = (100.0, 2.0)

        ball.update_physics(6.0)
        ball.body.linearVelocity = (100.0, CONFIG.ball_speed_y)
        ball.update_physics(1.0)
        ball.body.linearVelocity = (100.0, 2.0)
        ball.update_physics(6.999)

        self.assertEqual(ball.body.linearVelocity.y, 2.0)

    def test_paddle_target_is_clamped_to_world(self) -> None:
        paddle = Paddle()
        PhysicsWorld([paddle])

        paddle.set_target_x(100)

        self.assertLess(paddle.target_x, 4)

    def test_paddle_uses_seven_segment_curve(self) -> None:
        class Renderer:
            def __init__(self) -> None:
                self.paddle_args = None

            def draw_paddle(self, position, angle, top_surface_points) -> None:
                self.paddle_args = (position, angle, top_surface_points)

        paddle = Paddle()
        PhysicsWorld([paddle])
        renderer = Renderer()

        paddle.render(renderer)

        self.assertEqual(len(paddle.body.fixtures), 7)
        self.assertEqual(len(paddle.top_surface_points), 8)
        self.assertEqual(
            renderer.paddle_args,
            (paddle.position, paddle.body.angle, paddle.top_surface_points),
        )

    def test_entities_implement_physical_and_renderable_interfaces(self) -> None:
        entities = (
            Ball(),
            Paddle(),
            Block((0, 0), 0.5, 0.2),
        )

        for entity in entities:
            self.assertIsInstance(entity, Entity)
            self.assertIsInstance(entity, IPhysical)
            self.assertIsInstance(entity, IRenderable)

    def test_wall_is_an_independent_physical_entity(self) -> None:
        wall = Wall((0, 0), 0.2, 4)

        self.assertIsInstance(wall, Entity)
        self.assertIsInstance(wall, IPhysical)
        self.assertIsInstance(wall, IRenderable)

    def test_wall_is_rendered_as_blue_line(self) -> None:
        renderer = object.__new__(PygameRenderer)
        renderer.screen = Mock()
        position = type("Position", (), {"x": 0, "y": 0})()

        with patch("src.pyphysarkanoid.renderer.pygame.draw.line") as draw_line:
            renderer.draw_wall(position, 0, 0.5, 0.2)

        self.assertEqual(draw_line.call_count, 4)
        for call in draw_line.call_args_list:
            self.assertEqual(call.args[1], (0, 100, 255))

    def test_physics_emits_collision_event(self) -> None:
        ball = Ball()
        block = Block((0, 3), 0.5, 0.2)
        physics = PhysicsWorld([ball, block])
        events = []
        physics.register_collision_observer(
            type("Collector", (), {"on_collision": lambda self, event: events.append(event)})()
        )

        physics.step()

        self.assertTrue(any(
            isinstance(event, CollisionEvent)
            and {event.entity_a, event.entity_b} == {ball, block}
            for event in events
        ))

    def test_game_registers_entities_and_interprets_collision(self) -> None:
        class RendererObserver:
            def __init__(self) -> None:
                self.entities = []

            def on_entity_added(self, entity) -> None:
                self.entities.append(entity)

        renderer = RendererObserver()
        physics = PhysicsWorld()
        game = Game(renderer=renderer, physics=physics)

        self.assertEqual(len(game.entities), len(renderer.entities))
        self.assertEqual(len(game.entities), len(physics.physical_entities))

        block = game.blocks[0]
        game.ball.body.linearVelocity = (0, 3)
        game.on_collision(CollisionEvent(game.ball, block))

        self.assertEqual(
            block.health,
            100 - 3 * CONFIG.ball_damage_multiplier,
        )

    def test_block_health_and_removal(self) -> None:
        class RendererObserver:
            def __init__(self) -> None:
                self.entities = []

            def on_entity_added(self, entity) -> None:
                self.entities.append(entity)

            def on_entity_removed(self, entity) -> None:
                self.entities.remove(entity)

        physics = PhysicsWorld()
        game = Game(renderer=RendererObserver(), physics=physics)
        block = game.blocks[0]
        self.assertEqual(block.health, 100)

        game.ball.body.linearVelocity = (0, 2)
        game.on_collision(CollisionEvent(game.ball, block))

        self.assertEqual(
            block.health,
            100 - 2 * CONFIG.ball_damage_multiplier,
        )
        game.ball.body.linearVelocity = (0, 3)
        game.on_collision(CollisionEvent(game.ball, block))

        self.assertEqual(
            block.health,
            100 - 5 * CONFIG.ball_damage_multiplier,
        )
        game.ball.body.linearVelocity = (0, 100)
        game.on_collision(CollisionEvent(game.ball, block))

        self.assertLess(block.health, 0)
        self.assertNotIn(block, game.entities)
        self.assertNotIn(block, game.blocks)
        self.assertNotIn(block, physics.physical_entities)
        self.assertNotIn(block, game.renderer.entities)

    def test_block_block_collision_applies_other_block_speed_as_damage(self) -> None:
        renderer = type(
            "RendererObserver",
            (),
            {
                "on_entity_added": lambda self, entity: None,
                "on_entity_removed": lambda self, entity: None,
            },
        )()
        game = Game(renderer=renderer, physics=PhysicsWorld())
        block_a = game.blocks[0]
        block_b = game.blocks[1]
        block_a.body.linearVelocity = (2, 0)
        block_b.body.linearVelocity = (3, 0)

        game.on_collision(CollisionEvent(block_a, block_b))

        self.assertEqual(block_a.health, 97)
        self.assertEqual(block_b.health, 98)

    def test_block_renders_health_number(self) -> None:
        class Renderer:
            def __init__(self) -> None:
                self.health = None
                self.angle = None

            def draw_block(
                self,
                position,
                half_width,
                half_height,
                health,
                angle,
            ) -> None:
                self.health = health
                self.angle = angle

        block = Block((0, 0), 0.5, 0.2)
        PhysicsWorld([block])
        renderer = Renderer()

        block.render(renderer)

        self.assertEqual(renderer.health, 100)
        self.assertEqual(renderer.angle, block.body.angle)

    def test_health_is_formatted_as_integer(self) -> None:
        self.assertEqual(PygameRenderer.format_health(98.6), "98")

    def test_ball_has_black_center_line(self) -> None:
        renderer = object.__new__(PygameRenderer)
        renderer.screen = Mock()
        position = type("Position", (), {"x": 0, "y": 0})()

        with (
            patch("src.pyphysarkanoid.renderer.pygame.draw.circle"),
            patch("src.pyphysarkanoid.renderer.pygame.draw.line") as draw_line,
        ):
            renderer.draw_ball(position, math.pi / 2)

        center = renderer._world_to_screen(position)
        draw_line.assert_called_once_with(
            renderer.screen,
            (0, 0, 0),
            center,
            (center[0], center[1] - 15),
            2,
        )

    def test_block_has_black_outline(self) -> None:
        renderer = object.__new__(PygameRenderer)
        renderer.screen = Mock()
        renderer.health_font = Mock()
        renderer.health_font.render.return_value.get_rect.return_value = Mock()
        position = type("Position", (), {"x": 0, "y": 0})()

        with patch("src.pyphysarkanoid.renderer.pygame.draw.polygon") as draw_polygon:
            renderer.draw_block(position, 0.5, 0.2, 100, 0)

        outline_call = draw_polygon.call_args_list[-1]
        self.assertEqual(outline_call.args[1], (0, 0, 0))
        self.assertEqual(outline_call.kwargs["width"], 2)


if __name__ == "__main__":
    unittest.main()
