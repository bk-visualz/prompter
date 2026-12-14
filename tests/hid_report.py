"""Checks the DualSense output reports the app builds (adaptive triggers) against an
independent Python implementation, including the Bluetooth CRC32."""
import asyncio, pathlib, zlib
from playwright.async_api import async_playwright
ROOT = pathlib.Path(__file__).resolve().parents[1]

def effect(feel):
    zones = {'light': [1,1,1,2,2,3,3,4,4,5], 'firm': [2,2,3,3,4,5,6,7,8,8]}.get(feel)
    e = [0]*11
    if not zones: e[0] = 0x05; return e
    active = force = 0
    for i, st in enumerate(zones):
        if st > 0: force |= ((st-1) & 7) << (3*i); active |= 1 << i
    e[0] = 0x21; e[1] = active & 0xff; e[2] = active >> 8
    for k in range(4): e[3+k] = (force >> (8*k)) & 0xff
    return e

def expected(bt, seq, feel):
    common = [0]*47; common[0] = 0x0C
    common[10:21] = effect(feel); common[21:32] = effect(feel)
    if not bt: return common + [0]*15
    d = [(seq & 0xf) << 4, 0x10] + common + [0]*24
    crc = zlib.crc32(bytes([0xA2, 0x31] + d))
    return d + list(crc.to_bytes(4, 'little'))

async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(); pg = await b.new_page()
        await pg.goto('file://' + str(ROOT / 'build' / 'prompter.html')); await pg.wait_for_timeout(400)
        for bt in (False, True):
            for seq in (0, 7, 15):
                for feel in ('off', 'light', 'firm'):
                    got = await pg.evaluate('([bt,seq,feel]) => __dsReport(bt,seq,feel)', [bt, seq, feel])
                    exp = expected(bt, seq, feel)
                    assert got == exp, (bt, seq, feel, got[:40], exp[:40])
        print('HID reports OK (USB 62 bytes, Bluetooth 77 bytes + CRC)')
        await b.close()
asyncio.run(main())
