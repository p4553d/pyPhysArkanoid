import math
import tempfile
import unittest
from pathlib import Path
from unittest.mock import Mock, patch

from Box2D import b2_staticBody

from src.pyphysarkanoid.entities import (
    Ball,
    DynamicBlock,
    Entity,
    Paddle,
    StaticBlock,
    Wall,
)
from src.pyphysarkanoid.config import CONFIG
from src.pyphysarkanoid.events import CollisionEvent
from src.pyphysarkanoid.game import Game
from src.pyphysarkanoid.interfaces import IPhysical, IRenderable
from src.pyphysarkanoid.level import Level
from src.pyphysarkanoid.physics import PhysicsWorld
from src.pyphysarkanoid.renderer import PygameRenderer


class PhysicsWorldTest(unittest.TestCase):
    def test_level_creates_blocks_and_bounce_lines(self) -> None:
        level = [
            "zzzzzzzzzzzzz",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "-------------",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
        ]

        level_entities = Level(level)
        blocks = level_entities.blocks
        bounce_lines = level_entities.bounce_lines
        PhysicsWorld([*blocks, *bounce_lines])

        self.assertEqual(len(blocks), 117)
        self.assertEqual(blocks[0].health, 260)
        self.assertEqual(blocks[13].health, 10)
        self.assertAlmostEqual(blocks[0].position.x, -3.75, places=6)
        self.assertAlmostEqual(blocks[12].position.x, 3.75, places=6)
        self.assertEqual(
            blocks[0].position.x - blocks[0].half_width,
            -CONFIG.world_width / 2,
        )
        self.assertEqual(
            blocks[12].position.x + blocks[12].half_width,
            CONFIG.world_width / 2,
        )
        self.assertAlmostEqual(bounce_lines[0].position.y, 5.85, places=6)
        self.assertGreaterEqual(bounce_lines[0].position.y, CONFIG.world_height / 3)
        self.assertTrue(
            all(
                block.position.y >= CONFIG.world_height / 3
                for block in blocks
            )
        )

    def test_level_rejects_invalid_dimensions(self) -> None:
        with self.assertRaises(ValueError):
            Level(["aaaaaaaaaaaaa"] * 9)

    def test_level_can_be_loaded_from_file(self) -> None:
        matrix = "\n".join(
            ["AAAAAAAAAAAAA"] + ["aaaaaaaaaaaaa"] * 9
        )

        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "level.txt"
            path.write_text(matrix, encoding="utf-8")
            level = Level.from_file(path)

        self.assertEqual(len(level.blocks), 130)
        self.assertIsInstance(level.blocks[0], StaticBlock)

    def test_level_uses_dot_for_empty_space(self) -> None:
        level = [
            ".aaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
        ]

        blocks = Level(level).blocks
        PhysicsWorld(blocks)

        self.assertEqual(len(blocks), 129)
        self.assertAlmostEqual(blocks[0].position.x, -3.125, places=6)
        self.assertAlmostEqual(blocks[1].position.x, -2.5, places=6)

    def test_level_treats_invalid_characters_as_empty_space(self) -> None:
        level = [
            "aaaaaa?aaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
        ]

        blocks = Level(level).blocks

        self.assertEqual(len(blocks), 129)

    def test_level_creates_static_blocks_for_uppercase_letters(self) -> None:
        level = [
            "AAAAAAAAAAAAA",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
            "aaaaaaaaaaaaa",
        ]

        blocks = Level(level).blocks

        self.assertEqual(len(blocks), 130)
        self.assertIsInstance(blocks[0], StaticBlock)
        self.assertEqual(blocks[0].health, 10)

    def test_game_accepts_level_instance(self) -> None:
        class RendererObserver:
            def __init__(self) -> None:
                self.entities = []

            def on_entity_added(self, entity) -> None:
                self.entities.append(entity)

            def on_entity_removed(self, entity) -> None:
                self.entities.remove(entity)

        level = ["aaaaaaaaaaaaa"] * 9 + ["-------------"]
        game = Game(
            renderer=RendererObserver(),
            physics=PhysicsWorld(),
            level=Level(level),
        )

        self.assertEqual(len(game.blocks), 117)
        self.assertEqual(len(game.bounce_lines), 1)
        self.assertEqual(len(game.entities), 121)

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
            DynamicBlock((0, 0), 0.5, 0.2),
        )

        for entity in entities:
            self.assertIsInstance(entity, Entity)
            self.assertIsInstance(entity, IPhysical)
            self.assertIsInstance(entity, IRenderable)

    def test_static_block_is_entity_with_immovable_physics_body(self) -> None:
        static_block = StaticBlock((0, 0), 0.5, 0.2)
        PhysicsWorld([static_block])

        self.assertIsInstance(static_block, Entity)
        self.assertNotIsInstance(static_block, DynamicBlock)
        self.assertEqual(static_block.body.type, b2_staticBody)

    def test_static_block_takes_ball_collision_damage(self) -> None:
        game = Game(
            renderer=type(
                "RendererObserver",
                (),
                {
                    "on_entity_added": lambda self, entity: None,
                    "on_entity_removed": lambda self, entity: None,
                },
            )(),
            physics=PhysicsWorld(),
            level=Level(["A............"] + ["aaaaaaaaaaaaa"] * 9),
        )
        static_block = game.blocks[0]
        static_block.health = 100
        game.ball.body.linearVelocity = (0, 3)

        game.on_collision(CollisionEvent(game.ball, static_block))

        self.assertEqual(static_block.reflection_progress, 0.0)
        self.assertEqual(
            static_block.health,
            100 - 3 * CONFIG.ball_damage_multiplier,
        )

    def test_collision_reports_damage_points(self) -> None:
        effects = []

        class RendererObserver:
            def on_entity_added(self, entity) -> None:
                pass

            def on_entity_removed(self, entity) -> None:
                pass

            def add_damage_effect(self, position, damage) -> None:
                effects.append((position, damage))

        game = Game(
            renderer=RendererObserver(),
            physics=PhysicsWorld(),
            level=Level(["A............"] + ["aaaaaaaaaaaaa"] * 9),
        )
        static_block = game.blocks[0]
        game.ball.body.linearVelocity = (0, 3)

        game.on_collision(CollisionEvent(game.ball, static_block))

        self.assertEqual(effects[0][1], 15)

    def test_damage_effect_fades_and_disappears(self) -> None:
        renderer = object.__new__(PygameRenderer)
        renderer.screen = Mock()
        renderer.damage_font = Mock()
        renderer.damage_font.render.return_value.get_width.return_value = 10
        renderer.damage_font.render.return_value.get_height.return_value = 10
        renderer.damage_font.render.return_value.get_rect.return_value = Mock()
        renderer.damage_effects = [
            ((0, 0), 15, 0.99),
        ]

        with patch(
            "src.pyphysarkanoid.renderer.pygame.transform.smoothscale"
        ) as smoothscale:
            smoothscale.return_value = Mock()
            renderer._draw_damage_effects()

        smoothscale.return_value.set_alpha.assert_called_once_with(3)
        self.assertEqual(len(renderer.damage_effects), 1)

        renderer.damage_effects[0] = ((0, 0), 15, 1.0)
        renderer._draw_damage_effects()

        self.assertEqual(renderer.damage_effects, [])

    def test_static_block_reflection_moves_and_finishes(self) -> None:
        static_block = StaticBlock((0, 0), 0.5, 0.2)

        static_block.show_reflection()
        static_block.update_physics(0.175)

        self.assertEqual(static_block.reflection_progress, 0.5)

        static_block.update_physics(0.175)

        self.assertIsNone(static_block.reflection_progress)

    def test_static_block_takes_dynamic_block_collision_damage(self) -> None:
        game = Game(
            renderer=type(
                "RendererObserver",
                (),
                {
                    "on_entity_added": lambda self, entity: None,
                    "on_entity_removed": lambda self, entity: None,
                },
            )(),
            physics=PhysicsWorld(),
            level=Level(["A............"] + ["aaaaaaaaaaaaa"] * 9),
        )
        static_block = game.blocks[0]
        dynamic_block = game.blocks[1]
        static_block.health = 100
        dynamic_block.health = 100
        dynamic_block.body.linearVelocity = (3, 0)

        game.on_collision(CollisionEvent(dynamic_block, static_block))

        self.assertEqual(
            static_block.health,
            100 - 3 * CONFIG.block_damage_multiplier,
        )

    def test_wall_is_an_independent_physical_entity(self) -> None:
        wall = Wall((0, 0), 0.2, 4)

        self.assertIsInstance(wall, Entity)
        self.assertIsInstance(wall, IPhysical)
        self.assertIsInstance(wall, IRenderable)

    def test_wall_uses_chamfered_path_with_2_pixel_orange_lines(self) -> None:
        path_points = (
            (-4, 0),
            (-4, 9),
            (-3, 10),
            (3, 10),
            (4, 9),
            (4, 0),
        )
        wall = Wall((0, 0), 0, 0, path_points)
        PhysicsWorld([wall])

        self.assertEqual(wall.path_points, path_points)
        self.assertEqual(len(wall.body.fixtures), 5)
        self.assertEqual(path_points[2][0] - path_points[1][0], 1)
        self.assertEqual(path_points[2][1] - path_points[1][1], 1)
        self.assertEqual(path_points[3][1], path_points[2][1])

        renderer = object.__new__(PygameRenderer)
        renderer.screen = Mock()
        position = type("Position", (), {"x": 0, "y": 0})()

        with patch("src.pyphysarkanoid.renderer.pygame.draw.line") as draw_line:
            renderer.draw_wall(
                position,
                0,
                0,
                0,
                path_points,
            )

        self.assertEqual(draw_line.call_count, 5)
        for call in draw_line.call_args_list:
            self.assertEqual(call.args[1], (255, 165, 0))
            self.assertEqual(call.args[4], 2)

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
        block = DynamicBlock((0, 3), 0.5, 0.2)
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
        block.health = 100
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
        block.health = 100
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
        block_a.health = 100
        block_b.health = 100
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
                initial_health,
            ) -> None:
                self.health = health
                self.angle = angle

        block = DynamicBlock((0, 0), 0.5, 0.2)
        PhysicsWorld([block])
        renderer = Renderer()

        block.render(renderer)

        self.assertEqual(renderer.health, 100)
        self.assertEqual(renderer.angle, block.body.angle)

    def test_health_is_formatted_as_integer(self) -> None:
        self.assertEqual(PygameRenderer.format_health(98.6), "98")

    def test_block_health_display_is_configurable(self) -> None:
        renderer = object.__new__(PygameRenderer)
        renderer.screen = Mock()
        renderer.health_font = Mock()
        position = type("Position", (), {"x": 0, "y": 0})()

        with patch(
            "src.pyphysarkanoid.renderer.CONFIG",
            type(
                "Config",
                (),
                {
                    "show_block_health": False,
                    "pixels_per_meter": CONFIG.pixels_per_meter,
                    "screen_width": CONFIG.screen_width,
                    "screen_height": CONFIG.screen_height,
                },
            )(),
        ), patch("src.pyphysarkanoid.renderer.pygame.draw.polygon"):
            renderer.draw_block(position, 0.5, 0.2, 100, 0)

        renderer.health_font.render.assert_not_called()

        with patch(
            "src.pyphysarkanoid.renderer.CONFIG",
            type(
                "Config",
                (),
                {
                    "show_block_health": True,
                    "pixels_per_meter": CONFIG.pixels_per_meter,
                    "screen_width": CONFIG.screen_width,
                    "screen_height": CONFIG.screen_height,
                },
            )(),
        ), patch("src.pyphysarkanoid.renderer.pygame.draw.polygon"):
            renderer.draw_block(position, 0.5, 0.2, 100, 0)

        renderer.health_font.render.assert_called_once()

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

    def test_block_has_health_dependent_colors(self) -> None:
        renderer = object.__new__(PygameRenderer)
        renderer.screen = Mock()
        renderer.health_font = Mock()
        renderer.health_font.render.return_value.get_rect.return_value = Mock()
        position = type("Position", (), {"x": 0, "y": 0})()

        with patch("src.pyphysarkanoid.renderer.pygame.draw.polygon") as draw_polygon:
            renderer.draw_block(position, 0.5, 0.2, 50, 0, 100)

            fill_call, outline_call = draw_polygon.call_args_list
            self.assertEqual(outline_call.args[1], PygameRenderer.health_to_color(100))
            self.assertEqual(fill_call.args[1], PygameRenderer.health_to_color(100, 0.5))
        self.assertEqual(outline_call.kwargs["width"], 2)

    def test_block_reflection_is_white_and_five_pixels_wide(self) -> None:
        renderer = object.__new__(PygameRenderer)
        renderer.screen = Mock()
        renderer.health_font = Mock()
        renderer.health_font.render.return_value.get_rect.return_value = Mock()
        position = type("Position", (), {"x": 0, "y": 0})()

        with (
            patch("src.pyphysarkanoid.renderer.pygame.draw.polygon"),
            patch("src.pyphysarkanoid.renderer.pygame.draw.line") as draw_line,
        ):
            renderer.draw_block(
                position,
                0.5,
                0.2,
                100,
                0,
                100,
                0.5,
            )

        draw_line.assert_called_once()
        self.assertEqual(draw_line.call_args.args[1], (255, 255, 255))
        self.assertEqual(draw_line.call_args.args[4], 5)

    def test_block_border_color_depends_on_initial_health(self) -> None:
        self.assertNotEqual(
            PygameRenderer.health_to_color(10),
            PygameRenderer.health_to_color(260),
        )


if __name__ == "__main__":
    unittest.main()
