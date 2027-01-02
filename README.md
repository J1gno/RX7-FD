<p align="center">
  <img src="release/images/1-cover.jpg" alt="RX-7 FD by J1gno, a car mod for Schedule I" width="100%" />
</p>

# RX-7 FD

[![Download](https://img.shields.io/github/v/release/J1gno/RX7-FD?include_prereleases&label=Download&color=f0a030)](https://github.com/J1gno/RX7-FD/releases)
![Status: beta](https://img.shields.io/badge/Status-beta-e05d44)
[![Code license: GPL v3](https://img.shields.io/badge/Code%20license-GPLv3-blue.svg)](#license)
![Author: J1gno](https://img.shields.io/badge/Author-J1gno-58c4ff)
![Game: Schedule I](https://img.shields.io/badge/Game-Schedule%20I%20(IL2CPP)-2fc4b2)
![Loader: MelonLoader](https://img.shields.io/badge/Loader-MelonLoader%200.7.5-79e2b6)

*Two rotors, two turbos, no pistons.*

Two drivable RX-7 FDs for **Schedule I**. Deliver in them, drift them, and make them yours. Jeremy sells the **RX-7 FD** for **$30,000**
and the wide-body **RX-7 FD ver. 2** for **$38,000**. The mod works alone or next to the [AE86 Trueno](https://github.com/J1gno/AE86-Trueno).

> [!NOTE]
> **This mod is in beta.** Expect some rough edges, and back up your save first. Found a bug? [Open an issue](https://github.com/J1gno/RX7-FD/issues).

---

## What you get

- **Two cars:** the stock RX-7 FD, and ver. 2 with an RE Amemiya style wide body, a carbon hood and its own mirrors, rims and exhaust
- **Two ways to drive:** casual mode is smooth and easy to park, drift mode lets the back end go
- **Quicker than the AE86**
- **Five gears:** let the automatic shift, or shift by hand and watch the driver's hand move the lever
- **Pop-up headlights** that rise and fold away (ver. 2 has fixed ones), plus brake, reverse and indicator lamps
- **A full interior:** two seats, right-hand drive like the real car, a wheel that turns, and a working speedometer and rev counter
- **Side mirrors that work.** Chassis's Mirrors setting turns them on or off
- **A trunk that opens** and shows what's inside
- **A glovebox that opens**, with 3 slots of its own
- **A key in the ignition:** turn it to start or stop the engine. Only the driver can turn it. Get out with the key on and the engine keeps running
- **A hood that opens** on a detailed twin-turbo rotary engine with turning belts, pulleys and fans. The hood closes when you drive off
- **FD3S sounds from Initial D:** engine, starter and engine stop
- **Easy on your PC:** about 56,000 triangles up close (64,000 for ver. 2), 54,000 more only while the hood is open, and simpler versions further away

## Gallery

| | |
|:---:|:---:|
| ![Front, at sunset](release/images/2-front.jpg) | ![Rear](release/images/5-rear.jpg) |
| ![Hood open](release/images/12-hood.jpg) | ![The engine](release/images/11-engine.jpg) |
| ![Driver's view](release/images/6-inside.jpg) | ![Dash and gauges](release/images/7-dash.jpg) |
| ![Pop-up headlights](release/images/4-popups.jpg) | ![Trunk open](release/images/8-trunk.jpg) |
| ![At night](release/images/9-night.jpg) | ![With the wing](release/images/3-wing.jpg) |
| ![Ver. 2 with wing and splitter](release/images/13-ver2-front.jpg) | ![Ver. 2, rear](release/images/14-ver2-rear.jpg) |

## Installation

1. Install what the mod needs:

   | Needs | Version |
   |:---|:---|
   | Schedule I, the normal (IL2CPP) version | |
   | [MelonLoader](https://melonwiki.xyz/) | 0.7.5 |
   | [S1API (Forked)](https://www.nexusmods.com/schedule1/mods/1194) | 3.3.0 or newer |
   | [Chassis](https://www.nexusmods.com/schedule1/mods/2918) | 1.17.1 or newer |
   | *Optional:* [Marco's Bodyshop](https://www.nexusmods.com/schedule1/mods/2987), for customizing | 1.5.1 or newer |
   | *Optional:* [Sideload](https://www.nexusmods.com/schedule1/mods/2360), needed by the Bodyshop | 1.37.0 or newer |
   | *Optional:* [ModManagerPlus](https://www.nexusmods.com/schedule1/mods/3416), to change the settings in the game | 1.6.0 or newer |
   | *Optional:* [Dealer Submenu](https://www.nexusmods.com/schedule1/mods/3624), gives modded cars their own menu at Jeremy's | 1.0.0 or newer |

2. Download the zip from the [releases page](https://github.com/J1gno/RX7-FD/releases).
3. Put `RX7FD.dll` in the game's `Mods` folder.
4. Start the game and visit Jeremy. With Dealer Submenu, both cars are under **Modded vehicles**.

> [!WARNING]
> Back up your save before you remove the mod. Without it the game can't load your RX-7 or what's in its trunk and glovebox.
> Chassis keeps the glovebox: if you remove Chassis and save, what's in there is gone.

## Controls

| Key | Action |
|:---|:---|
| **`I`**, or click the key | Start or stop the engine. The car doesn't start by itself |
| **Click the glovebox** | Open it from the seat, in first person |
| **`B`** | Switch between casual and drift mode. The mode shows under your speed |
| **`U`** | Switch between automatic and manual shifting |
| **`Left Shift`** / **`C`** | Shift up / down in manual |
| **Your headlight key** | Raise the pop-ups and turn on the headlights, or fold them away |
| **Handbrake** | Starts a slide in drift mode |

To drift, hold the throttle and steer into the corner, then let go of the steering to straighten out.
In manual, shift into R to go backwards: the forward key then drives backwards and the other one brakes.

The drift key can be changed in the game with ModManagerPlus, or in `UserData\MelonPreferences.cfg`, under `RX7FD`. The ignition and gear keys belong to Chassis and are in the same file, under `Chassis`.

## Customizing

<p align="center">
  <img src="release/images/10-stock.jpg" alt="The RX-7 FD in plain white, as Jeremy sells it" width="70%" />
</p>

Both cars come in plain white, without a wing and a splitter. With Marco's Bodyshop installed, everything is in Marco's own menus:

- **Lights & Looks:** a wing ($1,200) and a front splitter ($400). Ver. 2 has its own carbon ones
- Paint, rim colour, window tint, trunk upgrades and performance upgrades

Performance upgrades change how the car drives, never how it looks.

## Good to know

- **Co-op:** tested with two players, also over the internet. Every player needs the same version.
- **Borrowed cars:** a friend who drives your RX-7 can pick the drive mode too. It goes back to yours when they get out.
- **Found a bug?** [Open an issue](https://github.com/J1gno/RX7-FD/issues) and attach `MelonLoader\Latest.log`.

## Building

<details>
<summary>For developers</summary>

```
dotnet run --project tests/Check
dotnet run --project tests/Check -- wide
dotnet build RX7FD.csproj -c Release
```

You need the .NET 10 SDK and the game with MelonLoader, S1API, Chassis, Marco's Bodyshop, ModManagerPlus and Dealer Submenu installed. If the game isn't in the
default Steam folder, add `-p:GameDir="<your Schedule I folder>"`.

The car and its sounds are already in `assets/`. To make them again:

```
blender -b --factory-startup -P tools/prepare.py -- assets/rx7.bin
blender -b --factory-startup -P tools/prepare.py -- assets/rx7_wide.bin --wide
blender -b --factory-startup -P tools/clips.py
```

Build `rx7.bin` first: `rx7_wide.bin` only stores what is different on ver. 2. `tools/clips.py` reads the original recordings from a `sounds/` folder, which is not included here.

</details>

## Credits

- **Car model:** based on [Mazda RX-7](https://sketchfab.com/3d-models/mazda-rx-7-600f981cd5974bf5be71b488c3cacc43)
  by **Jiaxing**, licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changes: scaled, split into moving parts,
  badges and rough cabin removed, new interior, engine bay and engine, pop-ups, lamps, hood and trunk rebuilt, wing and front splitter, simpler versions for distance.
  Ver. 2 is the same car with a wide body, hood, mirrors, rims, exhaust, wing and splitter modelled for this mod.
- **Engine, starter and engine stop:** from the **Initial D Collectors Disc** (1999, developed by Nest, published by Saibunkan Publishing and Pastel),
  based on the anime **Initial D**, after the manga by **Shuichi Shigeno** (Kodansha). All rights belong to their owners, and the clips state no licence.
  They were uploaded to the [Initial D Wiki](https://initiald.fandom.com/wiki/Keisuke_Takahashi%27s_Mazda_RX-7) by **MrGuardrail**.
  Changes: cut, evened out in speed and loudness, looped.
- **DooDesch** for Chassis, Marco's Bodyshop and Sideload.
- **V4LEXL** for ModManagerPlus.
- **ifBars** for S1API (Forked), and **KaBooMa** for the original S1API.

This mod uses the APIs of those mods and includes none of their files.

## License

The code in `src/`, `tools/` and `tests/` is licensed under the [GNU GPL v3.0](LICENSE).

**The GPL does not cover the car model or the sounds:**

- **Car model** (`assets/rx7.bin`, `assets/rx7_wide.bin`, `assets/source/`): based on Jiaxing's model, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Engine sounds** (`assets/engine_*.pcm`, `start.pcm`, `stop.pcm`): belong to their owners, and no license is given for them here

The same goes for the copies of them inside `RX7FD.dll`.

Fan-made. Not affiliated with or endorsed by Mazda, RE Amemiya, the makers of Initial D, or TVGS.
