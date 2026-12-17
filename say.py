import asyncio
import os
import sys
from bleak import BleakClient, BleakScanner

ADDRESS = os.environ.get("WATCH_MAC")
WRITE = "00000af6-0000-1000-8000-00805f9b34fb"
NOTIFY = "00000af7-0000-1000-8000-00805f9b34fb"


def build_packets(message):
    data = message.encode("ascii")
    if not 1 <= len(data) <= 255:
        raise ValueError("Use between 1 and 255 characters")

    # On this firmware, the byte after the type is how many characters get shown.
    # The text length stays 0, or the watch reads past our message into old memory.
    body = bytes([0x08, len(data), 0, 0]) + data
    chunks = [body[i:i + 16] for i in range(0, len(body), 16)]
    return [
        (bytes([0x05, 0x03, len(chunks), seq]) + chunk).ljust(20, b"\x00")
        for seq, chunk in enumerate(chunks, start=1)
    ]


async def main(message):
    packets = build_packets(message)
    print("Looking for the watch...")
    device = await BleakScanner.find_device_by_address(ADDRESS, timeout=15)
    if device is None:
        print("Not found. Is it on, nearby, and disconnected from your phone?")
        return

    async with BleakClient(device) as client:
        print("Connected")
        replies = asyncio.Queue()

        def on_notify(_, data):
            print("  <-", data.hex(" "))
            if data[:2] == b"\x05\x03":
                replies.put_nowait(bytes(data))

        await client.start_notify(NOTIFY, on_notify)
        for i, p in enumerate(packets, start=1):
            print(f"packet {i}/{len(packets)}  -> {p.hex(' ')}")
            await client.write_gatt_char(WRITE, p, response=True)
            try:
                await asyncio.wait_for(replies.get(), timeout=3)
            except asyncio.TimeoutError:
                print(f"No reply to packet {i}, stopping here.")
                return
        await asyncio.sleep(3)


if len(sys.argv) < 2:
    print('Usage: python say.py "your message"')
elif not ADDRESS:
    print("Set the WATCH_MAC environment variable to your watch's MAC address.")
else:
    try:
        asyncio.run(main(" ".join(sys.argv[1:])))
    except (ValueError, UnicodeEncodeError) as e:
        print("Can't send that:", e)
