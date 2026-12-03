#!/usr/bin/env python3
import os
import sys
import random
import subprocess
import threading
import chess

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
ENGINE_PATH = os.path.join(BASE_DIR, "stockfish-19")

START_ELO = 3190
PANIC_DROP = 400
MIN_ELO = 20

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

    board = chess.Board()
    is_standard = True
    checks_against_me = 0
    current_elo = START_ELO
    last_applied_elo = None

    try:
        for line in sys.stdin:
            cmd = line.strip()
            if not cmd:
                continue

            if cmd == "ucinewgame":
                checks_against_me = 0
                current_elo = START_ELO
                last_applied_elo = None

            elif cmd.startswith("position "):
                is_standard = True
                checks_against_me = 0
                if cmd.startswith("position startpos"):
                    board = chess.Board()
                    if "moves " in cmd:
                        moves_list = cmd.split("moves ", 1)[1].strip().split()
                        bot_color = chess.WHITE if len(moves_list) % 2 == 0 else chess.BLACK
                        for m in moves_list:
                            try:
                                board.push_uci(m)
                                if board.turn == bot_color and board.is_check():
                                    checks_against_me += 1
                            except ValueError:
                                is_standard = False
                                break
                elif cmd.startswith("position fen "):
                    rest = cmd[len("position fen "):]
                    if " moves " in rest:
                        fen_part, moves_part = rest.split(" moves ", 1)
                        moves_list = moves_part.strip().split()
                        try:
                            board = chess.Board(fen_part.strip())
                            bot_color = board.turn if len(moves_list) % 2 == 0 else not board.turn
                            for m in moves_list:
                                board.push_uci(m)
                                if board.turn == bot_color and board.is_check():
                                    checks_against_me += 1
                        except ValueError:
                            is_standard = False
                    else:
                        try:
                            board = chess.Board(rest.strip())
                        except ValueError:
                            is_standard = False

                current_elo = max(MIN_ELO, START_ELO - (checks_against_me * PANIC_DROP))

            elif cmd.startswith("go "):
                if current_elo != last_applied_elo:
                    if current_elo >= START_ELO:
                        process.stdin.write("setoption name UCI_LimitStrength value false\n")
                        process.stdin.write("setoption name Skill Level value 20\n")
                    elif current_elo >= 1320:
                        process.stdin.write("setoption name UCI_LimitStrength value true\n")
                        process.stdin.write(f"setoption name UCI_Elo value {current_elo}\n")
                    else:
                        process.stdin.write("setoption name UCI_LimitStrength value false\n")
                        process.stdin.write("setoption name Skill Level value 0\n")
                    process.stdin.flush()
                    last_applied_elo = current_elo

                # 20 ELO Meltdown mode (<= 400 Elo)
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
