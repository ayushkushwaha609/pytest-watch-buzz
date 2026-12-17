# Failing tests, on my wrist

When a pytest run fails, my old Noise ColorFit Pro 2 Oxy buzzes and shows `login failed`.

There's no companion app involved. I worked out enough of the watch's Bluetooth LE protocol to talk to it from Python.

## Run it

Tested on Windows with Python 3.13 and one ColorFit Pro 2 Oxy. Other IDO/VeryFit watches may behave differently.

```
python -m pip install bleak pytest
set WATCH_MAC=AA:BB:CC:DD:EE:FF
python -m pytest
```

`test_login.py` fails on purpose. Change `"wrong"` to `"secret"` in its last line to see a passing, silent run.

## How it works

1. `conftest.py` collects failures during the pytest run.
2. At the end, it calls `say.py` with a short message.
3. `say.py` splits the message into 20-byte packets and writes them to the watch.

## How I figured it out

1. **Found the service.** nRF Connect showed service `0x0AF0`, which is used by IDO/VeryFit watches. Commands go to `0x0AF6`, replies come back on `0x0AF7`.
2. **Found the battery byte.** I sent `02 01` (device info), charged the watch, sent it again and diffed the replies. Byte 7 was battery %.
3. **Found the charging flag.** Plugged, unplugged, plugged: byte 6 went `01`, `00`, `01`.
4. **Sent a notification, and got it wrong.** I sent `PythonTest` and the watch showed `onTest`. I assumed the firmware skipped 4 bytes. My next two tests confirmed it.
5. **Found out why that was a false pass.** Those tests were all 10 characters long, so "skip the first 4" and "show the last 6" predicted the same thing. A 12-character test killed the first theory.
6. **Isolated the length byte.** Same text, one byte changed from 6 to 10, and the watch showed 10 characters instead of 6.
7. **Hit a buffer over-read.** With a wrong value in another length field, `Hello Ayush!` came out as `Ayush!IJKLMN`. I never sent `IJKLMN`: it was left in memory from an earlier test. Setting that field to 0 fixed it.

## Packet format

Each write is 20 bytes, zero-padded:

```
05 03  <total packets> <packet no.>  <up to 16 bytes of body>
```

The body, split across packets:

```
08  <message length>  00  00  <ASCII message>
```

`08` is the WhatsApp notification type.

## Known limits

- ASCII only.
- Only tested with short messages on one watch.
- I don't fully understand the length fields. The values above are the ones that work.
- The watch sometimes stops advertising for a minute. Waking it usually helps.

## Credits

Public protocol notes that got me started: [francescobianco/id115u](https://github.com/francescobianco/id115u) and [d3nd3/toobur-veryfit-research](https://github.com/d3nd3/toobur-veryfit-research).
