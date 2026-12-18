#!/usr/bin/env python3
"""
Drive Home Assistant's first-run onboarding wizard via its internal REST
endpoints, so the only thing left in the web UI is anything these calls
can't reach (e.g. picking specific integrations to set up).

These endpoints (/api/onboarding/*) are NOT a documented/stable public API
-- they're what the onboarding frontend itself calls, reverse-engineered
from Home Assistant core's test suite (tests/components/onboarding/).
They can change between core versions. If a step 400s, the fallback is
always: open the instance in a browser and finish that one step by hand.

Usage:
    python3 onboard.py --host 192.168.0.XXX \
        --name "Solace" --username admin --password-file /path/to/password \
        --location-name Home --lat 00.0 --lon -000.0 \
        --elevation 0 --unit-system metric --time-zone America/Los_Angeles

Only run this against a Home Assistant instance that has never been
onboarded (fresh flash). It resumes a run whose user step is done, and
refuses once every step is done.
"""
import argparse
import sys
import requests
from urllib.parse import urlparse


ORIGIN = None  # set by resolve_origin(); HAOS may redirect :8123 -> :80


def resolve_origin(host):
    """Follow any redirect once and use the final origin for every call.

    requests drops the Authorization header when a redirect changes the
    port, so authenticated calls must go straight to the final origin.
    """
    global ORIGIN
    if urlparse(f"//{host}").port:  # explicit port: probe it as given
        r = requests.get(f"http://{host}/api/onboarding", timeout=10)
    else:
        try:
            r = requests.get(f"http://{host}:8123/api/onboarding", timeout=10)
        except requests.ConnectionError:  # newer HAOS answers on :80 only
            r = requests.get(f"http://{host}/api/onboarding", timeout=10)
    u = urlparse(r.url)
    ORIGIN = f"{u.scheme}://{u.netloc}"


def api(host):
    return f"{ORIGIN}/api"


def onboarding_status(host):
    r = requests.get(f"{api(host)}/onboarding", timeout=10, allow_redirects=True)
    if r.status_code in (401, 403, 404):
        # Onboarding view is unauthenticated until the wizard is finished;
        # after that (or behind an auth proxy) it answers 401/404.
        print(f"{r.url} answered {r.status_code}: this instance is already "
              "onboarded, still starting, or behind an auth proxy. Not touching it.")
        sys.exit(1)
    r.raise_for_status()
    return r.json()  # list of {"step": "...", "done": bool}


def step_done(status, step):
    return any(s["step"] == step and s["done"] for s in status)


def create_user(host, name, username, password, language="en"):
    r = requests.post(
        f"{api(host)}/onboarding/users",
        json={
            "client_id": f"{ORIGIN}/",
            "name": name,
            "username": username,
            "password": password,
            "language": language,
        },
        timeout=10,
    )
    r.raise_for_status()
    return r.json()  # {"auth_code": "...", ...}


def exchange_token(host, auth_code):
    r = requests.post(
        f"{ORIGIN}/auth/token",
        data={
            "grant_type": "authorization_code",
            "code": auth_code,
            "client_id": f"{ORIGIN}/",
        },
        timeout=10,
    )
    r.raise_for_status()
    return r.json()["access_token"]


def login(host, username, password):
    """Log in to an existing user (resume after the user step is done)."""
    cid = f"{ORIGIN}/"
    r = requests.post(f"{ORIGIN}/auth/login_flow", timeout=10, json={
        "client_id": cid, "handler": ["homeassistant", None],
        "redirect_uri": cid})
    r.raise_for_status()
    r = requests.post(f"{ORIGIN}/auth/login_flow/{r.json()['flow_id']}",
                      timeout=10, json={"client_id": cid,
                      "username": username, "password": password})
    r.raise_for_status()
    res = r.json()
    if res.get("type") != "create_entry":
        raise RuntimeError("login did not finish (wrong password or MFA?): "
                           f"{res.get('errors') or res.get('step_id')}")
    return exchange_token(host, res["result"])


