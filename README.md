# Sunsa Smart Blinds Wand Integration
![](https://github.com/r01k/ha_sunsa/blob/master/assets/branding/logo%402x.png)
---
Monitor and control your Sunsa blinds wands from Home Assistant.

- Control the position of the blinds.
- Tilt the blinds closed in either direction (optional).
- Monitor the wands battery level.
- Monitor other wand sensors.
- See wands diagnostic info.

This custom Home Assistant component integrates the 
[Sunsa Smart Blinds Wands](https://sunsawands.com/) by leveraging the public Sunsa REST 
cloud API. All the wands in your Sunsa account will be added to Home Assistant as cover 
entities of type blind.


## Covers and actions
Each wand has a cover where position 100 is open and 0 is closed in the default closing
direction of the wand.

To close a blind in either direction from that cover, use the
`sunsa.set_absolute_position` action: 0 is open, -100 is closed left or up, and 100 is
closed right or down.

Sunsa moves in steps of 10, so it can round the position you ask for.

### Tilt cover
From version 1.1.0, and on Home Assistant 2026.12 or later, each wand also has a second
cover that uses the tilt actions. Tilt 0 is closed right or down, 50 is open and 100 is
closed left or up.

The tilt cover is disabled by default. To enable it, open the device of the wand in
`Settings > Devices & services > Sunsa`. If you update from an older version, a repair in
`Settings > Repairs` asks you once whether to enable the tilt covers or keep only the
position covers.

> [!IMPORTANT]
> **Read this before you enable tilt**
>
> **Nothing switches to tilt by itself.** Your automations, scripts, scenes, dashboards and
> voice assistants keep using the position cover. To use tilt, you have to
> [change each of them yourself](#moving-an-automation-to-tilt).
>
> - Keep the position covers enabled. Google Assistant and Assist can't open or close a
>   tilt cover.
> - Each blind gets a second cover. Dashboards and voice assistants that add covers
>   automatically may show both.
> - Triggers for blinds that opened or closed in an area, on a device or with a label run
>   twice, once for each cover.
> - Tilt actions on an area, a label or all covers now move your blinds.
> - Vertical blinds are still drawn with horizontal slats.
> - If you go back to 1.0.1, the tilt covers stop working.

#### Moving an automation to tilt
In each automation, script or dashboard button, pick the tilt cover instead of the position
cover, and change the action:

| Instead of | Use |
| --- | --- |
| `cover.open_cover` | `cover.open_cover_tilt` |
| `cover.close_cover` | `cover.close_cover_tilt` |
| `cover.toggle` | `cover.toggle_cover_tilt` |
| `cover.set_cover_position` with `position` | `cover.set_cover_tilt_position` with `tilt_position` |
| `sunsa.set_absolute_position` | `cover.set_cover_tilt_position` |

The numbers change too:

| Before | `tilt_position` |
| --- | --- |
| `position`, on a wand that closes right or down | position / 2 |
| `position`, on a wand that closes left or up | 100 - position / 2 |
| `sunsa.set_absolute_position` value | (100 - value) / 2 |

Triggers and conditions that read `current_position` must read `current_tilt_position`.
Scenes have to be saved again with the tilt cover.


## Prerequisites
Version 1.1.0 and later need Home Assistant 2025.12 or later.

In order to use the integration, activate the Sunsa cloud API for your account:
1. Inside the Sunsa app, go to `Settings` > `API Settings` and turn on the toggle.
2. Take note of the  `API Key` and `User ID`.


## Installation
### Marketplace (HACS)
The recommended method to install this integration is through the Marketplace, which is
built into Home Assistant 2026.11 and later. On older versions, set up the
[Home Assistant Community Store (HACS)](https://hacs.xyz/) first.

1. Add the Sunsa repository. The quickest way is
[this link](https://my.home-assistant.io/redirect/hacs_repository/?owner=r01k&repository=ha_sunsa&category=integration).
Or add it manually:
	- Marketplace: click `Add from link`, enter `https://github.com/r01k/ha_sunsa` and
   click `Add`. It asks you to connect GitHub if you have not done so.
	- HACS: open the three-dot menu `⋮`, click `Custom repositories`, enter the same
   address, select the category `Integration` and click `Add`.
2. Open `Sunsa` and install the latest version (`Download` in HACS). Do not select `master`.
3. Restart Home Assistant.
4. Go to `Settings > Devices & services`, click `Add integration` and select `Sunsa`.
You'll need three pieces of information:
	- Your Sunsa account email. (This is only used in the integration to group the devices
   and not for authentication).
	- Your Sunsa API User ID. See [Prerequisites](#prerequisites).
	- Your Sunsa API Key. See [Prerequisites](#prerequisites).

### Manual Installation
Alternatively, you can install the integration manually (advanced). You don't need the Marketplace
or HACS to do this but then managing integration updates must be done manually too.
1. Download the `sunsa.zip` archive from the [latest release](https://github.com/r01k/ha_sunsa/releases/latest).
   (You may have to expand `Assets` at the bottom of the release section).
2. Unpack the zip contents inside the `config/custom_components` folder in your Home Assistant 
system. You should end up with a `config/custom_components/sunsa` folder.
3. Do a full restart of Home Assistant.
4. Continue with step 4 under [Marketplace (HACS)](#marketplace-hacs).

## FAQ
- *The blinds close the wrong way.*
  
  Ensure that the `Default Smart Home Direction` setting of the wand in the Sunsa app 
  indicates the default closing direction.

- *I added/deleted new wands on my Sunsa account. How do I update Home Assistant?*

  If you added new wands, reload the integration for them to be added automatically. 
  If wands were removed from your Sunsa account, they'll be marked `unavailable` in Home 
  Assistant and you can delete them manually.

- *Home Assistant does not show a change made in the Sunsa app at once.*

  This is expected as per the polling interval of 20 seconds recommended by Sunsa. Moves
  made from Home Assistant show right away, although the wand may still be moving.

## Troubleshooting
This integration was developed and tested with several wands of model SUNSA SW1. Correct 
functionality is not guaranteed with different (maybe older) models. In any case, 
[open an issue](https://github.com/r01k/ha_sunsa/issues) if you encounter a problem. Ensure that the wands have up-to-date firmware
and always enable debug logging for the integration when troubleshooting:
```
logger:
  default: info
  logs:
    custom_components.sunsa: debug
```

Enjoy!

## Development
To run the tests, which need neither a running Home Assistant nor a Sunsa account:

```
pip install -r requirements_test.txt
pytest
```
