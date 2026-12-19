"""F1 local IPP dialect and read-only Bluetooth queries."""
import http.client, struct, time, zlib
from raster import frame

def attr(t, k, v):
    if isinstance(v, str):
        v = v.encode()
    if isinstance(v, int):
        v = struct.pack('>I', v)
    return struct.pack('>BH', t, len(k)) + k.encode() + struct.pack('>H', len(v)) + v

def post(host, op, params=b'', data=None):
    b = struct.pack('>HHI', 2, op, int(time.time()) & 2147483647)
    if data is None:
        b += b'\x01' + attr(71, 'attributes-charset', 'us-ascii') + attr(72, 'attributes-natural-language', 'en') + attr(69, 'printer-uri', f'ipp://{host}:631/ipp/print') + params + b'\x03'
    else:
        b += b'\x03' + data
    conn = http.client.HTTPConnection(host, 631, timeout=60 if data is not None else 8)
    try:
        conn.request('POST', '/ipp/print', (b[i:i + 65528] for i in range(0, len(b), 65528)) if data is not None else b, {'Content-Type': 'application/ipp', 'Connection': 'keep-alive'}, encode_chunked=data is not None)
        r = conn.getresponse()
        res = r.read(65536)
        if r.status != 200 or len(res) < 9 or res[2] != 0:
            raise ValueError('IPP error')
        return res
    finally:
        conn.close()

def status(host):
    return post(host, 11, attr(68, 'requested-attributes', 'all'))
user = attr(66, 'requesting-user-name', 'Linux')

def number(b, key):
    _, sep, value = b.partition(key.encode() + b'\x00\x04')
    if not sep or len(value) < 4:
        raise ValueError('打印机没有返回 ' + key)
    return int.from_bytes(value[:4], 'big')

def send(host, data):
    """Send one page. Do not resubmit an interrupted job automatically."""
    s = status(host)
    if b'PP F1 Series' not in s or number(s, 'printer-state') != 3:
        raise ValueError('F1 未就绪，请检查纸仓、指示灯或正在打印的作业')
    created = post(host, 5, user + attr(66, 'job-name', 'Paperang') + attr(33, 'document-size', len(data)))
    jid = number(created, 'job-id')
    if number(created, 'job-state') != 4:
        raise ValueError('无法创建打印任务')
    reply = post(host, 6, data=data)
    if number(reply, 'job-id') != jid:
        raise ValueError('打印任务编号发生变化')
    for i in range(60):
        time.sleep(1)
        result = post(host, 9, user + attr(68, 'requested-attributes', 'all'))
        if number(result, 'job-id') != jid:
            break
        state = number(result, 'job-state')
        if state == 9:
            return f'F1 已报告打印完成  ·  任务 {jid}'
        if state in (6, 7, 8):
            raise ValueError(f'任务 {jid} 已暂停或中止，请检查打印机')
    raise ValueError('尚未确认打印结果')

def bluetooth(address):
    import socket
    with socket.socket(socket.AF_BLUETOOTH, socket.SOCK_STREAM, socket.BTPROTO_RFCOMM) as s:
        s.settimeout(6)
        s.connect((address, 1))

        def read(n):
            data = b''
            while len(data) < n:
                part = s.recv(n - len(data))
                if not part:
                    raise ConnectionError('蓝牙已断开')
                data += part
            return data

        def query(cmd):
            s.sendall(frame(cmd, group=1))
            header = read(4)
            b = read(int.from_bytes(header[2:], 'little'))
            if header[:2] != b'\xa5\x01' or read(5) != struct.pack('<IB', zlib.crc32(b, 896963873), 90) or b[:3] != bytes([1, cmd, 2]):
                raise ValueError('蓝牙回复异常')
            return b[15 if cmd == 8 else 8:].decode(errors='replace')
        return '蓝牙已连接    ' + query(8) + '    固件 ' + query(7)
