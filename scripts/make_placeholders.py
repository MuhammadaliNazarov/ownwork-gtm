"""Write the six placeholder demo images. Real screenshots overwrite them later (same names)."""
import struct
import zlib
from pathlib import Path

OUT = Path(__file__).resolve().parents[1] / 'site' / 'img'
NAMES = ['inbox', 'departments', 'graph', 'router-log', 'eval', 'roi']
W, H = 1200, 750
INK, PAPER, SIGNAL = (21, 20, 15), (227, 221, 207), (232, 80, 29)
FONT = {  # 5x7 caps, enough for the labels
 'A':'01110100011000111111100011000110001','B':'11110100011000111110100011000111110','C':'01111100001000010000100001000001111',
 'D':'11110100011000110001100011000111110','E':'11111100001000011110100001000011111','F':'11111100001000011110100001000010000',
 'G':'01111100001000010111100011000101111','H':'10001100011000111111100011000110001','I':'01110001000010000100001000010001110',
 'K':'10001100101010011000101001001010001','L':'10000100001000010000100001000011111','M':'10001110111010110101100011000110001',
 'N':'10001110011010110011100011000110001','O':'01110100011000110001100011000101110','P':'11110100011000111110100001000010000',
 'R':'11110100011000111110101001001010001','S':'01111100000100000111000001000011110','T':'11111001000010000100001000010000100',
 'U':'10001100011000110001100011000101110','V':'10001100011000110001100010101000100','W':'10001100011000110101101011101110001',
 'X':'10001010100010000100010101000110001',
 'Y':'10001100010101000100001000010000100','-':'00000000000000011111000000000000000',' ':'0'*35,
}


def png(path, label):
    rows = []
    for y in range(H):
        row = bytearray([0])
        for x in range(W):
            border = x < 6 or y < 6 or x >= W - 6 or y >= H - 6
            stripe = ((x + y) // 24) % 2 == 0
            row += bytes(INK if border else (SIGNAL if y < 14 else (PAPER if stripe else (232, 227, 214))))
        rows.append(bytes(row))
    scale, text = 8, label.upper()
    x0, y0 = (W - len(text) * 6 * scale) // 2, H // 2 - 28
    for i, ch in enumerate(text):
        bits = FONT.get(ch, FONT[' '])
        for r in range(7):
            for c in range(5):
                if bits[r * 5 + c] == '1':
                    for dy in range(scale):
                        row = bytearray(rows[y0 + r * scale + dy])
                        for dx in range(scale):
                            px = 1 + (x0 + (i * 6 + c) * scale + dx) * 3
                            row[px:px + 3] = bytes(INK)
                        rows[y0 + r * scale + dy] = bytes(row)
    raw = b''.join(rows)
    def chunk(tag, data):
        body = tag + data
        return struct.pack('>I', len(data)) + body + struct.pack('>I', zlib.crc32(body))
    path.write_bytes(b'\x89PNG\r\n\x1a\n' + chunk(b'IHDR', struct.pack('>IIBBBBB', W, H, 8, 2, 0, 0, 0)) + chunk(b'IDAT', zlib.compress(raw, 9)) + chunk(b'IEND', b''))


if __name__ == '__main__':
    for name in NAMES:
        target = OUT / f'{name}.png'
        if target.exists() and '--force' not in __import__('sys').argv:
            continue
        png(target, name.replace('-', ' '))
        print('wrote', target)
