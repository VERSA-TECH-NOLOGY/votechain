
import sqlite3
import json
import hashlib

from pathlib import Path
from datetime import datetime, timezone
from werkzeug.security import generate_password_hash, check_password_hash

from blockchain import calculate_hash


# Store our database inside the project folder.
DATABASE_FOLDER = Path(__file__).parent / "instance"
DATABASE_FOLDER.mkdir(exist_ok=True)

DATABASE_PATH = DATABASE_FOLDER / "votechain.db"


# Our fictional candidates for the demonstration.
CANDIDATES = {
    "A": {
        "name": "Candidate A",
        "party": "Unity Party"
    },
    "B": {
        "name": "Candidate B",
        "party": "Progress Party"
    },
    "C": {
        "name": "Candidate C",
        "party": "Development Party"
    }
}


def get_connection():
    """Connect to our SQLite database."""

    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row

    return connection


def initialize_database():
    """Create all necessary database tables."""

    with get_connection() as db:

        # Store registered user accounts.
        db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                email TEXT NOT NULL UNIQUE,
                password TEXT NOT NULL,
                has_voted INTEGER DEFAULT 0,
                created_at TEXT NOT NULL
            )
        """)

        # Store blockchain blocks.
        db.execute("""
            CREATE TABLE IF NOT EXISTS blocks (
                block_index INTEGER PRIMARY KEY,
                timestamp TEXT NOT NULL,
                transactions TEXT NOT NULL,
                previous_hash TEXT NOT NULL,
                block_hash TEXT NOT NULL
            )
        """)

        # Create the Genesis Block if the chain is empty.
        existing = db.execute(
            "SELECT COUNT(*) FROM blocks"
        ).fetchone()[0]

        if existing == 0:

            timestamp = datetime.now(timezone.utc).isoformat()

            transactions = []

            block_hash = calculate_hash(
                0,
                timestamp,
                transactions,
                "0"
            )

            db.execute("""
                INSERT INTO blocks
                VALUES (?, ?, ?, ?, ?)
            """, (
                0,
                timestamp,
                json.dumps(transactions),
                "0",
                block_hash
            ))


def register_user(username, email, password):
    """Register a new user with a securely hashed password."""

    password_hash = generate_password_hash(password)

    created_at = datetime.now(timezone.utc).isoformat()

    try:

        with get_connection() as db:

            db.execute("""
                INSERT INTO users
                (username, email, password, created_at)
                VALUES (?, ?, ?, ?)
            """, (
                username,
                email,
                password_hash,
                created_at
            ))

        return True, "Account created successfully!"

    except sqlite3.IntegrityError:

        return False, "Username or email already exists."


def authenticate_user(email, password):
    """Check login details against the stored password hash."""

    with get_connection() as db:

        user = db.execute("""
            SELECT * FROM users
            WHERE email = ?
        """, (email,)).fetchone()

    if user and check_password_hash(user["password"], password):

        return user

    return None


def get_user(user_id):
    """Find a registered user using their account ID."""

    with get_connection() as db:

        return db.execute("""
            SELECT id, username, email, has_voted
            FROM users
            WHERE id = ?
        """, (user_id,)).fetchone()


def cast_vote(user_id, candidate_id):
    """
    Record a vote in a new blockchain block.

    The voter account is marked as having voted.
    The account ID is NOT included in the public ballot.
    """

    if candidate_id not in CANDIDATES:
        return False, "Invalid candidate selected."

    try:

        with get_connection() as db:

            # Lock the database transaction while processing the vote.
            db.execute("BEGIN IMMEDIATE")

            user = db.execute("""
                SELECT * FROM users
                WHERE id = ?
            """, (user_id,)).fetchone()

            if not user:
                return False, "User account not found."

            if user["has_voted"]:
                return False, "You have already voted!"

            # Anonymous ballot: no username, email or user ID.
            transaction = {
                "candidate_id": candidate_id,
                "candidate_name": CANDIDATES[candidate_id]["name"],
                "party": CANDIDATES[candidate_id]["party"],
                "ballot": "anonymous"
            }

            # Get the most recent blockchain block.
            previous = db.execute("""
                SELECT * FROM blocks
                ORDER BY block_index DESC
                LIMIT 1
            """).fetchone()

            new_index = previous["block_index"] + 1

            timestamp = datetime.now(timezone.utc).isoformat()

            previous_hash = previous["block_hash"]

            transactions = [transaction]

            # Calculate the new block's hash.
            new_hash = calculate_hash(
                new_index,
                timestamp,
                transactions,
                previous_hash
            )

            # Save the new blockchain block.
            db.execute("""
                INSERT INTO blocks
                VALUES (?, ?, ?, ?, ?)
            """, (
                new_index,
                timestamp,
                json.dumps(transactions),
                previous_hash,
                new_hash
            ))

            # Mark this account as having voted.
            db.execute("""
                UPDATE users
                SET has_voted = 1
                WHERE id = ?
            """, (user_id,))

        return True, "Your vote has been recorded successfully!"

    except sqlite3.Error:
        return False, "A database error occurred. Please try again."


def get_all_blocks():
    """Retrieve every block for public monitoring."""

    with get_connection() as db:

        rows = db.execute("""
            SELECT * FROM blocks
            ORDER BY block_index ASC
        """).fetchall()

    blocks = []

    for row in rows:

        blocks.append({
            "block_index": row["block_index"],
            "timestamp": row["timestamp"],
            "transactions": json.loads(row["transactions"]),
            "previous_hash": row["previous_hash"],
            "block_hash": row["block_hash"]
        })

    return blocks


def get_election_results():
    """Calculate candidate totals from recorded blockchain votes."""

    results = {}

    for candidate_id, candidate in CANDIDATES.items():

        results[candidate_id] = {
            "name": candidate["name"],
            "party": candidate["party"],
            "votes": 0
        }

    total_votes = 0

    blocks = get_all_blocks()

    for block in blocks:

        for transaction in block["transactions"]:

            candidate_id = transaction.get("candidate_id")

            if candidate_id in results:

                results[candidate_id]["votes"] += 1
                total_votes += 1

    return {
        "total_votes": total_votes,
        "results": list(results.values()),
        "block_count": len(blocks)
    }


def get_recent_transactions(limit=10):
    """Return recent anonymous voting transactions."""

    blocks = get_all_blocks()

    transactions = []

    for block in reversed(blocks):

        for transaction in reversed(block["transactions"]):

            transactions.append({
                "block_index": block["block_index"],
                "timestamp": block["timestamp"],
                "candidate_name": transaction["candidate_name"],
                "party": transaction["party"],
                "transaction_hash": block["block_hash"][:20]
            })

            if len(transactions) >= limit:
                return transactions

    return transactions

