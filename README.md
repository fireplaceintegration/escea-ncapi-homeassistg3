# Escea Fireplace (Gen 3 NCAPI) for Home Assistant

One integration for **both gas and electric** Escea Gen 3 fires. It asks the fire
what it is and only shows the controls that fire supports:

| You get | Gas | Electric |
|---|---|---|
| Fire on/off + target temperature (10-38 C) + room temperature | yes | yes |
| Fan boost switch | yes | no |
| Flame effect switch | yes | no |
| "Fire state" sensor (starting, igniting, heating, ...) | yes | yes |
| Diagnostics: "Remote connected", "Errors stored" | yes | yes |

This guide assumes **Windows and no Home Assistant experience**. Take it step by step.

---

## Part 1 - Get the fire ready (5 minutes, using your phone)

1. Fire must be a **Gen 3** (WiFi remote) with firmware **1.5.9 or newer**.
2. Open the **Escea Smartheat** app, connect to the fire over Bluetooth (you need its PIN).
3. Menu -> **Fire Wi-Fi Settings**: connect the fire to your **2.4 GHz** WiFi
   (5 GHz is not supported). Write down the **IP address** shown there.
4. Menu -> **Fire Settings** -> **Escea NCAPI Settings** -> switch **ON**.
   If it is missing, use **Check for Updates** in the same menu, wait 2-3 minutes, and look again.
5. In your **router**, create a **DHCP reservation** for the fire's MAC address so its IP
   never changes. (Search for your router's name + "DHCP reservation".)

### Quick check that the fire answers
On your Windows PC (same network), open a web browser and go to:

    http://YOUR-FIRE-IP/

You should see a block of text starting with `{"protocol_version": ...`. If you do,
everything on the fire side is working. If not, see Troubleshooting at the bottom.

---

## Part 2 - Install Home Assistant on Windows (using Docker Desktop)

Home Assistant is the program that will talk to your fire. The simplest way to run it
on a Windows PC is inside Docker Desktop.

1. Download and install **Docker Desktop for Windows**: https://www.docker.com/products/docker-desktop/
   Accept the defaults (it may ask you to restart and to enable WSL 2 - say yes).
2. Start Docker Desktop and wait until it says it is running.
3. Make a folder for Home Assistant's data, for example `C:\homeassistant`.
4. Open **PowerShell** (Start menu -> type "PowerShell") and paste this (one line):

       docker run -d --name homeassistant --restart unless-stopped -p 8123:8123 -v C:\homeassistant:/config ghcr.io/home-assistant/home-assistant:stable

   The first run downloads about 1 GB, so give it a few minutes.
5. In your browser go to **http://localhost:8123**. The first start can take a couple
   of minutes. You will be asked to create a user - choose any name and password.
   Click through the remaining screens (location, units, etc.).

That's Home Assistant running. The PC must stay on for it to control the fire.

---

## Part 3 - Install this integration

1. Unzip the download. Inside is a folder `custom_components`.
2. Copy the folder **`custom_components\escea_ncapi`** into `C:\homeassistant\custom_components\`
   (create the `custom_components` folder first if it does not exist).
   You should end up with `C:\homeassistant\custom_components\escea_ncapi\manifest.json`.
3. Restart Home Assistant. In PowerShell:

       docker restart homeassistant

   Wait about a minute, then refresh the browser page.
4. In Home Assistant: **Settings -> Devices & services -> + Add integration**,
   search for **Escea**, pick **Escea Fireplace (NCAPI, Gen 3)**.
   (If it doesn't appear, press Ctrl+F5 to refresh the page, and check step 2's folder path.)
5. Type the fire's **IP address** and click Submit.

Your fire now shows up under **Settings -> Devices & services -> Escea Fireplace**.
Click the device to see its controls. Click the **Fire** tile to turn it on/off or set the
temperature. To put it on your home screen: **Overview -> pencil icon -> + Add card ->
Thermostat** and choose the fire.

> Gas fires: if you turn **Flame effect** on while **Fan boost** is on (or the reverse),
> the fire switches the other one off. That is how the fire itself behaves.

---

## Part 4 - Try it without the real fire (optional)

If you want to experiment safely, `tools\fake_fire.py` pretends to be a fire.
You need Python 3 (https://www.python.org/downloads/ - tick "Add to PATH") and then in PowerShell:

    pip install aiohttp
    python tools\fake_fire.py --type gas --port 8080

Add the integration with the host `host.docker.internal:8080` (Docker Desktop's name for your PC).
Run a second copy with `--type electric --port 8081 --serial 222222` to see the electric version
(it has no fan boost / flame effect switches).

---

## Troubleshooting

* **"Could not reach the fire"** - check: the IP is right; the PC and fire are on the same
  home network; NCAPI is switched ON in Smartheat; the fire is on 2.4 GHz WiFi.
  Test `http://FIRE-IP/` in a browser first.
* **Fire won't turn on, but the app says "Remote connected: off"** - the fire only starts when
  it has recently heard from its remote (it checks in about every 30 seconds). Check the
  remote's batteries and that it is in range.
* **Room temperature shows "unknown"** - same cause; it appears once the remote has reported in.
* **Entities show "unavailable" now and then** - the fire may be busy. The integration polls gently
  (every 15 seconds) and retries; brief gaps are normal.
* **The fire's IP changed** - Settings -> Devices & services -> Escea -> three dots -> **Reconfigure**.
* **Smartheat app remote control** - once finished, use **Forget Fire** in the Smartheat app on
  the phone you used for setup, as Escea's guide advises.
* **Looking at logs** - Settings -> System -> Logs. For more detail, add to
  `C:\homeassistant\configuration.yaml`:

      logger:
        default: warning
        logs:
          custom_components.escea_ncapi: debug

  then `docker restart homeassistant`.

## Notes for developers

* Protocol: Escea document 640051_0 (NCAPI). GET `/` = state JSON, POST `/?on=true&...` = commands,
  temperatures in deci-Celsius.
* The client serialises requests, keeps 0.5 s between them and retries on HTTP 408.
* Tests: `pip install pytest-homeassistant-custom-component` then `pytest` (runs against `tools/fake_fire.py`).
