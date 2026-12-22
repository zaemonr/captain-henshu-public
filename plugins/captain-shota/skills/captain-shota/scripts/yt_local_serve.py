#!/usr/bin/env python3
"""Serve exactly one video file to YouTube Studio for a browser upload (127.0.0.1 only).

Usage: python3 -I yt_local_serve.py <video.mp4> [port=18777]
Run it in the background, hand the file over from the Studio page (see
references/review-fix-upload.md), then stop it (pkill -f yt_local_serve.py).
Only /v.mp4 is served, only to https://studio.youtube.com (CORS + Private Network Access headers).
"""
import http.server, os, sys
F = sys.argv[1]; PORT = int(sys.argv[2]) if len(sys.argv) > 2 else 18777
ORIGIN = 'https://studio.youtube.com'
class H(http.server.BaseHTTPRequestHandler):
    def cors(self):
        self.send_header('Access-Control-Allow-Origin', ORIGIN)
        self.send_header('Access-Control-Allow-Private-Network', 'true')
        self.send_header('Access-Control-Allow-Methods', 'GET, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', '*')
    def do_OPTIONS(self):
        self.send_response(204); self.cors(); self.end_headers()
    def do_GET(self):
        if self.path.split('?')[0] != '/v.mp4':
            self.send_response(404); self.end_headers(); return
        self.send_response(200); self.cors()
        self.send_header('Content-Type', 'video/mp4')
        self.send_header('Content-Length', str(os.path.getsize(F))); self.end_headers()
        with open(F, 'rb') as f:
            while True:
                b = f.read(8 << 20)
                if not b: break
                self.wfile.write(b)
    def log_message(self, *a): sys.stderr.write((a[0] % a[1:]) + '\n')
http.server.ThreadingHTTPServer(('127.0.0.1', PORT), H).serve_forever()
