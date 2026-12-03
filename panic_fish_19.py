#!/usr/bin/env python3
import os
import sys
import random
import subprocess
import threading
import chess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENGINE_PATH = os.path.join(BASE_DIR, "stockfish-19")

# --- STACKING PANIC-FISH SETTINGS ---
START_ELO = 3190       # Starting strength before any checks
PANIC_DROP = 400       # Drops -400 Elo EVERY time it gets put in check!
MIN_ELO = 20           # Lowest possible ELO meltdown floor

# --- MULTI-OPENING BOOK ---
OPENING_BOOK = {
    "": ["e2e4", "d2d4", "c2c4"],
    "e2e4": ["c7c5", "e7e5", "c7c6"],
    "e2e4 e7e5": ["g1f3"],
    "e2e4 e7e5 g1f3 b8c6": ["f1b5", "f1c4"],
    "d2d4": ["g8f6", "d7d5"],
    "d2d4 d7d5": ["c2c4"],
}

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

def apply_panic_elo(process, current_elo):
    if current_elo >= START_ELO:
        # Full Stockfish 19 power
        process.stdin.write("setoption name UCI_LimitStrength value false\n")
        process.stdin.write("setoption name Skill Level value 20\n")
    elif current_elo >= 1320:
        # Standard Stockfish Elo weakening (3190 down to 1320)
        process.stdin.write("setoption name UCI_LimitStrength value true\n")
        process.stdin.write(f"setoption name UCI_Elo value {current_elo}\n")
    else:
        # Sub-1320 MELTDOWN MODE (920 -> 520 -> 120 -> 20 ELO!)
        process.stdin.write("setoption name UCI_LimitStrength value false\n")
        process.stdin.write("setoption name Skill Level value 0\n")
    process.stdin.flush()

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

    board = chess.Board()
    current_moves = ""
    is_standard = True
    check_count = 0
    current_elo = START_ELO

    try:
        for line in sys.stdin:
            cmd = line.strip()
            if not cmd:
                continue

            if cmd == "ucinewgame":
                check_count = 0
                current_elo = START_ELO
                apply_panic_elo(process, current_elo)

            elif cmd.startswith("position "):
                is_standard = True
                check_count = 0
                if cmd.startswith("position startpos"):
                    board = chess.Board()
                    if "moves " in cmd:
                        current_moves = cmd.split("moves ", 1)[1].strip()
                        for m in current_moves.split():
                            try:
                                board.push_uci(m)
                                # Count every time the opponent puts Panic-Fish in check!
                                if board.is_check():
                                    check_count += 1
                            except ValueError:
                                is_standard = False
                                break
                    else:
                        current_moves = ""
                elif cmd.startswith("position fen "):
                    current_moves = None
                    rest = cmd[len("position fen "):]
                    if " moves " in rest:
                        fen_part, moves_part = rest.split(" moves ", 1)
                        try:
                            board = chess.Board(fen_part.strip())
                            for m in moves_part.strip().split():
                                board.push_uci(m)
                                if board.is_check():
                                    check_count += 1
                        except ValueError:
                            is_standard = False
                    else:
                        try:
                            board = chess.Board(rest.strip())
                        except ValueError:
                            is_standard = False

                # Note: divide by 2 if you only want checks AGAINST Panic-Fish, 
                # or keep every check in the game for maximum chaos!
                current_elo = max(MIN_ELO, START_ELO - (check_count * PANIC_DROP))

            elif cmd.startswith("go "):
                # Only use opening book if Panic-Fish hasn't panicked yet!
                if check_count == 0 and current_moves in OPENING_BOOK:
                    chosen_move = random.choice(OPENING_BOOK[current_moves])
                    sys.stdout.write(f"bestmove {chosen_move}\n")
                    sys.stdout.flush()
                    continue

                apply_panic_elo(process, current_elo)

                # Total 20 ELO Meltdown: play random legal moves or depth 1!
                if is_standard and current_elo <= 400:
                    legal_moves = list(board.legal_moves)
                    if legal_moves and random.random() < 0.75:
                        blunder = random.choice(legal_moves).uci()
                        sys.stdout.write(f"bestmove {blunder}\n")
                        sys.stdout.flush()
                        continue
                    process.stdin.write("go depth 1\n")
                    process.stdin.flush()
                    continue
                elif current_elo < 1320:
                    process.stdin.write("go depth 1\n")
                    process.stdin.flush()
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
