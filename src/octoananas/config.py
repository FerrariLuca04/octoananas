"""Configurazione globale e per-file. Le scelte locali hanno sempre precedenza."""

from __future__ import annotations

from dataclasses import dataclass, field, replace
from copy import deepcopy
from typing import Mapping


@dataclass
class Settings:
    """Impostazioni di lettura e selezione.

    Attributes
    ----------
    default_cuts:
        Tagli nominati applicati per default ai dataset, se i branch esistono.
        Il DataFrame originale non viene modificato.
    strict_default_cuts:
        Se True, l'assenza di un branch richiesto da un taglio genera un errore.
    skip_non_scalar:
        Se True, i rami vettoriali e a oggetti non vengono caricati nella tabella.
    """

    default_cuts: dict[str, str] = field(default_factory=lambda: {"eventi_validi": "module.good"})
    strict_default_cuts: bool = False
    skip_non_scalar: bool = True


_settings = Settings()


def get_settings() -> Settings:
    """Restituisce una copia indipendente delle impostazioni attuali."""
    return deepcopy(_settings)


def configure(*, default_cuts: Mapping[str, str] | None = None,
              strict_default_cuts: bool | None = None,
              skip_non_scalar: bool | None = None) -> Settings:
    """Modifica le impostazioni usate dalle nuove aperture di file.

    ``default_cuts={}`` disattiva i filtri automatici. Le modifiche non
    alterano i file aperti in precedenza.
    """
    global _settings
    changes = {}
    if default_cuts is not None:
        changes["default_cuts"] = dict(default_cuts)
    if strict_default_cuts is not None:
        changes["strict_default_cuts"] = bool(strict_default_cuts)
    if skip_non_scalar is not None:
        changes["skip_non_scalar"] = bool(skip_non_scalar)
    _settings = replace(_settings, **changes)
    return get_settings()


def reset_settings() -> Settings:
    """Ripristina la configurazione iniziale."""
    global _settings
    _settings = Settings()
    return get_settings()
