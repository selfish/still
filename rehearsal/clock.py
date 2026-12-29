"""Play one Still export on a spare AWTRIX 3 clock. Offline unless --ip is given."""
import argparse
import http.client
import ipaddress
import json
import re
import time


def read_plan(path):
    with open(path, 'rb') as f:
        raw = f.read(65537)
    if len(raw) > 65536:
        raise ValueError('Replay exceeds 64 KiB')
    data = json.loads(raw)
    if not isinstance(data, dict) or set(data) != {'version', 'frames'} or data['version'] != 1:
        raise ValueError('Expected a Still clock replay')
    frames = data['frames']
    if not isinstance(frames, list) or not 1 <= len(frames) <= 12:
        raise ValueError('Expected 1–12 frames')
    last = 0
    for frame in frames:
        if not isinstance(frame, dict) or set(frame) != {'start', 'end', 'text', 'rgb'}:
            raise ValueError('Unexpected frame fields')
        start, end, text, rgb = (frame[k] for k in ('start', 'end', 'text', 'rgb'))
        if (type(start) is not int or type(end) is not int or
                not last <= start < end <= 120 or end - start > 60):
            raise ValueError('Invalid or overlapping times')
        if not isinstance(text, str) or not re.fullmatch('[A-Z0-9 :]{1,7}', text):
            raise ValueError('Invalid label')
        if (not isinstance(rgb, list) or len(rgb) != 256 or
                any(type(c) is not int or not 0 <= c <= 0xffffff for c in rgb) or
                not 1 <= sum(map(bool, rgb)) <= 105 or len(set(rgb)) != 2):
            raise ValueError('Expected a single-color 32 × 8 glyph frame')
        last = end
    return frames


def local_ip(value):
    address = ipaddress.IPv4Address(value)
    if not any(address in ipaddress.ip_network(net)
               for net in ('10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16')):
        raise ValueError('Use a private LAN IPv4 address')
    return str(address)


class Clock:
    def __init__(self, ip):
        self.ip = local_ip(ip)

    def request(self, path, data=None):
        conn = http.client.HTTPConnection(self.ip, timeout=2)
        try:
            if data is None:
                conn.request('GET', '/api/' + path)
            else:
                conn.request('POST', '/api/' + path, json.dumps(data, separators=(',', ':')),
                             {'Content-Type': 'application/json'})
            response = conn.getresponse()
            body = response.read(16385)
            if response.status != 200 or len(body) > 16384:
                raise ValueError(f'Unexpected clock response: HTTP {response.status}')
            if data is None:
                return json.loads(body)
        finally:
            conn.close()

    def check(self):
        s = self.request('stats')
        uid = s.get('uid')
        if not re.fullmatch('awtrix_[0-9a-fA-F]{6}', str(uid)) or s.get('version') != '0.98':
            raise ValueError('Expected AWTRIX 3 v0.98')
        if s.get('matrix') is not True or s.get('app') not in ('Time', 'Temperature', 'Humidity', 'Date', 'Battery'):
            raise ValueError('Clock must be on and showing a standard app')
        if len(self.request('screen')) != 256:
            raise ValueError('Expected a 32 × 8 clock')
        return uid


def wait(deadline):
    time.sleep(max(0, deadline - time.monotonic()))


def play(frames, clock, uid):
    if clock.check() != uid:
        raise ValueError('Clock ID mismatch')
    origin = time.monotonic()
    for f in frames:
        start, end = origin + f['start'], origin + f['end']
        wait(start)
        if time.monotonic() - start > 0.35:
            raise ValueError('Missed a deadline; stopping instead of sending stale frames')
        clock.request('notify', {'draw': [{'db': [0, 0, 32, 8, f['rgb']]}],
                                 'duration': f['end'] - f['start'], 'wakeup': False,
                                 'hold': False, 'stack': False, 'noScroll': True})
        wait(start + 0.45)
        if clock.request('screen') != f['rgb'] or time.monotonic() >= end:
            raise ValueError('Frame not confirmed in its window; stopped')
        print(f"{f['start']:>3}s  {f['text']}  256/256 pixels matched", flush=True)
    wait(end + 1.2)
    if clock.request('screen') == frames[-1]['rgb'] or clock.check() != uid:
        raise ValueError('Could not confirm return to normal rotation')
    print('Normal rotation confirmed.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('replay')
    parser.add_argument('--ip', help='Local IPv4 address of an idle bench clock')
    args = parser.parse_args()
    frames = read_plan(args.replay)
    for f in frames:
        print(f"{f['start']}–{f['end']}s  {f['text']}")
        for i in range(0, 256, 32):
            print(''.join('##' if c else '  ' for c in f['rgb'][i:i+32]))
    if not args.ip:
        print('Preview only. No network requests.')
        return
    clock = Clock(args.ip)
    uid = clock.check()
    print('Silent notifications can replace other alerts. Only use an idle test clock.')
    if input(f'Type {uid} to play once or Enter to cancel: ').strip() != uid:
        raise SystemExit('Cancelled')
    play(frames, clock, uid)


if __name__ == '__main__':
    try:
        main()
    except (ValueError, OSError, http.client.HTTPException, EOFError) as error:
        raise SystemExit(str(error)) from None
