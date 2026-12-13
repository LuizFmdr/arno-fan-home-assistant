# Arno VX13 fans in Home Assistant

[Português do Brasil](README.pt-BR.md) · [RF protocol](PROTOCOL.md) · [Troubleshooting](TROUBLESHOOTING.md)

Generate a **19-button dashboard card for each Arno Ultimate VX13**. A local Python script builds the RF commands. Home Assistant sends them over your LAN to a compatible Tuya RF hub, which transmits to the fan.

**Credit to [@josepetridelima](https://github.com/josepetridelima) for [decoding the Arno VX13 radio protocol](https://github.com/josepetridelima/Decodifica-o-RF-do-controle-remoto-Arno-para-automa-o-residencia).** The measurements identify the switch address, command bits and pulse lengths. This project implements that research for Tuya RF v2 and Home Assistant.

## What you need

- An Arno Ultimate VX13 with a working physical remote and four address switches under the battery cover.
- A compatible 433.92 MHz RF hub. The setup used here was a **Nova Digital RM6 Pro** with the **S11+ IR/RF** profile in [Tuya Local](https://github.com/make-all/tuya-local#irrf-blasters). Other models and firmware may behave differently.
- A working Tuya Local `remote.` entity that [accepts raw `rf:` commands](https://github.com/make-all/tuya-local/blob/main/custom_components/tuya_local/remote.py). Find its entity ID in **Settings → Devices & services → Entities**. Initial pairing or obtaining the local key may involve Tuya's cloud. Playback uses the LAN.
- Python 3.9 or newer. The generator uses the standard library and makes no network requests.

## First light test

1. Stand near the hub with the physical remote and check which fan light responds. Read switches **1, 2, 3, 4** in that order. Count a switch pointing toward the printed **ON** mark as `1` and the other position as `0`. Leave the switches in place.
2. Download this repository or clone it. The example below assumes **only switch 1 is ON**. Substitute your own switch pattern, room name and remote entity.

```sh
git clone https://github.com/LuizFmdr/arno-fan-home-assistant.git
cd arno-fan-home-assistant
python3 generate.py --dip 1000 --name ventilador_escritorio --entity remote.my_rm6
```

3. Open `output/ventilador_escritorio/light-test.yaml`. In Home Assistant, go to **Developer tools → Actions**, switch to YAML mode, paste that file and run it once. This toggles a light. Verify that **only the intended room** responds before testing the motor.
4. Open your dashboard, choose **Edit → Add card → Manual**, paste the contents of `dashboard.yaml` from the same directory and save. The file defines a single card. Test a speed and **Parar vento** when the fan can run safely.

The generator only writes files. It does not transmit, change pairing, write Home Assistant storage or register a fan entity. Each button sends a single raw RF command. The card cannot tell whether the fan is running.

## Two fans, one hub

Run the generator once per room. These examples assume different switch settings and the same hub.

```sh
python3 generate.py --dip 0000 --name ventilador_sala --entity remote.my_rm6
python3 generate.py --dip 1000 --name ventilador_escritorio --entity remote.my_rm6
```

The switch pattern selects the fan. The name labels the card and output folder. Existing output folders are protected. Use another `--out` directory to regenerate. If both physical remotes control the same fan, resolve their pairing before generating cards.

For a preview of the files see [dashboard.yaml](examples/dashboard.yaml) and [light-test.yaml](examples/light-test.yaml). They use synthetic timings, `0000` and `remote.remote_control`. Generate your own files for other settings.

## Buttons and automations

| Group | Controls |
| --- | --- |
| Power and light | Liga / desliga, Luz, Parar vento |
| Speed | Vel. 1 through Vel. 6 |
| Modes | Brisa, Reversão, Verano, Dormir (ZZZ) |
| Timer | 1, 2, 4, 6 or 8 hours, Cancelar |

`codes.json` maps button names to raw commands. For an automation, copy the action in `light-test.yaml` and replace the quoted `rf:…` value with the value for the desired key. For a stop action use `desligar_vento`. A power toggle can turn a stopped fan back on. The generator does not register the key names with Tuya Local.

## What has been verified

Two independently addressed VX13 fans responded to power, speed 2, speed 3 and the dedicated motor stop command. The light was also verified on the second fan. Those tests used **capture-derived timings**. The public generator reproduces their decoded addresses, functions and trailing pulses. **The default synthetic timings have been checked in software only.** [Use your own captures](PROTOCOL.md#using-your-own-timings) if needed.

Treat other functions as experimental. In particular, speeds 4–6 follow the order in the original research. Dormir has an unknown final pulse. Try the short version first. Use `--long-sleep --out alternate` to generate a separate card with the long version if necessary. Test one version at a time.

## How this started

The hub reported successful learning, yet the new remote's power button operated a different room. A byte comparison found an exact duplicate of the other fan's speed 2 command. Reading the four address switches and rebuilding frames fixed the mix-up. [Troubleshooting](TROUBLESHOOTING.md) explains how to investigate similar cases without overwriting working controls.

## Development

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-dev.txt
.venv/bin/python -m unittest -v
```

Tests cover all 16 switch combinations, the 19 functions and alternate sleep ending, YAML parsing, template validation and overwrite protection. If reporting a problem, include the hub model, integration version and behavior. Keep account data, keys, device IDs, captures and Home Assistant backups private.
