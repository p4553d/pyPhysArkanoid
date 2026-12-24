from dataclasses import dataclass


@dataclass(frozen=True)
class Config:
    """@brief Zentrale Laufzeit- und Spielkonfiguration."""

    screen_width: int = 800
    screen_height: int = 1000
    fps: int = 60
    
    time_step: float = 1.0 / 60.0
    pixels_per_meter: float = 100.0

    world_width: float = 8.0
    world_height: float = 10.0

    paddle_y: float = 0.6
    paddle_half_width: float = 1.2
    paddle_half_height: float = 0.08
    paddle_curve_radius: float = 7.0
    paddle_speed: float = 8.0
    paddle_damage_multiplier: float = 75.0

    wall_corner_cut: float = 1.0

    ball_radius: float = 0.15
    ball_start_x: float = 0.0
    ball_start_y: float = 3.0
    ball_speed_x: float = 4.5
    ball_speed_y: float = 5.0
    ball_vertical_kick_duration: float = 7.0
    ball_damage_multiplier: float = 5.0

    block_rows: int = 10
    block_columns: int = 13
    block_half_width: float = 0.25
    block_half_height: float = 0.15
    block_spacing_x: float = 0.125
    block_spacing_y: float = 0.15
    block_start_y: float = 9.0
    block_damage_multiplier: float = 1.0
    show_block_health: bool = False

    bounce_line_y: float = 2.5
    bounce_line_length: float = 8.0
    bounce_line_impulse: float = 15.0
    bounce_line_torque: float = 3.0

    velocity_iterations: int = 8
    position_iterations: int = 3


CONFIG = Config()
