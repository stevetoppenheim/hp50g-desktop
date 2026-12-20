#!/usr/bin/env python3
"""mkflash.py BOOT FIRMWARE OUT: builds the 50g's 2 MB flash image as x49gp's Makefile does (flash-50g).
2 MB of 0xFF; block markers F0 nn 00 00 00 at 0x80100 + 128 KB steps for blocks 2-7 and 8-13; the firmware at
0x4000 with "Kinposhcopyright" over its first 16 bytes; the boot loader at 0; the serial number at 0x3FF0.
CryptSecure (Opey's IT), GPL-2.0-or-later."""
import sys
boot, fw, out = sys.argv[1:4]
img = bytearray(b'\xff' * 0x200000)
off = 524544
for blk in (2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13):     # the Makefile's octal 02..07, 010..015
    img[off:off + 5] = bytes([0xF0, blk, 0, 0, 0]); off += 131072
f = open(fw, 'rb').read()
assert 0x4000 + len(f) <= len(img), 'firmware too large'
img[0x4000:0x4000 + len(f)] = f
img[0x4000:0x4000 + 16] = b'Kinposhcopyright'
b = open(boot, 'rb').read()
img[0:len(b)] = b
img[0x3FF0:0x3FF0 + 10] = b'DEA0000001'
open(out, 'wb').write(img)
