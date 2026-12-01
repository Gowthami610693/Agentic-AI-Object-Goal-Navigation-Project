import socket

from server.app import create_app

if __name__ == "__main__":
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
    except OSError:
        ip = "your-pc-ip"
    print(f"\n  Computer : http://localhost:5000\n  Phone    : http://{ip}:5000  (same Wi-Fi)\n")
    create_app().run(host="0.0.0.0", port=5000, threaded=True)
