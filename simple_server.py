#!/usr/bin/env python3
import http.server
import socketserver
import os
import sys

class SimpleHTTPRequestHandler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory='/home/user/webapp', **kwargs)
    
    def end_headers(self):
        # 添加CORS头部和安全头部
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Headers', 'Content-Type')
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()
    
    def log_message(self, format, *args):
        sys.stdout.write(f"{self.log_date_time_string()} - {format % args}\n")
        sys.stdout.flush()

def run_server():
    PORT = 8000
    
    # 确保在正确的目录中
    os.chdir('/home/user/webapp')
    
    print(f"🌐 Starting web server on port {PORT}")
    print(f"📁 Serving files from: {os.getcwd()}")
    sys.stdout.flush()
    
    try:
        with socketserver.TCPServer(("0.0.0.0", PORT), SimpleHTTPRequestHandler) as httpd:
            print(f"✅ Server running at http://0.0.0.0:{PORT}")
            print("🚀 Server is ready to accept connections")
            sys.stdout.flush()
            httpd.serve_forever()
    except Exception as e:
        print(f"❌ Server error: {e}")
        sys.stdout.flush()
        raise

if __name__ == "__main__":
    run_server()