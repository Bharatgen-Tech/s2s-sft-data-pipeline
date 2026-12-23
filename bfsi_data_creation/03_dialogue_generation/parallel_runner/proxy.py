"""TCP forwarder for the gpt-oss port, so a server can be restarted without failing the requests sent to it (23 Dec 2026).

    python3 proxy.py <listen port> <backends file>

The backends file has one host:port per line, read again for every new connection, so it can be changed while the proxy
runs. Each connection goes to the next backend in turn (urllib in generate_dialogues.py opens one connection per request).
"""
import asyncio, itertools, sys

PORT, CFG = int(sys.argv[1]), sys.argv[2]
counter = itertools.count()


def backends():
    try:
        return [l.strip() for l in open(CFG) if l.strip() and not l.startswith("#")]
    except OSError:
        return []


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
    bs = backends()
    for _ in range(max(1, len(bs))):
        if not bs:
            break
        host, port = bs[next(counter) % len(bs)].rsplit(":", 1)
        try:
            sr, sw = await asyncio.wait_for(asyncio.open_connection(host, int(port)), 5)
        except Exception:
            continue
        await asyncio.gather(pipe(cr, sw), pipe(sr, cw))
        return
    cw.close()


async def main():
    srv = await asyncio.start_server(handle, "0.0.0.0", PORT, backlog=4096, reuse_address=True)
    print(f"forwarding :{PORT} to the backends in {CFG}", flush=True)
    async with srv:
        await srv.serve_forever()

asyncio.run(main())
