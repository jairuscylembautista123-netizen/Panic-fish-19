import sys
import random
import chess
import chess.engine

STOCKFISH_PATH = "./engines/stockfish-19"

def main():
    engine = chess.engine.SimpleEngine.popen_uci(STOCKFISH_PATH)
    board = chess.Board()
    current_elo = 3650
    checks_taken = 0
    last_checked_ply = -1

    for line in sys.stdin:
        cmd = line.strip()
        if not cmd:
            continue

        if cmd == "uci":
            print("id name Panic-Fish 19")
            print("id author Jairus")
            print("option name Hash type spin default 512 min 1 max 33554432")
            print("option name Threads type spin default 4 min 1 max 1024")
            print("option name Move Overhead type spin default 100 min 0 max 5000")
            print("option name Ponder type check default false")
            print("uciok", flush=True)

        elif cmd.startswith("setoption"):
            parts = cmd.split()
            if "name" in parts and "value" in parts:
                n_idx = parts.index("name") + 1
                v_idx = parts.index("value")
                opt_name = " ".join(parts[n_idx:v_idx])
                opt_val = " ".join(parts[v_idx + 1:])
                if opt_name in ["Hash", "Threads", "Move Overhead"]:
                    engine.configure({opt_name: int(opt_val)})

        elif cmd == "isready":
            print("readyok", flush=True)

        elif cmd == "ucinewgame":
            board.reset()
            current_elo = 3650
            checks_taken = 0
            last_checked_ply = -1
            engine.configure({"UCI_LimitStrength": False})

        elif cmd.startswith("position"):
            tokens = cmd.split()
            if "startpos" in tokens:
                board.reset()
                moves_idx = tokens.index("moves") + 1 if "moves" in tokens else len(tokens)
            elif "fen" in tokens:
                fen_idx = tokens.index("fen") + 1
                moves_idx = tokens.index("moves") + 1 if "moves" in tokens else len(tokens)
                fen = " ".join(tokens[fen_idx:moves_idx - (1 if "moves" in tokens else 0)])
                board.set_fen(fen)
            else:
                moves_idx = len(tokens)

            for m in tokens[moves_idx:]:
                board.push_uci(m)

            if board.is_check() and board.ply() != last_checked_ply:
                checks_taken += 1
                current_elo -= 300
                last_checked_ply = board.ply()

        elif cmd.startswith("go"):
            legal_moves = list(board.legal_moves)
            if not legal_moves:
                print("bestmove 0000", flush=True)
                continue

            if current_elo >= 3200:
                engine.configure({"UCI_LimitStrength": False})
                res = engine.play(board, chess.engine.Limit(time=0.2))
                best = res.move

            elif current_elo >= 1320:
                engine.configure({"UCI_LimitStrength": True, "UCI_Elo": current_elo})
                res = engine.play(board, chess.engine.Limit(time=0.15))
                best = res.move

            elif current_elo > 0:
                blunder_chance = 1.0 - (current_elo / 1320.0)
                if random.random() < blunder_chance:
                    best = random.choice(legal_moves)
                else:
                    engine.configure({"UCI_LimitStrength": True, "UCI_Elo": 1320})
                    res = engine.play(board, chess.engine.Limit(depth=1))
                    best = res.move

            else:
                engine.configure({"UCI_LimitStrength": False})
                worst_move = legal_moves[0]
                worst_score = -float("inf")
                for move in legal_moves:
                    board.push(move)
                    info = engine.analyse(board, chess.engine.Limit(depth=3))
                    score = info["score"].relative.score(mate_score=10000)
                    board.pop()
                    if score is not None and score > worst_score:
                        worst_score = score
                        worst_move = move
                best = worst_move

            print(f"info string Checks: {checks_taken} | Current ELO: {current_elo}", flush=True)
            print(f"bestmove {best.uci()}", flush=True)

        elif cmd == "quit":
            engine.quit()
            break

if __name__ == "__main__":
    main()
