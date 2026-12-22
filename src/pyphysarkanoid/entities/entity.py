from typing import Any

from ..interfaces import IPhysical, Position


class Entity(IPhysical):
    """@brief Gemeinsame Basisklasse aller Spielentitäten."""

    def __init__(self) -> None:
        """@brief Initialisiert eine Entität ohne Box2D-Körper."""

        self.body: Any | None = None

    def _ensure_body_not_created(self) -> None:
        """@brief Prüft, ob bereits ein physikalischer Körper existiert.

        @exception RuntimeError Wenn bereits ein Körper registriert ist.
        """
        if self.body is not None:
            raise RuntimeError(
                f"{type(self).__name__} besitzt bereits einen Physik-Körper"
            )

    def _require_body(self) -> Any:
        """@brief Liefert den vorhandenen Box2D-Körper.

        @return Registrierter Box2D-Körper.
        @exception RuntimeError Wenn noch kein Körper registriert ist.
        """
        if self.body is None:
            raise RuntimeError(
                f"{type(self).__name__} wurde noch nicht "
                "an eine Physik-Welt angehängt"
            )
        return self.body

    def update_physics(self, time_step: float) -> None:
        """@brief Standard-Physik-Aktualisierung ohne zusätzliche Wirkung.

        @param time_step Dauer des aktuellen Physik-Schritts.
        """

        pass

    def update_physics_after_step(self) -> None:
        """@brief Standard-Aktualisierung nach dem Welt-Schritt."""

        pass

    @property
    def position(self) -> Position:
        """@brief Liefert die Position des Box2D-Körpers.

        @return Aktuelle Position in Weltkoordinaten.
        """

        return self._require_body().position
