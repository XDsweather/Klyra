"""LAN is opt-in. Detect an interface without sending an external request."""

import ipaddress
import socket
import subprocess
import sys


def local_ip():
    candidates = []
    if sys.platform == "darwin":
        for interface in ("en0", "en1"):
            try:
                result = subprocess.run(
                    ["/usr/sbin/ipconfig", "getifaddr", interface],
                    capture_output=True,
                    text=True,
                    timeout=1,
                )
                candidates.append(result.stdout.strip())
            except (OSError, subprocess.TimeoutExpired):
                pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.connect(("192.0.2.1", 9))
            candidates.append(sock.getsockname()[0])
    except OSError:
        pass
    try:
        candidates.extend(socket.gethostbyname_ex(socket.gethostname())[2])
    except OSError:
        pass
    for ip in candidates:
        try:
            addr = ipaddress.IPv4Address(ip)
        except ValueError:
            continue
        if not (addr.is_loopback or addr.is_unspecified or addr.is_multicast or addr.is_reserved):
            return str(addr)
    return None


def hosts(ip):
    import os

    extra = [
        h.strip()
        for h in os.getenv("ALLOWED_HOSTS", "").split(",")
        if h.strip() and h.strip() != "*"
    ]
    return ["127.0.0.1", "localhost", "testserver"] + ([ip] if ip else []) + extra


def lan_url(ip, port):
    return f"http://{ip}:{port}/?live" if ip else None
