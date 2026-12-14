"""Build and preview the HAI-HKUST static site."""

import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import sys
from threading import Thread
from time import sleep

from scripts.build_site import ASSETS, OUTPUT, PAGES, ROOT, build


DEFAULT_PORT = 8765
HOST = "127.0.0.1"


def source_state():
    paths = [ROOT / name for name in (*PAGES, "robots.txt", ".nojekyll")]
    paths.extend(path for path in ASSETS.rglob("*") if path.is_file())
    state = {}
    for path in paths:
        try:
            state[path] = path.stat().st_mtime_ns
        except FileNotFoundError:
            continue
    return state


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, help=f"Preview port (default: {DEFAULT_PORT})")
    parser.add_argument("--build-only", action="store_true", help="Build and verify without starting a server")
    args = parser.parse_args()
    if args.port is not None and not 0 <= args.port <= 65535:
        parser.error("--port must be between 0 and 65535")
    if args.build_only:
        build()
        return

    handler = partial(SimpleHTTPRequestHandler, directory=str(OUTPUT))
    port = DEFAULT_PORT if args.port is None else args.port
    try:
        server = ThreadingHTTPServer((HOST, port), handler)
    except OSError as error:
        if args.port is not None:
            parser.exit(1, f"Cannot use port {port}: {error}\n")
        server = ThreadingHTTPServer((HOST, 0), handler)
        print(f"Cannot use port {port}. Using port {server.server_port}.")

    with server:
        previous = source_state()
        build()
        print(f"Preview at http://{HOST}:{server.server_port}/", flush=True)
        print("Saving site files rebuilds the preview. Refresh the browser to see changes.", flush=True)
        worker = Thread(target=server.serve_forever, daemon=True)
        worker.start()
        try:
            while True:
                sleep(0.5)
                current = source_state()
                if current != previous:
                    previous = current
                    try:
                        build()
                    except (OSError, ValueError) as error:
                        print(f"Preview build failed: {error}", file=sys.stderr, flush=True)
        except KeyboardInterrupt:
            pass
        finally:
            server.shutdown()
            worker.join()


if __name__ == "__main__":
    main()
