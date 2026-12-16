"""A fake Escea Gen 3 fire that follows the NCAPI spec (document 640051_0).

Use it to try the integration without touching a real fire:

    python fake_fire.py --type gas --port 8080
    python fake_fire.py --type electric --port 8081

Then add the integration in Home Assistant using host  <this-pc-ip>:8080
(only if your build of the integration accepts host:port; otherwise use --port 80).

It enforces the spec's rules: 400 on empty/duplicate/invalid parameters, 400 when
both fan_boost and flame_effect are turned on together, and it is case-insensitive.
"""

from __future__ import annotations

import argparse
import asyncio
import time

from aiohttp import web

VALID_PARAMS = {"on", "fan_boost", "flame_effect", "target_temp_deci_c"}


def make_app(fire_type: str, serial: str) -> web.Application:
    fire = {
        "protocol_version": "1",
        "fire_type": fire_type,
        "state": "off",
        "fan_boost": False,
        "flame_effect": False,
        "target_temp_deci_c": 210,
        "room_temp_deci_c": 185,
        "remote_present": True,
        "serial_number": serial,
        "errors": False,
    }
    pending: dict = {"task": None}
    last_request = {"t": 0.0}
    min_gap = 0.05  # be a little rude to clients that hammer us, like the real fire

    def too_fast() -> bool:
        now = time.monotonic()
        busy = (now - last_request["t"]) < min_gap
        last_request["t"] = now
        return busy

    async def run_sequence(turn_on: bool) -> None:
        """Walk through the spec's normal state sequence (sped up for demos)."""
        seq = ["starting", "igniting", "heating"] if turn_on else ["shutting_down", "off"]
        for s in seq:
            if fire_type == "electric" and s in ("igniting",):
                continue
            fire["state"] = s
            await asyncio.sleep(3)

    def set_on(turn_on: bool) -> None:
        if pending["task"] and not pending["task"].done():
            pending["task"].cancel()
        pending["task"] = asyncio.get_event_loop().create_task(run_sequence(turn_on))

    async def get(_: web.Request) -> web.Response:
        if too_fast():
            return web.Response(status=408)
        return web.json_response(fire)

    async def post(request: web.Request) -> web.Response:
        if too_fast():
            return web.Response(status=408)
        if len(request.query_string) > 511:
            return web.Response(status=414)
        items = request.query.items()
        keys = [k.lower() for k, _ in items]
        if not keys or len(keys) != len(set(keys)):
            return web.Response(status=400)  # empty or duplicate parameters

        parsed: dict = {}
        for k, v in items:
            k, v = k.lower(), v.lower()
            if k not in VALID_PARAMS:
                return web.Response(status=400)
            if k == "target_temp_deci_c":
                if not v.isdigit() or not (100 <= int(v) <= 380):
                    return web.Response(status=400)
                parsed[k] = int(v)
            else:
                if v not in ("true", "false"):
                    return web.Response(status=400)
                parsed[k] = v == "true"

        if fire_type == "electric" and ({"fan_boost", "flame_effect"} & parsed.keys()):
            return web.Response(status=400)  # spec: "Gas only"
        if parsed.get("fan_boost") and parsed.get("flame_effect"):
            return web.Response(status=400)  # mutually exclusive when both requested on

        # Valid: apply everything.
        if parsed.get("fan_boost"):
            fire["flame_effect"] = False
        if parsed.get("flame_effect"):
            fire["fan_boost"] = False
        for k in ("fan_boost", "flame_effect", "target_temp_deci_c"):
            if k in parsed:
                fire[k] = parsed[k]
        if "on" in parsed:
            set_on(parsed["on"])
        return web.Response(status=200)

    app = web.Application()
    app.router.add_get("/", get)
    app.router.add_post("/", post)
    return app


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--type", choices=["gas", "electric"], default="gas")
    ap.add_argument("--port", type=int, default=8080)
    ap.add_argument("--serial", default="999997")
    a = ap.parse_args()
    web.run_app(make_app(a.type, a.serial), port=a.port)
