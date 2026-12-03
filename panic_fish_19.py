name: Run Panic-Fish-19

on:
  workflow_dispatch:
  schedule:
    - cron: '0 */6 * * *'

concurrency:
  group: panic-fish-19-bot
  cancel-in-progress: false

jobs:
  run-bot:
    runs-on: ubuntu-latest
    timeout-minutes: 345
    steps:
      - uses: actions/checkout@v6

      - name: Set up Python
        uses: actions/setup-python@v6
        with:
          python-version: '3.12'

      - name: Upgrade account to BOT
        env:
          LICHESS_TOKEN: ${{ secrets.LICHESS_TOKEN }}
        run: |
          curl -s -X POST "https://lichess.org" \
          -H "Authorization: Bearer $LICHESS_TOKEN"

      - name: Download lichess-bot, Stockfish 19 & Fairy-Stockfish
        env:
          GH_TOKEN: ${{ secrets.GITHUB_TOKEN }}
        run: |
          gh repo clone lichess-bot-devs/lichess-bot bot -- --depth 1
          mkdir -p bot/engines

          gh release download --repo official-stockfish/Stockfish --pattern "stockfish-ubuntu-x86-64-avx2.tar" -O sf.tar
          mkdir -p sf_tmp
          tar -xf sf.tar -C sf_tmp --strip-components=1
          find sf_tmp -type f -executable -name "stockfish*" -exec mv {} bot/engines/stockfish-19 \;
          chmod +x bot/engines/stockfish-19
          rm -rf sf.tar sf_tmp

          gh release download --repo fairy-stockfish/Fairy-Stockfish --pattern "fairy-stockfish-largeboard_x86-64" -O bot/engines/fairy-stockfish
          chmod +x bot/engines/fairy-stockfish

      - name: Install dependencies & configure
        env:
          LICHESS_TOKEN: ${{ secrets.LICHESS_TOKEN }}
        run: |
          cd bot
          cp ../panic_fish_19.py engines/panic_fish_19.py
          chmod +x engines/panic_fish_19.py
          pip install -r requirements.txt chess
          cat << EOF > config.yml
          token: "$LICHESS_TOKEN"
          url: "https://lichess.org"

          engine:
            dir: "./engines/"
            name: "panic_fish_19.py"
            interpreter: "python"
            working_dir: ""
            protocol: "uci"
            ponder: false
            uci_options:
              Move Overhead: 100
              Threads: 4
              Hash: 712
            go_commands:
              movetime: 3000
            polyglot:
              enabled: false
            online_moves:
              max_out_of_book_moves: 99
              max_retries: 2
              max_depth: 9999
              lichess_cloud_analysis:
                enabled: false
              lichess_opening_explorer:
                enabled: true
                source: "lichess"
                sort: "winrate"
                min_games: 10
              online_egtb:
                enabled: false
            draw_or_resign:
              resign_enabled: false
              offer_draw_enabled: false
              offer_draw_score: 0
              offer_draw_for_zero: false
              offer_draw_moves: 15
              offer_draw_pieces: 10
              silence_stderr: false

          engine_overrides:
            antichess:
              name: "fairy-stockfish"
            atomic:
              name: "fairy-stockfish"
            crazyhouse:
              name: "fairy-stockfish"
            horde:
              name: "fairy-stockfish"
            kingOfTheHill:
              name: "fairy-stockfish"
            racingKings:
              name: "fairy-stockfish"
            threeCheck:
              name: "fairy-stockfish"

          abort_time: 30
          fake_think_time: false
          rate_limiting_delay: 0
          move_overhead: 30
          max_takebacks_accepted: 0
          quit_after_all_games_finish: false

          challenge:
            concurrency: 5
            sort_by: "best"
            preference: "human"
            accept_bot: true
            only_bot: false
            max_increment: 180
            min_increment: 0
            max_base: 315360000
            min_base: 60
            max_days: 14
            min_days: 1
            variants:
              - standard
              - chess960
              - fromPosition
              - antichess
              - atomic
              - crazyhouse
              - horde
              - kingOfTheHill
              - racingKings
              - threeCheck
            time_controls:
              - bullet
              - blitz
              - rapid
              - classical
            modes:
              - casual
              - rated
            bullet_requires_increment: false
            min_rating: 0
            max_rating: 9999
            allow_provisional: true
            max_simultaneous_games_per_user: 2
            games_reserved_for_humans: 0

          greeting:
            hello: "hi."
            goodbye: "gg."
            hello_spectators: "hi."
            goodbye_spectators: "cool."

          matchmaking:
            allow_matchmaking: true
            allow_during_games: false
            challenge_variant: "standard"
            challenge_timeout: 1
            challenge_initial_time:
              - 60
              - 180
              - 300
              - 600
            challenge_increment:
              - 0
              - 2
              - 3
              - 5
            challenge_mode: "rated"
            challenge_filter: "coarse"
            delay: 3
          EOF

      - name: Start Panic-Fish-19
        continue-on-error: true
        run: |
          cd bot
          timeout -s INT 330m python lichess-bot.py || true

      - name: Trigger next workflow run
        if: always()
        env:
          GH_TOKEN: ${{ secrets.GH_PAT }}
        run: |
          gh workflow run "Run Panic-Fish-19" --repo ${{ github.repository }}
