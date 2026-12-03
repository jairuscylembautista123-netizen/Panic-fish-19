#!/usr/bin/env python3
import os
import sys
import subprocess
import threading

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENGINE_PATH = os.path.join(BASE_DIR, "stockfish-19")


def forward_output(process):
    try:
        for line in process.stdout:
            if line.startswith("id name "):
                sys.stdout.write("id name Panic-Fish-19\n")
            else:
                sys.stdout.write(line)
            sys.stdout.flush()
    except Exception:
        pass


def main():
    process = subprocess.Popen(
        [ENGINE_PATH],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=sys.stderr,
        text=True,
        bufsize=1,
    )

    reader = threading.Thread(target=forward_output, args=(process,), daemon=True)
    reader.start()

    try:
        for line in sys.stdin:
            cmd = line.strip()
            if not cmd:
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
