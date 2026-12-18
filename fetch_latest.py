#!/usr/bin/env python3
"""Fetch latest Douyin works for 珂姬与科技 without login.

Method (verified 2026-12-18): headless Chromium (Patchright) with iPhone
emulation opens the mobile share page; the page itself requests
/web/api/v2/aweme/post/ with its own signature; we intercept that response
and read aweme_list. Local Chromium cannot use the machine egress proxy
directly (tunnel fails: proxy wants preemptive Basic auth, Chromium waits
for a 407 challenge; and the proxy MITMs TLS with a CA Chromium does not
trust), so a tiny local forwarder adds the auth header and Chromium runs
with --ignore-certificate-errors.
"""
import os, socket, threading, base64, select, json, sys
from urllib.parse import urlparse, unquote

SEC_UID = "MS4wLjABAAAAV9d7Sz2k0Dlln_reBA49M9c3qOM3O6oLJrTXtR44UTUxXNfYwQzBaaZbGnF6cMbG"
FWD_PORT = 18081

def start_forwarder():
    proxy_url = os.environ.get("https_proxy") or os.environ.get("HTTPS_PROXY")
    if not proxy_url:
        return None
    u = urlparse(proxy_url)
    upstream_addr = (u.hostname, u.port)
    auth = base64.b64encode(f"{unquote(u.username or '')}:{unquote(u.password or '')}".encode()).decode()

    def relay(a, b):
        socks = [a, b]
        while True:
            r, _, _ = select.select(socks, [], [], 60)
            if not r:
                break
            for s in r:
                try:
                    data = s.recv(65536)
                except OSError:
                    data = b""
                if not data:
                    for x in socks:
                        try:
                            x.shutdown(socket.SHUT_RDWR)
                        except OSError:
                            pass
                    return
                (b if s is a else a).sendall(data)

    def handle(client):
        try:
            req = b""
            while b"\r\n\r\n" not in req:
                chunk = client.recv(4096)
                if not chunk:
                    return
                req += chunk
            head, rest = req.split(b"\r\n\r\n", 1)
            method, target, _ = head.split(b"\r\n")[0].decode("latin1").split(" ", 2)
            upstream = socket.create_connection(upstream_addr, timeout=15)
            if method.upper() == "CONNECT":
                upstream.sendall(
                    f"CONNECT {target} HTTP/1.1\r\nHost: {target}\r\n"
                    f"Proxy-Authorization: Basic {auth}\r\nProxy-Connection: Keep-Alive\r\n\r\n".encode())
                resp = b""
                while b"\r\n\r\n" not in resp:
                    chunk = upstream.recv(4096)
                    if not chunk:
                        break
                    resp += chunk
                client.sendall(resp)
                if rest:
                    upstream.sendall(rest)
                relay(client, upstream)
            else:
                upstream.sendall(head + b"\r\nProxy-Authorization: Basic " + auth.encode() + b"\r\n\r\n" + rest)
                relay(client, upstream)
        except Exception:
            pass
        finally:
            try:
                client.close()
            except OSError:
                pass

    srv = socket.socket()
    srv.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    srv.bind(("127.0.0.1", FWD_PORT))
    srv.listen(100)

    def accept_loop():
        while True:
            c, _ = srv.accept()
            threading.Thread(target=handle, args=(c,), daemon=True).start()

    threading.Thread(target=accept_loop, daemon=True).start()
    return f"http://127.0.0.1:{FWD_PORT}"

def fetch_latest():
    from patchright.sync_api import sync_playwright
    fwd = start_forwarder()
    captured = []
    with sync_playwright() as p:
        kwargs = dict(headless=True, args=["--no-sandbox", "--ignore-certificate-errors"])
        if fwd:
            kwargs["proxy"] = {"server": fwd}
        browser = p.chromium.launch(**kwargs)
        ctx = browser.new_context(
            user_agent="Mozilla/5.0 (iPhone; CPU iPhone OS 17_0 like Mac OS X) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.0 Mobile/15E148 Safari/604.1",
            viewport={"width": 390, "height": 844}, is_mobile=True, has_touch=True,
            locale="zh-CN", timezone_id="Asia/Shanghai", ignore_https_errors=True)
        page = ctx.new_page()

        def on_response(resp):
            if "aweme/post" in resp.url:
                try:
                    data = json.loads(resp.body())
                    if data.get("aweme_list"):
                        captured.append(data)
                except Exception:
                    pass

        page.on("response", on_response)
        page.goto(f"https://m.douyin.com/share/user/{SEC_UID}", wait_until="commit", timeout=60000)
        page.wait_for_timeout(10000)
        try:
            page.get_by_text("作品", exact=False).first.click(timeout=5000)
        except Exception:
            pass
        for _ in range(6):
            if captured:
                break
            page.wait_for_timeout(5000)
        browser.close()
    if not captured:
        raise RuntimeError("no aweme/post response captured")
    items = []
    seen = set()
    for batch in captured:
        for a in batch.get("aweme_list") or []:
            aid = a.get("aweme_id")
            if aid and aid not in seen:
                seen.add(aid)
                items.append({"aweme_id": aid, "desc": a.get("desc") or ""})
    return items

if __name__ == "__main__":
    items = fetch_latest()
    print(json.dumps(items, ensure_ascii=False, indent=2))
    print(f"# total {len(items)}", file=sys.stderr)
