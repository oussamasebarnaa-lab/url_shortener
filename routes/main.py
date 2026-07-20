"""
Main web (browser-facing) routes: home page / shortening form, redirect
handler, dashboard, edit/delete, analytics, search, and simple auth.
"""

from __future__ import annotations

import logging
from datetime import datetime
from functools import wraps

from flask import (
    Blueprint,
    current_app,
    flash,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from database import db
from database.models import ClickEvent, URL, User
from utils.helpers import is_valid_alias, is_valid_url, parse_expiration, sanitize_text
from utils.qr import generate_qr_code
from utils.shortener import generate_unique_short_code

logger = logging.getLogger(__name__)

main_bp = Blueprint("main", __name__)


def login_required(view_func):
    """Decorator that redirects anonymous visitors to the login page."""

    @wraps(view_func)
    def wrapped(*args, **kwargs):
        if not session.get("user_id"):
            flash("Please log in to continue.", "warning")
            return redirect(url_for("main.login", next=request.path))
        return view_func(*args, **kwargs)

    return wrapped


def _current_user() -> User | None:
    user_id = session.get("user_id")
    if not user_id:
        return None
    return User.query.get(user_id)


def _code_exists(code: str) -> bool:
    return db.session.query(
        URL.query.filter((URL.short_code == code) | (URL.custom_alias == code)).exists()
    ).scalar()


@main_bp.route("/", methods=["GET", "POST"])
def index():
    """Home page: URL shortening form."""
    if request.method == "POST":
        original_url = sanitize_text(request.form.get("original_url", ""), 2048)
        custom_alias = sanitize_text(request.form.get("custom_alias", ""), 64)
        expiration_option = request.form.get("expiration_option", "never")
        custom_date = request.form.get("custom_date")

        if not is_valid_url(original_url):
            flash("Please enter a valid http:// or https:// URL.", "danger")
            return render_template("index.html"), 400

        if custom_alias:
            if not is_valid_alias(custom_alias):
                flash(
                    "Alias must be 3-32 characters: letters, numbers, - or _, "
                    "and not a reserved word.",
                    "danger",
                )
                return render_template("index.html"), 400
            if _code_exists(custom_alias):
                flash("That alias is already taken. Please choose another.", "danger")
                return render_template("index.html"), 400

        try:
            expiration_date = parse_expiration(expiration_option, custom_date)
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("index.html"), 400

        short_code = generate_unique_short_code(
            _code_exists,
            current_app.config["SHORT_CODE_MIN_LENGTH"],
            current_app.config["SHORT_CODE_MAX_LENGTH"],
        )

        link = URL(
            original_url=original_url,
            short_code=short_code,
            custom_alias=custom_alias or None,
            expiration_date=expiration_date,
            owner_id=session.get("user_id"),
        )
        db.session.add(link)
        db.session.commit()

        short_full_url = link.short_url(current_app.config["BASE_URL"])
        try:
            qr_filename = generate_qr_code(
                short_full_url, link.code(), current_app.config["QR_CODE_FOLDER"]
            )
            link.qr_code_path = qr_filename
            db.session.commit()
        except Exception:  # pragma: no cover - QR generation is best-effort
            logger.exception("Failed to generate QR code for %s", link.code())

        flash("Your short link is ready!", "success")
        return render_template("index.html", new_link=link, short_full_url=short_full_url)

    return render_template("index.html")


@main_bp.route("/<code>")
def redirect_short_url(code: str):
    """Look up a short code / alias and redirect to the original URL."""
    link = URL.query.filter(
        (URL.short_code == code) | (URL.custom_alias == code)
    ).first()

    if link is None:
        return render_template("404.html", message="Short link not found."), 404

    if not link.active:
        return render_template("expired.html", link=link), 410

    if link.is_expired():
        return render_template("expired.html", link=link), 410

    link.click_count += 1
    link.last_accessed = datetime.utcnow()
    db.session.add(
        ClickEvent(
            url_id=link.id,
            referrer=request.referrer,
            user_agent=request.user_agent.string if request.user_agent else None,
        )
    )
    db.session.commit()

    return redirect(link.original_url, code=302)


@main_bp.route("/dashboard")
def dashboard():
    """List all links (the current user's links if logged in, else all)."""
    query = request.args.get("q", "").strip()
    user = _current_user()

    links_query = URL.query
    if user:
        links_query = links_query.filter_by(owner_id=user.id)

    if query:
        like = f"%{query}%"
        links_query = links_query.filter(
            (URL.original_url.ilike(like))
            | (URL.short_code.ilike(like))
            | (URL.custom_alias.ilike(like))
        )

    links = links_query.order_by(URL.created_at.desc()).all()
    return render_template(
        "dashboard.html", links=links, query=query, base_url=current_app.config["BASE_URL"]
    )


@main_bp.route("/edit/<int:link_id>", methods=["GET", "POST"])
def edit(link_id: int):
    """Edit an existing link's URL, alias, or expiration."""
    link = URL.query.get_or_404(link_id)

    if request.method == "POST":
        original_url = sanitize_text(request.form.get("original_url", ""), 2048)
        custom_alias = sanitize_text(request.form.get("custom_alias", ""), 64)
        expiration_option = request.form.get("expiration_option", "never")
        custom_date = request.form.get("custom_date")

        if not is_valid_url(original_url):
            flash("Please enter a valid http:// or https:// URL.", "danger")
            return render_template("edit.html", link=link), 400

        if custom_alias and custom_alias != link.custom_alias:
            if not is_valid_alias(custom_alias):
                flash("Invalid alias format.", "danger")
                return render_template("edit.html", link=link), 400
            if _code_exists(custom_alias):
                flash("That alias is already taken.", "danger")
                return render_template("edit.html", link=link), 400

        try:
            link.expiration_date = parse_expiration(expiration_option, custom_date)
        except ValueError as exc:
            flash(str(exc), "danger")
            return render_template("edit.html", link=link), 400

        link.original_url = original_url
        link.custom_alias = custom_alias or None
        db.session.commit()

        flash("Link updated successfully.", "success")
        return redirect(url_for("main.dashboard"))

    return render_template("edit.html", link=link)


@main_bp.route("/delete/<int:link_id>", methods=["POST"])
def delete(link_id: int):
    """Delete a link permanently."""
    link = URL.query.get_or_404(link_id)
    db.session.delete(link)
    db.session.commit()
    flash("Link deleted.", "info")
    return redirect(url_for("main.dashboard"))


@main_bp.route("/toggle/<int:link_id>", methods=["POST"])
def toggle_active(link_id: int):
    """Toggle a link between active and disabled."""
    link = URL.query.get_or_404(link_id)
    link.active = not link.active
    db.session.commit()
    flash("Link status updated.", "info")
    return redirect(url_for("main.dashboard"))


@main_bp.route("/analytics")
def analytics():
    """Show aggregate analytics: totals, most popular, recent, click history."""
    user = _current_user()
    links_query = URL.query
    if user:
        links_query = links_query.filter_by(owner_id=user.id)

    all_links = links_query.all()
    total_links = len(all_links)
    total_clicks = sum(link.click_count for link in all_links)

    most_popular = sorted(all_links, key=lambda l: l.click_count, reverse=True)[:5]
    recent = sorted(all_links, key=lambda l: l.created_at, reverse=True)[:5]

    link_ids = [link.id for link in all_links]
    click_events = (
        ClickEvent.query.filter(ClickEvent.url_id.in_(link_ids)).all() if link_ids else []
    )

    click_history: dict[str, int] = {}
    for event in click_events:
        day = event.timestamp.strftime("%Y-%m-%d")
        click_history[day] = click_history.get(day, 0) + 1
    sorted_history = dict(sorted(click_history.items()))

    return render_template(
        "analytics.html",
        total_links=total_links,
        total_clicks=total_clicks,
        most_popular=most_popular,
        recent=recent,
        click_history=sorted_history,
        base_url=current_app.config["BASE_URL"],
    )


@main_bp.route("/register", methods=["GET", "POST"])
def register():
    """Register a new user account."""
    if request.method == "POST":
        username = sanitize_text(request.form.get("username", ""), 80)
        email = sanitize_text(request.form.get("email", ""), 120)
        password = request.form.get("password", "")

        if not username or not email or len(password) < 6:
            flash("Username, email, and a password (6+ chars) are required.", "danger")
            return render_template("register.html"), 400

        if User.query.filter((User.username == username) | (User.email == email)).first():
            flash("Username or email already registered.", "danger")
            return render_template("register.html"), 400

        user = User(username=username, email=email)
        user.set_password(password)
        db.session.add(user)
        db.session.commit()

        flash("Account created. Please log in.", "success")
        return redirect(url_for("main.login"))

    return render_template("register.html")


@main_bp.route("/login", methods=["GET", "POST"])
def login():
    """Log a user in via username/password."""
    if request.method == "POST":
        username = sanitize_text(request.form.get("username", ""), 80)
        password = request.form.get("password", "")

        user = User.query.filter_by(username=username).first()
        if user is None or not user.check_password(password):
            flash("Invalid username or password.", "danger")
            return render_template("login.html"), 401

        session["user_id"] = user.id
        session["username"] = user.username
        flash(f"Welcome back, {user.username}!", "success")
        next_url = request.args.get("next") or url_for("main.dashboard")
        return redirect(next_url)

    return render_template("login.html")


@main_bp.route("/logout")
def logout():
    """Log the current user out."""
    session.clear()
    flash("You have been logged out.", "info")
    return redirect(url_for("main.index"))


@main_bp.route("/toggle-theme", methods=["POST"])
def toggle_theme():
    """No-op server route; theme is persisted client-side via localStorage.

    Kept as a lightweight endpoint in case server-side persistence is
    desired in the future (e.g. storing preference on the User model).
    """
    return ("", 204)
