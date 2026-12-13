# From a VX13 button to a Tuya Local action

The [original measurements by @josepetridelima](https://github.com/josepetridelima/Decodifica-o-RF-do-controle-remoto-Arno-para-automa-o-residencia/tree/e3d4142e70a6772e5e4b5e84b52f22d58c16ee9e) are the basis for the address field, function values, timing ranges and observed final pulses. See that work for the ESP32 and CC1101 receiver setup. This repository contains a new Python encoder and Home Assistant card builder. It does not redistribute the original firmware.

## Three layers

1. **Radio frame.** After the preamble, the fan receives a fixed four-bit prefix, a four-bit remote address and a seven-bit button value. An additional pulse follows. The meaning of that pulse is still uncertain.
2. **Tuya RF v2.** The RM6 Pro format examined here stores a leading gap, eight preamble pairs, fifteen data pairs and the trailing pulse as 48 unsigned little-endian 16-bit durations, in microseconds. This makes a 96-byte burst. The gap comes first in the stored burst.
3. **Home Assistant.** The base64 burst goes in `data0` of a JSON object with `num` set to 1, `ver` set to the string `"2"`, `lv` set to `[1]` and `study_feq` containing a frequency string. The spelling comes from the device. Base64-encode the JSON and prepend `rf:`. [Tuya Local](https://github.com/make-all/tuya-local/blob/main/custom_components/tuya_local/remote.py) builds the outer send request when Home Assistant calls `remote.send_command`.

### Example

With only switch 1 ON, the address is `1000`. A light command has prefix `1110`, address `1000`, function `0000010` and a short trailing pulse. Changing rooms should change only the address field when generating from the same timing template. The command table in [generate.py](generate.py) stores the seven bits directly. When comparing against the researcher's hexadecimal representation, remember the function is shifted left one place there.

### Nominal timings

The synthetic profile uses 885/1095 µs for the preamble, 400/1600 µs for zero and 1400/600 µs for one. Short endings use a 400 µs pulse and a 5500 µs gap. Long endings use 1400 µs and 4500 µs respectively. These nominal values approximate the published timing ranges. Frequencies reported by capture hardware may vary around the nominal 433.92 MHz.

The default Dormir command uses a short end. The alternate uses a long end. Neither has been confirmed on the fan. The generator emits a single Dormir button so the two versions cannot be triggered by one tap.

## Using your own timings

Two working captures from the same remote are enough. The power toggle supplies a short ending. Speed 2 supplies a long ending. Use these if the nominal profile fails or if you want to match your hardware's timings.

1. If you already have raw Tuya Local `rf:` strings for those two functions, use them directly. Otherwise see the optional export below.
2. Create a **private** `captures/samples.json` file. Replace both placeholders with the complete strings.

```json
{
  "liga_desliga": "rf:REPLACE_WITH_POWER",
  "velocidade_2": "rf:REPLACE_WITH_SPEED_2"
}
```

3. Run the generator. Substitute the target fan address and your entity.

```sh
python3 generate.py --dip 1000 --name ventilador_escritorio --entity remote.my_rm6 --templates captures/samples.json --out output/measured
```

The generator checks both samples for the expected prefix, format, function, address consistency and final pulse. It preserves their timing and frequency for each ending class. Where a bit changes, the generator copies a pair of the correct type from the same burst's fixed prefix. It never edits the input. Only RF format fields are written into generated commands.

### Optional export from Tuya

A linked developer project with access to the account and correct data center can sometimes retrieve codes the app learned. This is a one-time recovery option. It is unnecessary for the default generator.

- In the project's API Explorer, use [Get Learning Codes](https://developer.tuya.com/en/docs/cloud/5c93c9ffc5?id=Kb3oebi2lvz0k) with the universal hub ID and its child remote ID. The path is `GET /v2.0/infrareds/{infrared_id}/remotes/{remote_id}/learning-codes`.
- Despite the infrared path, the RM6 Pro returned learned RF rows in the setup tested here. This can vary by device, region and project permissions. A scene or library preset may contain only a reference.
- For each relevant row, parse the JSON string in `code`. For a compatible RF packet, use the nested `key1.code` string and prepend `rf:` once. The observed button labels were `power` and `fan_speed2`. Check the content before trusting the names.
- Keep the full response and account details private. Do not paste a local key, token, ID or the whole API response into the generator.

## Validation boundaries

The generator round-trips every generated frame. Tests independently decode all 320 address and command combinations, including the two possible sleep endings. These checks establish that the encoder follows the documented layout. They cannot establish radio range or how a particular firmware interprets a button.

In the two-fan installation, software comparisons matched all 40 decoded address/function/ending combinations. With the two original samples, 36 of 40 bursts also matched exactly in timing. Light and speed 1 originally had separate measured captures in each set. The generator reuses the power timing for those two functions. No private captures are bundled here.
