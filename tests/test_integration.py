"""End-to-end tests: real Home Assistant + the fake fire from tools/fake_fire.py."""

from __future__ import annotations

import sys
from pathlib import Path

import pytest
from aiohttp import web
from homeassistant.const import CONF_HOST
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from pytest_homeassistant_custom_component.common import MockConfigEntry

sys.path.insert(0, str(Path(__file__).parent.parent / "tools"))
from fake_fire import make_app  # noqa: E402

DOMAIN = "escea_ncapi"


async def _start(fire_type: str, serial: str):
    runner = web.AppRunner(make_app(fire_type, serial))
    await runner.setup()
    site = web.TCPSite(runner, "127.0.0.1", 0)
    await site.start()
    port = site._server.sockets[0].getsockname()[1]
    return runner, f"127.0.0.1:{port}"


async def _setup(hass: HomeAssistant, host: str):
    entry = MockConfigEntry(domain=DOMAIN, data={CONF_HOST: host})
    entry.add_to_hass(hass)
    assert await hass.config_entries.async_setup(entry.entry_id)
    await hass.async_block_till_done()
    return entry


def _entities(hass, entry):
    reg = er.async_get(hass)
    return {e.domain + "." + (e.translation_key or "climate"): e for e in
            er.async_entries_for_config_entry(reg, entry.entry_id)}


@pytest.mark.usefixtures("socket_enabled")
async def test_gas_fire_has_switches(hass: HomeAssistant) -> None:
    runner, host = await _start("gas", "111111")
    try:
        entry = await _setup(hass, host)
        ents = _entities(hass, entry)
        assert "climate.climate" in ents or any(k.startswith("climate") for k in ents)
        assert "switch.fan_boost" in ents
        assert "switch.flame_effect" in ents
        assert "sensor.fire_state" in ents
        assert "binary_sensor.remote_present" in ents
    finally:
        await runner.cleanup()


@pytest.mark.usefixtures("socket_enabled")
async def test_electric_fire_has_no_switches(hass: HomeAssistant) -> None:
    runner, host = await _start("electric", "222222")
    try:
        entry = await _setup(hass, host)
        ents = _entities(hass, entry)
        assert not any(k.startswith("switch.") for k in ents)
        assert any(k.startswith("climate") for k in ents)
    finally:
        await runner.cleanup()


@pytest.mark.usefixtures("socket_enabled")
async def test_climate_controls(hass: HomeAssistant) -> None:
    runner, host = await _start("gas", "333333")
    try:
        entry = await _setup(hass, host)
        climate_id = next(
            e.entity_id for e in er.async_entries_for_config_entry(
                er.async_get(hass), entry.entry_id) if e.domain == "climate"
        )
        state = hass.states.get(climate_id)
        assert state.state == "off"
        assert state.attributes["current_temperature"] == 18.5
        assert state.attributes["temperature"] == 21.0
        assert state.attributes["min_temp"] == 10 and state.attributes["max_temp"] == 38

        await hass.services.async_call(
            "climate", "set_temperature",
            {"entity_id": climate_id, "temperature": 24.5}, blocking=True)
        assert hass.states.get(climate_id).attributes["temperature"] == 24.5

        # Turning the flame effect on then fan boost on: the fire makes them exclusive.
        reg = er.async_get(hass)
        flame = next(e.entity_id for e in er.async_entries_for_config_entry(reg, entry.entry_id)
                     if e.translation_key == "flame_effect")
        fan = next(e.entity_id for e in er.async_entries_for_config_entry(reg, entry.entry_id)
                   if e.translation_key == "fan_boost")
        await hass.services.async_call("switch", "turn_on", {"entity_id": flame}, blocking=True)
        assert hass.states.get(flame).state == "on"
        await hass.services.async_call("switch", "turn_on", {"entity_id": fan}, blocking=True)
        assert hass.states.get(fan).state == "on"
        assert hass.states.get(flame).state == "off"
    finally:
        await runner.cleanup()


@pytest.mark.usefixtures("socket_enabled")
async def test_config_flow_ok_and_bad_host(hass: HomeAssistant) -> None:
    runner, host = await _start("gas", "444444")
    try:
        result = await hass.config_entries.flow.async_init(DOMAIN, context={"source": "user"})
        assert result["type"] == "form"

        bad = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: "127.0.0.1:1"})
        assert bad["errors"] == {"base": "cannot_connect"}

        good = await hass.config_entries.flow.async_configure(
            result["flow_id"], {CONF_HOST: host})
        assert good["type"] == "create_entry"
        assert good["result"].unique_id == "444444"
        await hass.async_block_till_done()
    finally:
        await runner.cleanup()