def ws_call(host, token, msg):
    """One authenticated HA websocket command, stdlib only (no ws library).

    Core settings have no REST endpoint; the frontend uses the websocket
    command config/core/update.
    """
    import base64, json, os, socket, struct
    u = urlparse(ORIGIN)
    sock = socket.create_connection((u.hostname, u.port or 80), timeout=15)
    key = base64.b64encode(os.urandom(16)).decode()
    sock.sendall((f"GET /api/websocket HTTP/1.1\r\nHost: {u.netloc}\r\n"
                  "Upgrade: websocket\r\nConnection: Upgrade\r\n"
                  f"Sec-WebSocket-Key: {key}\r\n"
                  "Sec-WebSocket-Version: 13\r\n\r\n").encode())
    buf = b""
    while b"\r\n\r\n" not in buf:
        buf += sock.recv(4096)
    head, buf = buf.split(b"\r\n\r\n", 1)
    if b" 101 " not in head.split(b"\r\n")[0]:
        raise RuntimeError(f"websocket upgrade failed: {head[:80]!r}")

    def need(n):
        nonlocal buf
        while len(buf) < n:
            buf += sock.recv(4096)

    def recv():
        nonlocal buf
        need(2)
        ln = buf[1] & 0x7F
        off = 2
        if ln == 126:
            need(4); ln = struct.unpack(">H", buf[2:4])[0]; off = 4
        elif ln == 127:
            need(10); ln = struct.unpack(">Q", buf[2:10])[0]; off = 10
        need(off + ln)
        data, buf = buf[off:off + ln], buf[off + ln:]
        return json.loads(data)

    def send(obj):
        data = json.dumps(obj).encode()
        mask = os.urandom(4)
        hdr = bytes([0x81])
        n = len(data)
        hdr += (bytes([0x80 | n]) if n < 126
                else bytes([0x80 | 126]) + struct.pack(">H", n))
        sock.sendall(hdr + mask + bytes(b ^ mask[i % 4]
                                        for i, b in enumerate(data)))

    recv()  # auth_required
    send({"type": "auth", "access_token": token})
    if recv().get("type") != "auth_ok":
        raise RuntimeError("websocket auth failed")
    send({"id": 1, **msg})
    while True:
        r = recv()
        if r.get("id") == 1:
            sock.close()
            return r


def core_config(host, token, location_name, lat, lon, elevation, unit_system, time_zone):
    r = requests.post(
        f"{api(host)}/onboarding/core_config",
        headers={"Authorization": f"Bearer {token}"},
        timeout=15,
    )
    # The onboarding step only marks it done; the values go in over websocket.
    # 403 = step already done on an earlier (resumed) run.
    if r.status_code != 403:
        r.raise_for_status()
    res = ws_call(host, token, {
        "type": "config/core/update",
        "location_name": location_name,
        "latitude": lat,
        "longitude": lon,
        "elevation": elevation,
        "unit_system": unit_system,
        "time_zone": time_zone,
    })
    if not res.get("success"):
        raise RuntimeError(f"config/core/update failed: {res}")


def finish_integration_step(host, token):
    r = requests.post(
        f"{api(host)}/onboarding/integration",
        headers={"Authorization": f"Bearer {token}"},
        json={"client_id": f"{ORIGIN}/",
              "redirect_uri": f"{ORIGIN}/?auth_callback=1"},
        timeout=15,
    )
    if r.status_code != 403:  # 403 = already done
        r.raise_for_status()


def finish_analytics_step(host, token):
    r = requests.post(
        f"{api(host)}/onboarding/analytics",
        headers={"Authorization": f"Bearer {token}"},
        timeout=15,
    )
    # Non-fatal if this one 404s on older/newer core -- analytics opt-in
    # can be set later in the UI either way.
    if r.status_code not in (200, 404):
        print(f"  (analytics step returned {r.status_code}, continuing)", file=sys.stderr)


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--host", required=True)
    p.add_argument("--name", required=True)
    p.add_argument("--username", required=True)
    pw = p.add_mutually_exclusive_group(required=True)
    pw.add_argument("--password")
    pw.add_argument("--password-file", help="read the password from this file")
    p.add_argument("--location-name", default="Home")
    p.add_argument("--lat", type=float, required=True)
    p.add_argument("--lon", type=float, required=True)
    p.add_argument("--elevation", type=int, default=0)
    p.add_argument("--unit-system", default="metric", choices=["metric", "us_customary"])
    p.add_argument("--time-zone", required=True)
    args = p.parse_args()
    if args.password_file:
        with open(args.password_file) as f:
            args.password = f.read().strip()

    resolve_origin(args.host)
    status = onboarding_status(args.host)
    print("Current onboarding status:", status)

    if all(x["done"] for x in status):
        print("Every onboarding step is already done. Finish in the web UI.")
        sys.exit(1)

    if step_done(status, "user"):
        print("== user exists; logging in to resume ==")
        token = login(args.host, args.username, args.password)
    else:
        print("== creating admin user ==")
        result = create_user(args.host, args.name, args.username, args.password)
        token = exchange_token(args.host, result["auth_code"])
    print("  got access token")

    print("== setting location/timezone/units ==")
    core_config(args.host, token, args.location_name, args.lat, args.lon,
                args.elevation, args.unit_system, args.time_zone)

    print("== finishing integration-discovery step ==")
    finish_integration_step(args.host, token)

    print("== finishing analytics step ==")
    finish_analytics_step(args.host, token)

    print()
    print(f"Done. Log in at {ORIGIN} as '{args.username}'.")
    print("From there: Settings > Add-ons > Add-on Store for ESPHome, "
          "Mosquitto, SSH & Web Terminal, etc.")


if __name__ == "__main__":
    main()
