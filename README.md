# POL_ADIF_RX

ESP32-S3 based POL ADIF RX emulator/analyzer.

## Direction

The TX path is reversed:

```text
TCON DUT -- I2C write --> ESP32-S3 (I2C slave) -- USB CDC --> PC
TCON DUT <-- I2C read -- ESP32-S3 (queued response)
```

The firmware uses I2C address `0x62` (7-bit), which corresponds to `0xC4` as an 8-bit bus address.

## Hardware

- Board: ESP32-S3 with native USB CDC
- USB CDC on boot: enabled
- I2C SDA: GPIO6
- I2C SCL: GPIO5
- I2C speed: 400 kHz
- I2C slave address: `0x62`
- I2C_INT: GPIO17, output, initial HIGH
- I2C_INT startup pulse: LOW for 10 ms, then HIGH

Connect the I2C ground between the TCON fixture and the ESP32-S3. GPIO5/GPIO6 must use the voltage level required by the fixture.

## RX sequence

The RX sequence follows the TX specification in reverse from the panel/TCON side:

1. GPIO17 (`I2C_INT`) is held HIGH during idle.
2. `START` clears the RX queue and drives GPIO17 LOW for 10 ms, then HIGH.
3. The TCON sends the Mode10 read command: `F8 00 0A`.
4. The RX firmware prepares Mode10 response `01`, meaning the interrupt was initiated by TCON/RX.
5. The TCON reads Mode7. The default response is `30 10 00 07 80 04 B0`.
6. The TCON reads Mode8. The default response is `31 41 32 42 33 82 1A 00 00 00`.
7. The TCON reads Mode9. The default response is `02 00 00 04 00 00 00 00 00 00 00`.

The specification defines `Tp` as 0.5~1 ms, but this implementation uses the requested 10 ms LOW pulse. Mode10 ACK must be returned within the specification's `Tg` limit of 10 ms, and Mode8/Mode9 data should be returned within `Tm` 20 ms.

## USB protocol

Commands are newline-terminated ASCII lines.

| Command | Result |
| --- | --- |
| `PING` | Returns `PONG,POL_RX_USB` |
| `START` | Clears the RX queue and starts capture |
| `STOP` | Stops capture |
| `STATUS` | Reports capture state and I2C address |
| `SEND,AA,BB,CC` | Queues bytes for the next I2C read request |
| `MODE,7,AA,BB,...` | Changes Mode7 response, 1~32 bytes |
| `MODE,8,AA,BB,...` | Changes Mode8 response, 1~32 bytes |
| `MODE,9,AA,BB,...` | Changes Mode9 response, 1~32 bytes |

Received I2C writes are reported only after `START`:

```text
RX,<millis>,<length>,<hex bytes>
```

Example:

```text
START
RX,1240,4,F8 00 01 02
SEND,90,01,00
```

When the TCON performs an I2C read, the firmware returns the bytes most recently supplied through `SEND`.

For the automatic ADIF sequence, a received command beginning with `F8 00 07`, `F8 00 08`, or `F8 00 09` selects the corresponding Mode response. `MODE` values take precedence over the defaults until the board is reset.

## PC GUI

Install the Python dependencies and start the GUI:

```text
python -m pip install -r requirements.txt
python pol_adif_rx_gui.py
```

The GUI selects the `POL_RX_USB` COM port, displays USB logs, and provides editable Mode7/Mode8/Mode9 response fields.

The current workflow is explicit: connect first, click `SEND ALL SETTINGS`, then click `START SEQUENCE`. Connecting no longer starts the IRQ. `SEND ALL SETTINGS` sends Mode7, Mode8, Mode9, and `CONFIG_READY` to the ESP32. The firmware rejects `START` until `CONFIG_READY` has been received.

The `Firmware Download` tab accepts an ESP32-S3 `.ino` file by default, USB port, flash address, and baud rate. It stages the sketch with the required Arduino folder/file name, runs `arduino-cli compile --fqbn esp32:esp32:esp32s3`, finds the generated `.bin`, then runs `python -m esptool --chip esp32s3 ... write-flash` and displays the complete download log. Arduino CLI and the ESP32 board core must be installed on the PC.

## Arduino IDE

1. Open `POL_ADIF_RX.ino`.
2. Select an ESP32-S3 board.
3. Enable `Tools > USB CDC On Boot`.
4. Upload the sketch.
5. Select the native USB serial port. The USB product name is `POL_RX_USB`.

The firmware is intentionally limited to the start/capture and transmit/response controls needed for the first RX sequence. Command parsing and sequence decoding can be extended after the electrical transaction order is confirmed on the bus.
