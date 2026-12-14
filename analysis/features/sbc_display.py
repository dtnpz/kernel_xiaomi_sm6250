"""Offline SBC display decision for one active A2DP session. No device calls."""
from dataclasses import dataclass
from enum import Enum


class Preference(Enum):
    UNKNOWN = "unknown"
    ON = "on"
    OFF = "off"


@dataclass(frozen=True)
class Playback:
    # Opaque per-session counter, never a Bluetooth address.
    session: int
    codec: str
    mode: str
    sample_rate_hz: int
    bitpool: int
    target_bps: int
    offload_confirmed: bool


@dataclass(frozen=True)
class Display:
    checked: bool | None
    enabled: bool
    badge: str | None


def display(preference: Preference, *, service_ready: bool, capable: bool,
            active_session: int | None, playback: Playback | None) -> Display:
    """A preference is intent. A badge describes the confirmed active stream."""
    if not isinstance(preference, Preference):
        raise ValueError("invalid preference")
    if type(service_ready) is not bool or type(capable) is not bool:
        raise ValueError("invalid service state")
    checked = None if preference is Preference.UNKNOWN else preference is Preference.ON
    enabled = service_ready and capable and checked is not None
    if active_session is not None and (type(active_session) is not int or active_session < 0):
        raise ValueError("invalid session")
    if (not service_ready or not capable or active_session is None or playback is None
            or type(playback.session) is not int or playback.session != active_session):
        return Display(checked, enabled, None)
    if playback.codec != "SBC":
        return Display(checked, enabled, None)
    verified = (playback.offload_confirmed is True and playback.mode == "DUAL_CHANNEL"
                and playback.sample_rate_hz == 44100 and playback.bitpool == 38
                and playback.target_bps == 453000)
    return Display(checked, enabled, "SBC-XQ" if verified else "SBC")
