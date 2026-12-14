"""Deebot T30C Gen2 Capabilities (r0321c).

deebot-client ships the T30C Gen2 as ``viq3mw``. This module takes that
definition and applies the corrections found on R2-D2 (firmware 1.41.0):

- no efficiency mode, and no "mop only" sweep mode (work mode replaces it)
- only the brush, filter and side brush lifespans are reported
- the station state comes from getWorkState

It also adds the fork's own capabilities: scenarios and the app settings.
"""

from __future__ import annotations

from dataclasses import dataclass, fields, replace

from deebot_client.capabilities import CapabilityEvent
from deebot_client.commands.json.life_span import GetLifeSpan
from deebot_client.commands.json.work_state import GetWorkState
from deebot_client.events import LifeSpan, StationEvent
from deebot_client.hardware.viq3mw import get_device_info as get_upstream_device_info
from deebot_client.models import StaticDeviceInfo

from .app_settings import AppSettings
from .scenario import (
    CapabilityScenario,
    CleanScenario,
    GetScenarios,
    ScenarioCapabilities,
    ScenariosEvent,
)

LIFESPANS = (LifeSpan.BRUSH, LifeSpan.FILTER, LifeSpan.SIDE_BRUSH)


@dataclass(frozen=True, kw_only=True)
class T30CCapabilities(ScenarioCapabilities):
    """T30C capabilities, including the settings from the ECOVACS app."""

    app_settings: AppSettings | None = None


def get_device_info() -> StaticDeviceInfo:
    """Get device info for this model."""
    upstream = get_upstream_device_info()
    caps = upstream.capabilities
    assert caps.settings is not None
    assert caps.station is not None

    corrected = {
        "life_span": replace(
            caps.life_span, types=LIFESPANS, get=[GetLifeSpan(list(LIFESPANS))]
        ),
        "settings": replace(caps.settings, efficiency_mode=None, sweep_mode=None),
        "station": replace(
            caps.station, state=CapabilityEvent(StationEvent, [GetWorkState()])
        ),
    }
    return replace(
        upstream,
        capabilities=T30CCapabilities(
            **{
                field.name: corrected.get(field.name, getattr(caps, field.name))
                for field in fields(caps)
                if field.init
            },
            app_settings=AppSettings(),
            scenario=CapabilityScenario(
                ScenariosEvent, [GetScenarios()], CleanScenario
            ),
        ),
    )
