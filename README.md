# RX-7 FD

A drivable, stock RX-7 FD for **Schedule I** (IL2CPP). Jeremy sells it for **$30,000**. Works alone or next to the AE86 Trueno mod.

## What you get
- Two seats, right-hand drive, plain white when new
- Pop-up headlights, brake, reverse and indicator lamps, side mirrors, opening trunk
- A hood that opens on a twin-turbo rotary engine with turning belts, pulleys and fans
- A full interior: working speedometer and rev counter, turning wheel, moving gear lever, ignition key
- Five gears, automatic or by hand; casual and drift mode (B while driving)
- Quicker than the AE86
- At Marco's: paint, rims, tint, trunk and engine upgrades, plus a **wing** and a **front splitter** under Lights & Looks

## Needs
MelonLoader 0.7.5, S1API (Forked) 3.3.0, Chassis 1.17.1. Optional: Marco's Bodyshop 1.5.1 with Sideload, for customizing;
[Dealer Submenu](https://www.nexusmods.com/schedule1/mods/3624) 1.0.0, which puts the car under **Modded vehicles** at Jeremy's.
In co-op every player needs the mod. Put `RX7FD.dll` in the game's `Mods` folder.

## Building
1. Model: `blender -b --factory-startup -P tools/prepare.py -- assets/rx7.bin`
2. Sounds: `blender -b --factory-startup -P tools/clips.py`
3. Checks: `dotnet run --project tests/Check -c Release`
4. Mod: `dotnet build RX7FD.csproj -c Release`

The model and sounds are already in `assets/`, so steps 1 and 2 are only for changing them. Step 2 reads the original recordings
from a `sounds/` folder, which is not included here. Step 4 needs the game with all the mods above installed; if it isn't in the
default Steam folder, add `-p:GameDir="<your Schedule I folder>"`.

## Credits
- Car body based on ["Mazda RX-7"](https://sketchfab.com/3d-models/mazda-rx-7-600f981cd5974bf5be71b488c3cacc43) by **Jiaxing**,
  [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Changed: scaled and split into moving parts, badges and rough cabin
  removed, pop-ups, lamps, hood and trunk rebuilt, simpler versions added for distance. Engine and interior are new.
- [Chassis](https://www.nexusmods.com/schedule1/mods/2918) and [Marco's Bodyshop](https://www.nexusmods.com/schedule1/mods/2987) by DooDesch, S1API (Forked)
- Engine sounds cut from FD3S recordings supplied by the mod's author; their source still has to be named before publishing

## License
The code in `src/`, `tools/` and `tests/` is licensed under the [GNU GPL v3.0](LICENSE). It does not cover, also not inside `RX7FD.dll`:
- **Car model** (`assets/rx7.bin`, `assets/source/`): based on Jiaxing's model, under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)
- **Engine sounds** (`assets/engine_*.pcm`, `start.pcm`, `stop.pcm`): belong to their owners, and no license is given for them here

Not affiliated with Mazda or with TVGS.
