"""Read-only Recorder audit from HA terminal; standard library only."""
import base64
import hashlib
import json
import os
import socket
import struct
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from custom_components.solplanet_local.recorder_audit import EXPECTED, assess_recorder


class WebSocket:
    def __init__(self, sock):
        self.sock = sock
        self.file = sock.makefile('rb')

    def read(self, size):
        data = self.file.read(size)
        if len(data) != size:
            raise RuntimeError('Incomplete WebSocket response')
        return data

    def upgrade(self):
        key = base64.b64encode(os.urandom(16)).decode()
        self.sock.sendall(('GET /core/websocket HTTP/1.1\r\nHost: supervisor\r\n'
            'Upgrade: websocket\r\nConnection: Upgrade\r\n'
            f'Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n').encode())
        status = self.file.readline(8192).split()
        if len(status) < 2 or status[1] != b'101':
            raise RuntimeError('WebSocket upgrade rejected')
        headers = {}
        for _ in range(100):
            line = self.file.readline(8192)
            if line == b'\r\n':
                break
            if not line or b':' not in line:
                raise RuntimeError('Invalid upgrade response')
            name, value = line.split(b':', 1)
            headers[name.lower()] = value.strip()
        else:
            raise RuntimeError('Too many upgrade headers')
        accept = base64.b64encode(hashlib.sha1((key + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest())
        if headers.get(b'sec-websocket-accept') != accept:
            raise RuntimeError('Invalid WebSocket accept key')

    def frame(self, data, opcode=1):
        n = len(data)
        length = bytes([128 | n]) if n < 126 else b'\xfe' + struct.pack('!H', n) if n < 65536 else b'\xff' + struct.pack('!Q', n)
        mask = os.urandom(4)
        self.sock.sendall(bytes([128 | opcode]) + length + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))

    def send(self, obj):
        self.frame(json.dumps(obj).encode())

    def recv(self):
        parts = bytearray()
        started = False
        while True:
            a, b = self.read(2)
            if a & 0x70 or b & 128:
                raise RuntimeError('Invalid server WebSocket frame')
            n = b & 127
            if n == 126:
                n = struct.unpack('!H', self.read(2))[0]
            elif n == 127:
                n = struct.unpack('!Q', self.read(8))[0]
            if n + len(parts) > 8 * 1024 * 1024:
                raise RuntimeError('WebSocket response too large')
            data = self.read(n)
            opcode = a & 15
            if opcode == 8:
                raise RuntimeError('WebSocket closed')
            if opcode == 9:
                self.frame(data, 10)
                continue
            if opcode == 10:
                continue
            if opcode != (0 if started else 1):
                raise RuntimeError('Unexpected WebSocket opcode')
            started = True
            parts.extend(data)
            if a & 128:
                return json.loads(parts)

    def request(self, ident, **payload):
        self.send({'id': ident, **payload})
        result = self.recv()
        if result.get('id') != ident or result.get('type') != 'result' or result.get('success') is not True:
            raise RuntimeError('Recorder command failed')
        return result['result']


def fetch_audit(root=None, extra_ids=()):
    root = root or next((p for p in (Path('/homeassistant'), Path('/config')) if (p / '.storage/core.entity_registry').is_file()), None)
    if root is None:
        raise RuntimeError('HA configuration not found')
    registry = json.loads((root / '.storage/core.entity_registry').read_text())['data']
    dev_ids = [e['entity_id'] for e in registry['entities'] if e.get('platform') == 'solplanet_local']
    ids = sorted(set(EXPECTED) | set(dev_ids) | set(extra_ids) | {'sensor.suma_produkcji', 'sensor.oddano_do_sieci'})
    with socket.create_connection(('supervisor', 80), timeout=30) as sock:
        ws = WebSocket(sock)
        try:
            ws.upgrade()
            if ws.recv().get('type') != 'auth_required':
                raise RuntimeError('Unexpected authentication response')
            ws.send({'type': 'auth', 'access_token': os.environ['SUPERVISOR_TOKEN']})
            if ws.recv().get('type') != 'auth_ok':
                raise RuntimeError('Authentication failed')
            metadata = ws.request(1, type='recorder/get_statistics_metadata', statistic_ids=ids)
            now = datetime.now(timezone.utc)
            stats = ws.request(2, type='recorder/statistics_during_period', statistic_ids=list(EXPECTED),
                start_time=(now-timedelta(days=7)).isoformat(), end_time=now.isoformat(), period='day',
                types=['state','sum','change','min','max','mean'])
        finally:
            ws.file.close()
    return assess_recorder(metadata, stats, dev_ids)

def main():
    result = fetch_audit()
    print(json.dumps(result, indent=2))
    print('READ ONLY. No production apply, no inverter requests.')
    return 0 if result['metadata_ok'] else 1

if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        raise SystemExit(f'STOP: {type(exc).__name__}: Recorder audit failed') from None
