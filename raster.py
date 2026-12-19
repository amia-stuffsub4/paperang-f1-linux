"""A4 rendering and Paperang F1 binary print format."""
import struct, zlib
from PIL import Image, ImageDraw, ImageFont

def frame(cmd, data=b'', group=5):
    """Encode a Paperang message with the F1 CRC initial value."""
    body = struct.pack('<BBBH', group, cmd, 1, len(data)) + data
    return struct.pack('<HH', 421, len(body)) + body + struct.pack('<IB', zlib.crc32(body, 896963873), 90)

def raster(img):
    """Serialize a monochrome image with preorder/inorder Huffman trees and row-aligned blocks."""
    if img.width % 8:
        raise ValueError('Width must be a multiple of 8')
    import heapq, collections
    data = img.convert('1').tobytes().translate(bytes(reversed(range(256))))
    width = img.width // 8
    freq = collections.Counter(data)
    if len(freq) == 1:
        freq[255 - next(iter(freq))] = 1
    heap = [(n, i) for i, n in freq.items()]
    heapq.heapify(heap)
    branches = {}
    while len(heap) > 1:
        a, x = heapq.heappop(heap)
        b, y = heapq.heappop(heap)
        node = 256 + len(branches)
        branches[node] = (x, y)
        heapq.heappush(heap, (a + b, node))
    pre, mid, codes = ([], [], {})

    def visit(i, path):
        pre.append(i)
        if i < 256:
            codes[i] = path
            mid.append(i)
            return
        x, y = branches[i]
        visit(x, path + '0')
        mid.append(i)
        visit(y, path + '1')
    visit(node, '')
    tree = struct.pack('<%dH' % (2 * len(pre)), *pre, *mid)
    out = bytearray(frame(25) + frame(28, tree))

    def block(bits):
        pad = -len(bits) % 8
        part = bytes([pad]) + int(bits + '0' * pad, 2).to_bytes((len(bits) + 7) // 8, 'big')
        return frame(27, struct.pack('<HHBHHBH', 256, len(part) + 11, 1, width, 0, 1, len(part)) + part)
    bits = ''
    for i in range(0, len(data), width):
        row = ''.join(map(codes.__getitem__, data[i:i + width]))
        if bits and len(bits) + len(row) >= 40952:
            out += block(bits)
            bits = ''
        bits += row
    if bits:
        out += block(bits)
    return bytes(out + frame(26))

def test_strip():
    im = Image.new('L', (2592, 410), 255)
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((180, 32, 2410, 235), 24, outline=0, width=5)
    d.text((280, 69), 'Paperang F1    /    Linux    /    300 dpi', font=ImageFont.truetype('DejaVuSans.ttf', 94), fill=0)
    return im

def render(path, page):
    import subprocess, io
    from PIL import ImageOps
    import os
    path = os.path.abspath(path)
    if path.lower().endswith('.pdf'):
        res = subprocess.run(['pdftoppm', '-singlefile', '-f', str(page), '-l', str(page), '-scale-to', '3507', '-gray', path], capture_output=True, timeout=45)
        if not res.stdout:
            raise ValueError('无法读取 PDF，请检查页码及文件是否加密')
        src = Image.open(io.BytesIO(res.stdout))
    else:
        src = Image.open(path)
    src = ImageOps.exif_transpose(src).convert('RGBA')
    if src.width > src.height:
        src = src.transpose(getattr(Image, 'Transpose', Image).ROTATE_90)
    src = ImageOps.contain(src, (2360, 3260), getattr(Image, 'Resampling', Image).LANCZOS)
    im = Image.new('L', (2592, 3507), 255)
    im.paste(src.convert('L'), ((2592 - src.width) // 2, (3507 - src.height) // 2), src.getchannel('A'))
    return im
