
from flask import (
    Flask, render_template, request,
    redirect, url_for, session, flash
)

from functools import wraps
import os

from database import (
    initialize_database,
    register_user,
    authenticate_user,
    get_user,
    cast_vote,
    get_election_results,
    get_all_blocks,
    get_recent_transactions,
    CANDIDATES
)

from blockchain import verify_chain


# Create our Flask application.
app = Flask(__name__)

# Development secret. Set a strong SECRET_KEY environment variable
# before deploying the application publicly.
app.secret_key = os.environ.get(
    "SECRET_KEY",
    "votechain-development-secret-change-before-deployment"
)

app.config.update(
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax"
)


# Create database tables and the Genesis Block.
initialize_database()


def login_required(function):
    """Prevent visitors from accessing voter-only pages."""

    @wraps(function)
    def wrapper(*args, **kwargs):

        if "user_id" not in session:

            flash("Please log in to continue.", "error")

            return redirect(url_for("login"))

        return function(*args, **kwargs)

    return wrapper


@app.route("/")
def home():
    """Public landing page."""

    return render_template("index.html")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    """Create a new voter account."""

    if request.method == "POST":

        username = request.form.get("username", "").strip()

        email = request.form.get("email", "").strip().lower()

        password = request.form.get("password", "")

        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not username or not email or not password:

            flash("Please complete all fields.", "error")

            return redirect(url_for("signup"))

        if len(username) < 3:

            flash("Username must contain at least 3 characters.", "error")

            return redirect(url_for("signup"))

        if len(password) < 8:

            flash("Password must contain at least 8 characters.", "error")

            return redirect(url_for("signup"))

        if password != confirm_password:

            flash("Your passwords do not match.", "error")

            return redirect(url_for("signup"))

        success, message = register_user(
            username,
            email,
            password
        )

        if success:

            flash(message + " Please log in.", "success")

            return redirect(url_for("login"))

        flash(message, "error")

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    """Authenticate an existing voter."""

    if request.method == "POST":

        email = request.form.get("email", "").strip().lower()

        password = request.form.get("password", "")

        user = authenticate_user(email, password)

        if user:

            session.clear()

            session["user_id"] = user["id"]

            flash("Welcome back!", "success")

            return redirect(url_for("vote"))

        flash("Incorrect email or password.", "error")

    return render_template("login.html")


@app.route("/logout", methods=["POST"])
def logout():
    """End the current voter session."""

    session.clear()

    flash("You have logged out.", "success")

    return redirect(url_for("home"))


@app.route("/vote", methods=["GET", "POST"])
@login_required
def vote():
    """Display the ballot and record the selected candidate."""

    user = get_user(session["user_id"])

    if not user:

        session.clear()

        return redirect(url_for("login"))

    if request.method == "POST":

        candidate_id = request.form.get("candidate", "")

        success, message = cast_vote(
            session["user_id"],
            candidate_id
        )

        if success:

            flash(message, "success")

            return redirect(url_for("monitor"))

        flash(message, "error")

    return render_template(
        "vote.html",
        user=user,
        candidates=CANDIDATES
    )


@app.route("/monitor")
def monitor():
    """
    Public monitoring dashboard.
    No login is required.
    """

    results = get_election_results()

    blocks = get_all_blocks()

    valid, message = verify_chain(blocks)

    transactions = get_recent_transactions()

    return render_template(
        "monitor.html",
        data=results,
        blocks=blocks,
        transactions=transactions,
        valid=valid,
        message=message
    )


@app.route("/health")
def health():
    """Simple application health check."""

    return {
        "application": "VoteChain",
        "status": "running"
    }


if __name__ == "__main__":

    # Run locally for development and classroom demonstration.
    app.run(
        host="127.0.0.1",
        port=5000,
        debug=True
    )
