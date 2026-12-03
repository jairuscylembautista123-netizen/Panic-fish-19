#!/usr/bin/env python3
import os
import sys
import subprocess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENGINE_PATH = os.path.join(BASE_DIR, "stockfish-19")


def main():
    process = subprocess.Popen(
        [ENGINE_PATH],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=sys.stderr,
        text=True,
        bufsize=1,
    )

    try:
        for line in sys.stdin:
            cmd = line.strip()
            if not cmd:
                continue

            if cmd == "uci":
                process.stdin.write("uci\n")
                process.stdin.flush()
                while True:
                    out = process.stdout.readline()
                    if not out:
                        break
                    if out.startswith("id name "):
                        sys.stdout.write("id name Panic-Fish-19\n")
                    else:
                        sys.stdout.write(out)
                    sys.stdout.flush()
                    if out.strip() == "uciok":
                        break
                continue

            process.stdin.write(line)
            process.stdin.flush()

            if cmd == "quit":
                break
    except (BrokenPipeError, KeyboardInterrupt):
        pass
    finally:
        if process.poll() is None:
            process.terminate()


if __name__ == "__main__":
    main()
