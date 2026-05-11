# Dominican RP Economy Bot

A beginner-friendly economy bot for a Dominican Republic roleplay Discord server.

## Features

- Automatic user account creation
- Starting balance: RD$1000
- Cash and bank wallets
- Deposits and withdrawals
- User-to-user transfers
- Work system with random jobs and RD$300–RD$1200 salaries
- Daily reward of RD$2000
- Police fine system restricted to `Policía Nacional`
- Leaderboard for the richest users
- Clean Discord embeds and logs support
- SQLite persistence

## Project Structure

- `main.py` — bot implementation
- `database.db` — SQLite database file
- `requirements.txt` — Python dependencies
- `.env.example` — environment variable template

## Setup

1. Install Python 3.10 or newer.
2. Copy `.env.example` to `.env` and add your bot token.
3. Install dependencies:

```bash
pip install -r requirements.txt
```

4. Create or invite your bot with `applications.commands` and `bot` scopes.
5. Optional: create a text channel named `economy-logs` for fines, transfers, and account logs.
6. Run the bot:

```bash
python main.py
```

## Commands

Prefix commands:
- `!balance`
- `!deposit <amount>`
- `!withdraw <amount>`
- `!transfer @user <amount>`
- `!trabajar`
- `!daily`
- `!multar @user <amount> <reason>`
- `!top`

Slash commands are also available for the same economy actions.

## Notes

- `!multar` requires the `Policía Nacional` role.
- Logs are sent to a channel matching `economy-logs`, `logs`, or `dominican-rp-logs` if it exists.
