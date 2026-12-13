# Troubleshooting the RM6 Pro and Arno VX13

Start with the **light**. Avoid changing the fan pairing while you are diagnosing an RF capture.

## The wrong room responds

1. Stand next to the hub with the physical remote. Check which light responds.
2. If the correct one responds, leave the switches alone. Verify the switch numbers in order from 1 to 4 and read ON from the printed mark. Changing a room label does not change the address.
3. Check the entity and file you pasted. Generating two cards with the same address and hub sends the same radio commands.
4. If the physical remote also operates both fans, follow the manufacturer's pairing instructions for your exact model. A dashboard cannot distinguish two receivers listening to the same address.

## The learning LED came on, but nothing was saved

In the tested setup, automatic learning, a fixed 433.92 MHz attempt and shorter button presses all timed out in Home Assistant. An LED only showed that the hub entered learning mode. Try the [offline generator](README.md#first-light-test) before changing firmware or resetting the hub.

## Tuya says learning succeeded, but the test is wrong

The app once stored the exact RF payload for another room's speed 2 button under a new remote's power button. Keep your working profile. Compare the nested `key1.code` values privately or use the generator's [capture validation](PROTOCOL.md#using-your-own-timings). A matching frequency alone does not establish which receiver the button addresses.

## Home Assistant reports an unknown command

- Verify that your entity belongs to **Tuya Local** and supports raw RF commands. The official Tuya cloud integration and other similarly named integrations can behave differently.
- The generated actions pass the full quoted `rf:` string. Sending just `luz` requires a named command already registered with the integration.
- Use `light-test.yaml` in Developer tools → Actions. Use `dashboard.yaml` in a Manual dashboard card. [Home Assistant dashboard actions](https://www.home-assistant.io/dashboards/actions/) use a different wrapper from the Actions editor.
- If you imported named codes separately, a file created while Home Assistant is running may not be visible until Core restarts. The raw actions in this project avoid storage edits and restarts.

## The action succeeds but the fan does nothing

A successful action means Home Assistant accepted the call. The remote button provides no receiver acknowledgement. Check the physical remote, the selected hub, the fan's power and the hub's range. Verify that another integration is not competing for the same LAN connection. If known-good original commands work, try [measured timings](PROTOCOL.md#using-your-own-timings). Avoid repeated power toggles while diagnosing.

## Sleep or speeds 4–6 seem wrong

The original research leaves the ZZZ ending open and records speeds 4–6 in test order. Check the physical remote and try each speed separately. For sleep, compare the short and long options on separate occasions. If a label is wrong, report the expected and observed behavior along with the integration and hardware versions. Omit raw RF data and credentials.
