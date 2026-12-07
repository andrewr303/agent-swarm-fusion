"""Agent Board policy for runtime-form provider calls."""
from __future__ import annotations

from ..formation_board import ProviderCoordination

# These forms depend on isolation for independent proposals, judging or races.
_INDEPENDENT = {"delphi", "hedged_race", "refute_panel", "tournament"}


class FormCoordination(ProviderCoordination):
    def __init__(self, form: str):
        super().__init__(form, independent=form in _INDEPENDENT)
