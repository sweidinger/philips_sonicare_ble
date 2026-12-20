"""The preferred adapter next to the fixed Bluetooth adapter option.

A fixed adapter leaves Home Assistant nothing to rank and nowhere else to
go, so the preferred-adapter wait and the move to another adapter both
stand down while one is set.
"""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from custom_components.philips_sonicare_ble import transport as tr
from custom_components.philips_sonicare_ble.const import (
    BLUETOOTH_ADAPTER_AUTO,
    CONF_BLUETOOTH_ADAPTER,
)
from custom_components.philips_sonicare_ble.exceptions import TransportError

from .test_stored_session import _bare_coordinator

ADDRESS = "AA:BB:CC:DD:EE:FF"
HCI1 = "00:0A:CD:46:B2:2D"


class _Policy:
    def __init__(self):
        self.waits = 0

    async def wait_for_preferred(self, hass, address):
        self.waits += 1
        return False


def _transport(monkeypatch, fixed):
    transport = tr.BleakTransport(
        SimpleNamespace(), ADDRESS, bluetooth_adapter=lambda: fixed
    )
    transport.path_policy = _Policy()
    # Out of range: the connect stops right after the wait would have run.
    monkeypatch.setattr(transport, "_connect_device", lambda: None)
    return transport


@pytest.mark.parametrize("fixed", [None, BLUETOOTH_ADAPTER_AUTO])
async def test_connect_waits_for_the_preferred_scanner(monkeypatch, fixed):
    transport = _transport(monkeypatch, fixed)
    with pytest.raises(TransportError):
        await transport.connect()
    assert transport.path_policy.waits == 1


async def test_fixed_adapter_skips_the_wait(monkeypatch):
    transport = _transport(monkeypatch, HCI1)
    with pytest.raises(TransportError):
        await transport.connect()
    assert transport.path_policy.waits == 0


def test_connected_source_names_the_scanner():
    transport = tr.BleakTransport(SimpleNamespace(), ADDRESS)
    assert transport.connected_source is None
    transport._connected_scanner = SimpleNamespace(source=HCI1)
    assert transport.connected_source == HCI1


@pytest.mark.parametrize(
    ("options", "fixed"),
    [
        ({}, False),
        ({CONF_BLUETOOTH_ADAPTER: BLUETOOTH_ADAPTER_AUTO}, False),
        ({CONF_BLUETOOTH_ADAPTER: HCI1}, True),
    ],
)
def test_fixed_adapter_is_recognised(options, fixed):
    c = _bare_coordinator()
    c.entry = SimpleNamespace(options=options)
    assert c._has_fixed_adapter() is fixed
