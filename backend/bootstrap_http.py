"""Closed maintenance endpoint for provisioning the persistent ledger before app startup."""
import os
from http.server import BaseHTTPRequestHandler,HTTPServer


class BootstrapHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        payload=b'{"status":"configuration_required"}'
        self.send_response(200 if self.path=='/api/' else 503)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('Content-Length',str(len(payload)))
        self.end_headers()
        self.wfile.write(payload)

    def log_message(self,*args):
        return


if __name__=='__main__':
    HTTPServer(('0.0.0.0',int(os.getenv('PORT','8000'))),BootstrapHandler).serve_forever()
