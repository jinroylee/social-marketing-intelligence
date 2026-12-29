"""Run the product transport against a local HTTP server. No external call."""
import http.client, threading, traceback
from http.server import BaseHTTPRequestHandler, HTTPServer
from smi_campaigns.responses.http import ResponsesHTTPTransport
BODY = b'{"ok": "' + b'x' * 3000 + b'"}'
class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def do_POST(self):
        self.rfile.read(int(self.headers['Content-Length'])); self.send_response(200)
        close = self.server.close_header
        if close: self.send_header('Connection', 'close')
        if self.server.chunked:
            self.send_header('Transfer-Encoding', 'chunked'); self.end_headers()
            for part in (BODY[:1000], BODY[1000:]): self.wfile.write(b'%x\r\n' % len(part) + part + b'\r\n'); self.wfile.flush()
            self.wfile.write(b'0\r\n\r\n')
        else:
            self.send_header('Content-Length', str(len(BODY))); self.end_headers(); self.wfile.write(BODY)
        self.close_connection = close
    def log_message(self, *args): pass
for chunked in (False, True):
    for close in (True, False):
        server = HTTPServer(('127.0.0.1', 0), Handler); server.chunked, server.close_header = chunked, close
        threading.Thread(target=server.serve_forever, daemon=True).start()
        factory = lambda host, timeout: http.client.HTTPConnection('127.0.0.1', server.server_port, timeout=timeout)
        name = f'{"chunked" if chunked else "content-length"}, server sends Connection: close = {close}'
        try: print(name, '-> OK', len(ResponsesHTTPTransport(enabled=True, connection_factory=factory).create({}, credential='dummy', timeout_seconds=5, max_response_bytes=100000)))
        except Exception as error:
            last = traceback.extract_tb(error.__traceback__)[-1]; print(name, '->', type(error).__name__, error, f'http.py:{last.lineno}')
        server.shutdown(); server.server_close()
