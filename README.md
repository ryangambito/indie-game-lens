# Indie Game Lens

Finds Steam games with many reviews but low ratings, and uses Claude to show
what players keep complaining about, what they still like, and whether a small
team could make a better version.

![Sample results](docs/results.png)

## How it works

1. You choose a Steam tag, such as City Builder.
2. Python gets every game with that tag and keeps those with 100 to 600 reviews
   and 20 to 39% positive ratings. You can change these limits.
3. Claude reads up to 200 reviews per game and lists repeated complaints and
   strengths, citing the reviews behind each one.
4. Python checks that the cited reviews exist, calculates a score from 0 to 100
   and saves a CSV.

## Run it

You need your own Claude API key from https://platform.claude.com.

With DDEV, put `ANTHROPIC_API_KEY=your-key` in `.ddev/.env.web.local`, then:

    ddev start
    ddev exec python main.py

With Python on Mac or Linux:

    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    export ANTHROPIC_API_KEY=your-key
    python main.py

## Filters and options

Without options, the tool asks for a tag and uses the defaults below. Add any of
these after `main.py` to change one run:

| Option | What it does | Default |
| --- | --- | --- |
| `--tag "City Builder"` | Searches this Steam tag without asking | Asks you |
| `--min-reviews 100` | Fewest reviews a game can have | 100 |
| `--max-reviews 600` | Most reviews a game can have | 600 |
| `--min-rating 20` | Lowest % of positive reviews | 20 |
| `--max-rating 39` | Highest % of positive reviews | 39 |
| `--years 5` | Only games released in the last 5 years | 5 |
| `--include-free` | Also includes free games | Off |
| `--include-early-access` | Also includes Early Access games | Off |
| `--limit 10` | Most games to keep, most reviewed first | 10 |
| `--model claude-haiku-5-5` | Claude model that reads the reviews | claude-haiku-5-5 |
| `--no-analysis` | Lists the games without using Claude, for free | Off |
| `--help` | Shows every option | |

For example, this lists City Builder games from the last 3 years with 20 to 49%
positive reviews, without using Claude:

    python main.py --tag "City Builder" --max-rating 49 --years 3 --no-analysis

With DDEV, put `ddev exec` in front of the command. To change a default for every
run, edit `config.py`.

## Results

- Accuracy: the top complaint matched mine in NUMBER of 5 games.
- Cost: about $AMOUNT for 10 games with MODEL NAME.

## Known limits

- It reads English reviews only, and up to 100 of each kind per game.
- The score is a starting point for research, not a sales forecast.
- Steam's game list isn't fully documented, so it could change.

## License

MIT. This project isn't connected to Valve or Steam.