"""Load balancer for the gpt-oss servers, with health checks (23 Dec 2026).

    python3 lb.py <listen port> <backends file>

The backends file has one host:port per line ('#' starts a comment). It is read again every few seconds, so servers can
be added or removed while it runs. Every backend is checked with GET /v1/models every CHECK seconds; only backends that
answer are used. Each new connection (urllib in generate_dialogues.py opens one per request) goes to the healthy
backend with the fewest open connections. If the connection is refused, the backend is marked down at once and the next
one is tried. So when someone stops one of our servers, its requests fail once, the generator retries them (3 tries),
and the retries land on the other servers; when the server comes back it is used again without a restart.
"""
import asyncio, sys, time

PORT, CFG = int(sys.argv[1]), sys.argv[2]
CHECK = 5
backends = []                 # "host:port"
healthy = {}                  # "host:port" -> bool
active = {}                   # "host:port" -> open connections


def log(msg):
    print(time.strftime("%Y-%m-%d %H:%M:%S"), msg, flush=True)


def read_cfg():
    try:
        return [l.split("#")[0].strip() for l in open(CFG) if l.split("#")[0].strip()]
    except OSError:
        return backends


async def probe(b):
    host, port = b.rsplit(":", 1)
    try:
        r, w = await asyncio.wait_for(asyncio.open_connection(host, int(port)), 3)
        w.write(f"GET /v1/models HTTP/1.0\r\nHost: {host}\r\n\r\n".encode())
        await w.drain()
        data = await asyncio.wait_for(r.read(4096), 5)
        w.close()
        return data.startswith(b"HTTP/1.") and b" 200 " in data.split(b"\r\n", 1)[0]
    except Exception:
        return False


async def checker():
    global backends
    while True:
        new = read_cfg()
        if new != backends:
            log(f"backends: {new}")
            backends = new
        res = await asyncio.gather(*(probe(b) for b in backends))
        for b, ok in zip(backends, res):
            if healthy.get(b) != ok:
                log(f"{b} {'UP' if ok else 'DOWN'}")
            healthy[b] = ok
            active.setdefault(b, 0)
        await asyncio.sleep(CHECK)


async def pipe(r, w):
    try:
        while True:
            data = await r.read(65536)
            if not data:
                break
            w.write(data)
            await w.drain()
    except Exception:
        pass
    finally:
        try:
            w.close()
        except Exception:
            pass


async def handle(cr, cw):
    tried = set()
    while True:
        ups = [b for b in backends if healthy.get(b) and b not in tried]
        if not ups:
            cw.close()                         # nothing healthy left: the client sees an error and retries
            return
        b = min(ups, key=lambda x: active.get(x, 0))
        tried.add(b)
        host, port = b.rsplit(":", 1)
        try:
            sr, sw = await asyncio.wait_for(asyncio.open_connection(host, int(port)), 5)
        except Exception:
            if healthy.get(b):
                log(f"{b} DOWN (connect failed)")
            healthy[b] = False
            continue
        active[b] = active.get(b, 0) + 1
        try:
            await asyncio.gather(pipe(cr, sw), pipe(sr, cw))
        finally:
            active[b] -= 1
        return


async def status():
    while True:
        await asyncio.sleep(600)
        log("open: " + ", ".join(f"{b}={active.get(b, 0)}{'' if healthy.get(b) else '(down)'}" for b in backends))


async def main():
    asyncio.create_task(checker())
    asyncio.create_task(status())
    await asyncio.sleep(1)
    srv = await asyncio.start_server(handle, "0.0.0.0", PORT, backlog=8192, reuse_address=True)
    log(f"listening on :{PORT}, backends from {CFG}")
    async with srv:
        await srv.serve_forever()

asyncio.run(main())
