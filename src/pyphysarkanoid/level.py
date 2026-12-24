from collections.abc import Sequence
from pathlib import Path

from .config import CONFIG
from .entities import BounceLine, DynamicBlock, StaticBlock


class Level:
    """@brief Erstellt die Entitäten einer 10×13-Levelmatrix."""

    def __init__(self, matrix: str | Sequence[str]) -> None:
        """@brief Initialisiert ein Level aus einer Buchstabenmatrix.

        @param matrix Mehrzeiliger Leveltext oder Liste mit zehn Zeilen.
        """

        rows = matrix.splitlines() if isinstance(matrix, str) else list(matrix)
        if len(rows) != 10:
            raise ValueError("Ein Level muss genau 10 Zeilen haben.")

        self.blocks: list[DynamicBlock | StaticBlock] = []
        self.bounce_lines: list[BounceLine] = []
        column_step = (
            CONFIG.block_half_width * 2 + CONFIG.block_spacing_x
        )
        row_step = (
            CONFIG.block_half_height * 2 + CONFIG.block_spacing_y
        )
        first_column_x = -(13 - 1) * column_step / 2
        for row_index, row in enumerate(rows):
            if len(row) != 13:
                raise ValueError("Eine Levelzeile muss genau 13 Zeichen haben.")
            if row == "-" * 13:
                self.bounce_lines.append(
                    BounceLine(
                        (
                            0,
                            CONFIG.block_start_y - row_index * row_step,
                        ),
                        CONFIG.bounce_line_length,
                    )
                )
                continue

            y_position = CONFIG.block_start_y - row_index * row_step
            for column_index, character in enumerate(row):
                if (
                    character < "a" or character > "z"
                ) and (
                    character < "A" or character > "Z"
                ):
                    continue
                if "a" <= character <= "z":
                    health = (ord(character) - ord("a") + 1) * 10
                    block_type = DynamicBlock
                else:
                    health = (ord(character) - ord("A") + 1) * 10
                    block_type = StaticBlock
                self.blocks.append(
                    block_type(
                        (
                            first_column_x + column_index * column_step,
                            y_position,
                        ),
                        CONFIG.block_half_width,
                        CONFIG.block_half_height,
                        health,
                    )
                )

    @classmethod
    def from_file(cls, path: str | Path) -> "Level":
        """@brief Lädt ein Level aus einer UTF-8-Datei.

        @param path Pfad zur Leveldatei.
        @return Neues Level aus dem Dateiinhalt.
        """

        return cls(Path(path).read_text(encoding="utf-8"))
