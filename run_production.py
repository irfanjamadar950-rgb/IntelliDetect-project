"""
Production WSGI server for Windows / LAN deployment using Waitress.
Serves IntelliDetect across local network (e.g., college lab, demo presentations).
"""
import os
import socket
from waitress import serve
from app import app

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    local_ip = get_local_ip()
    print("=" * 60)
    print("🚀 IntelliDetect Production Server Started (Waitress WSGI)")
    print(f"👉 Local Access:   http://localhost:{port}")
    print(f"👉 Network Access: http://{local_ip}:{port}")
    print("=" * 60)
    serve(app, host="0.0.0.0", port=port, threads=6)
