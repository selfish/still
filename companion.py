"""Still's ephemeral, single-source loopback companion. Python 3.9+."""
import argparse
import http.client
import json
import re
import time
import uuid
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock

HOST = '127.0.0.1'
LIMIT = 2048


def unique(pairs):
    if len(dict(pairs)) != len(pairs):
        raise ValueError('Duplicate field')
    return dict(pairs)


def design(raw):
    if len(raw) > LIMIT:
        raise ValueError('Design exceeds 2 KB')
    try:
        d = json.loads(raw.decode('utf8'), object_pairs_hook=unique)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise ValueError('Expected UTF-8 JSON') from None
    if not isinstance(d, dict) or set(d) != set('version bar tile color priority ttl icon'.split()):
        raise ValueError('Expected exactly seven Still design fields')
    for key, high in [('version', 1), ('priority', 5), ('ttl', 120)]:
        if type(d[key]) is not int or not 1 <= d[key] <= high:
            raise ValueError(f'{key} must be an integer from 1 to {high}')
    for key, size in [('bar', 7), ('tile', 4)]:
        s = d[key]
        if not isinstance(s, str) or not re.fullmatch('[A-Z0-9 :]+', s) or s != s.strip() or len(s) > size:
            raise ValueError(f'{key}: use 1–{size} uppercase letters, digits, internal spaces or colon')
    if d['color'] not in ('Mint', 'Sky', 'Rose', 'Apricot', 'Lilac'):
        raise ValueError('Unknown Studio color')
    if not isinstance(d['icon'], str) or not re.fullmatch('[01]{49}', d['icon']) or '1' not in d['icon']:
        raise ValueError('Expected a nonempty 7 × 7 binary stamp')
    return d


class Companion(ThreadingHTTPServer):
    def __init__(self, port):
        self.page = Path(__file__).with_name('playground.html').read_bytes()
        self.live = self.page.replace(b'<html lang="en">', b'<html lang="en" data-live>').replace(
            b"default-src 'none';", b"default-src 'none'; connect-src 'self';")
        self.lock = Lock()
        self.update(None)
        super().__init__((HOST, port), Handler)

    def update(self, signal):
        with self.lock:
            self.signal = signal
            self.revision = uuid.uuid4().hex
            self.expires = time.time() + (signal['ttl'] if signal else 0)

    def snapshot(self):
        with self.lock:
            if time.time() >= self.expires:
                self.signal = None
            return json.dumps(dict(revision=self.revision, design=self.signal,
                                   expires=int(self.expires * 1000))).encode()


class Handler(BaseHTTPRequestHandler):
    timeout = 3

    def log_message(self, *args):
        pass

    def reply(self, code, body=b'', mime='text/plain; charset=utf-8'):
        self.send_response(code)
        self.send_header('Cache-Control', 'no-store')
        self.send_header('Content-Type', mime)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "frame-ancestors 'none'; base-uri 'none'")
        self.send_header('Cross-Origin-Resource-Policy', 'same-origin')
        self.end_headers()
        self.wfile.write(body)

    def allowed(self):
        host = f'{HOST}:{self.server.server_port}'
        h = self.headers.get_all
        return (h('Host') == [host] and h('Origin') in (None, ['http://' + host])
                and h('Sec-Fetch-Site') in (None, ['none'], ['same-origin']))

    def do_GET(self):
        if not self.allowed():
            return self.reply(403)
        if self.path in ('/', '/studio'):
            page = self.server.live if self.path == '/' else self.server.page
            return self.reply(200, page, 'text/html; charset=utf-8')
        if self.path == '/signal' and self.headers.get_all('X-Still') == ['1']:
            return self.reply(200, self.server.snapshot(), 'application/json')
        self.reply(404)

    def do_POST(self):
        h = self.headers.get_all
        if not self.allowed() or h('Origin') or h('Sec-Fetch-Site') or h('X-Still') != ['1']:
            return self.reply(403)
        if self.path not in ('/send', '/clear'):
            return self.reply(404)
        if h('Content-Type') != ['application/json']:
            return self.reply(415)
        lengths = h('Content-Length', [])
        if h('Transfer-Encoding') or len(lengths) != 1 or not re.fullmatch('[0-9]{1,4}', lengths[0]):
            return self.reply(400)
        n = int(lengths[0])
        if n > LIMIT:
            return self.reply(413)
        raw = self.rfile.read(n)
        if len(raw) != n or (self.path == '/clear' and raw != b'{}'):
            return self.reply(400)
        try:
            self.server.update(design(raw) if self.path == '/send' else None)
        except ValueError as e:
            return self.reply(400, str(e).encode())
        self.reply(204)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8787)
    sub = parser.add_subparsers(dest='command', required=True)
    sub.add_parser('serve')
    sub.add_parser('send').add_argument('file', type=Path)
    sub.add_parser('clear')
    a = parser.parse_args()
    if not 1 <= a.port <= 65535:
        parser.error('Invalid port')
    try:
        if a.command == 'serve':
            with Companion(a.port) as server:
                print(f'Open http://{HOST}:{a.port}/ · Ctrl+C to stop', flush=True)
                server.serve_forever()
            return
        raw = b'{}'
        if a.command == 'send':
            with a.file.open('rb') as f:
                raw = f.read(LIMIT + 1)
            design(raw)
        conn = http.client.HTTPConnection(HOST, a.port, timeout=3)
        try:
            conn.request('POST', '/' + a.command, raw, {'Content-Type': 'application/json', 'X-Still': '1'})
            result = conn.getresponse()
            if result.status != 204:
                parser.error(f'Companion rejected request ({result.status})')
            print('Signal sent' if a.command == 'send' else 'Signal cleared')
        finally:
            conn.close()
    except KeyboardInterrupt:
        pass
    except (OSError, ValueError, http.client.HTTPException) as e:
        parser.error(str(e))


if __name__ == '__main__':
    main()
