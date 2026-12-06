from __future__ import annotations

import json
import secrets
from datetime import date
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import urlopen

from flask import (
    Flask, Response, abort, current_app, flash, g, has_request_context, jsonify, redirect,
    render_template, request, session, url_for,
)

import ui_helpers as ui
from config import Config, load_or_create_secret_key
from moodtracker.models import Mood, MoodEntry, MoodTrackerError, MusicFactory, User
from moodtracker.models.music import SpotifyMusic
from moodtracker.repositories import SQLiteMoodRepository, SQLiteUserRepository
from moodtracker.services import (
    AuthService, Badge, BadgeBook, BadgeWatcher, MonthlyBadge, MoodTrackerService,
)

PUBLIC_ENDPOINTS = {"login", "register", "static"}


def create_app(test_config: dict | None = None) -> Flask:
    app = Flask(__name__)
    app.config.from_object(Config)
    if test_config:
        app.config.update(test_config)
    db = app.config["DATABASE"]
    if not app.config.get("SECRET_KEY"):
        app.config["SECRET_KEY"] = load_or_create_secret_key(Path(db).parent / "secret_key")

    book = BadgeBook.default()

    # Factory: one service per logged-in person, with the badge observer attached.
    def service_for(user_id: int | None) -> MoodTrackerService:
        svc = MoodTrackerService(SQLiteMoodRepository(db, user_id))
        svc.subscribe(BadgeWatcher(book, _flash_new_badges))
        return svc

    app.extensions["auth_service"] = AuthService(SQLiteUserRepository(db))
    app.extensions["service_for"] = service_for
    app.extensions["badge_book"] = book

    register_template_helpers(app)
    register_auth(app)
    register_routes(app)
    return app


def auth() -> AuthService:
    return current_app.extensions["auth_service"]


def service() -> MoodTrackerService:
    if "mood_service" not in g:
        g.mood_service = current_app.extensions["service_for"](g.user.user_id)
    return g.mood_service


def badge_book() -> BadgeBook:
    return current_app.extensions["badge_book"]


def _flash_new_badges(badges: list[Badge]) -> None:
    if not has_request_context():
        return
    for badge in badges:
        flash(badge.key, "badge")


def register_template_helpers(app: Flask) -> None:
    app.add_template_filter(ui.thai_date, "thaidate")
    app.add_template_filter(ui.signed, "signed")
    app.add_template_filter(ui.month_name, "month_name")

    @app.context_processor
    def inject_globals():
        return {
            "MOODS": list(Mood),
            "MOOD_COLORS": {m.name: m.color for m in Mood},
            "MOBILE_ORDER": ui.MOBILE_ORDER,
            "MAX_JOURNAL": MoodEntry.MAX_JOURNAL_LENGTH,
            "MAX_MUSIC": MoodEntry.MAX_MUSIC,
            "today": service().today() if g.get("user") else date.today(),
            "current_user": g.get("user"),
            "csrf_token": csrf_token,
            "sticker_popup": sticker_popup,
        }


def sticker_popup(key: str) -> dict | None:
    badge = badge_book().find(key)
    if badge is None:
        return None
    mood = None
    if isinstance(badge, MonthlyBadge) and g.get("user"):
        mood = badge.top_mood(service().get_overall_statistics())
    return {"badge": badge, "mood": mood}


def csrf_token() -> str:
    if "csrf_token" not in session:
        session["csrf_token"] = secrets.token_urlsafe(32)
    return session["csrf_token"]


def _safe_next(default_endpoint: str = "today_page") -> str:
    target = request.values.get("next", "")
    if target.startswith("/") and not target.startswith("//") and "\\" not in target:
        return target
    return url_for(default_endpoint)


def _start_session(user: User) -> None:
    session.clear()
    session["user_id"] = user.user_id


def register_auth(app: Flask) -> None:
    @app.before_request
    def check_csrf():
        if request.method == "POST" and app.config["CSRF_ENABLED"]:
            sent = request.form.get("csrf_token", "")
            expected = session.get("csrf_token", "")
            if not expected or not secrets.compare_digest(sent, expected):
                abort(400)

    @app.before_request
    def require_login():
        user_id = session.get("user_id")
        g.user = auth().get(user_id)
        if user_id is not None and g.user is None:
            session.clear()
        if g.user is None and request.endpoint not in PUBLIC_ENDPOINTS and request.endpoint is not None:
            if request.path.startswith("/api/"):
                return jsonify({"error": "กรุณาเข้าสู่ระบบก่อนนะ"}), 401
            target = request.full_path if request.query_string else request.path
            return redirect(url_for("login", next=target))
        return None

    def _auth_page(mode: str, email: str = "", errors: dict | None = None):
        return render_template("auth.html", active="auth", mode=mode, email=email,
                               errors=errors or {}, next=request.values.get("next", "")), \
            (400 if errors else 200)

    @app.route("/login", methods=["GET", "POST"])
    def login():
        if g.user:
            return redirect(_safe_next())
        if request.method == "GET":
            return _auth_page("login")
        email = request.form.get("email", "")
        try:
            user = auth().login(email, request.form.get("password", ""))
        except MoodTrackerError as exc:
            return _auth_page("login", email, _form_errors(exc))
        _start_session(user)
        return redirect(_safe_next())

    @app.route("/register", methods=["GET", "POST"])
    def register():
        if g.user:
            return redirect(_safe_next())
        if request.method == "GET":
            return _auth_page("register")
        email = request.form.get("email", "")
        try:
            user = auth().register(email, request.form.get("password", ""))
        except MoodTrackerError as exc:
            return _auth_page("register", email, _form_errors(exc))
        _start_session(user)
        flash("สมัครสมาชิกแล้ว")
        return redirect(_safe_next())

    @app.post("/logout")
    def logout():
        session.clear()
        flash("ออกจากระบบแล้ว")
        return redirect(url_for("login"))


def _parse_date(value: str) -> date:
    try:
        return date.fromisoformat(value)
    except ValueError:
        abort(404)


def _year_month(today: date) -> tuple[int, int]:
    try:
        if "ym" in request.args:
            year, month = (int(x) for x in request.args["ym"].split("-", 1))
        else:
            year = int(request.args.get("year", today.year))
            month = int(request.args.get("month", today.month))
        if 1 <= month <= 12 and 1900 <= year <= 2999:
            return year, month
    except ValueError:
        pass
    return today.year, today.month


def _month_args_valid(year: int, month: int) -> bool:
    if "ym" in request.args:
        return request.args["ym"] in (f"{year}-{month}", f"{year}-{month:02d}")
    raw_year, raw_month = request.args.get("year"), request.args.get("month")
    return (raw_year is None or raw_year == str(year)) and (raw_month is None or raw_month.lstrip("0") == str(month))


def _message_page(code: int, variant: str, title: str, message: str):
    return render_template("message.html", active="", variant=variant, title=title, message=message), code


def _form_input() -> dict:
    return {
        "mood": request.form.get("mood", ""),
        "journal": request.form.get("journal", ""),
        "music_urls": request.form.getlist("music_url"),
        "music_titles": request.form.getlist("music_title"),
    }


def _form_from_entry(entry: MoodEntry | None) -> dict:
    if entry is None:
        return {"mood": "", "journal": "", "music_urls": [], "music_titles": []}
    return {
        "mood": entry.mood.name,
        "journal": entry.journal,
        "music_urls": [m.url for m in entry.music_list],
        "music_titles": [m.title or "" for m in entry.music_list],
    }


def _sidebar_context() -> dict:
    svc = service()
    entries = svc.all_entries()
    return {"streak": svc.current_streak(), "recent": svc.recent_days(7),
            "stickers": badge_book().board(entries),
            "monthly": badge_book().monthly(entries, svc.today())}


def register_routes(app: Flask) -> None:
    @app.get("/")
    def today_page():
        svc = service()
        entry = svc.get_entry(svc.today())
        return render_template(
            "today.html", active="today", entry=entry, form=_form_from_entry(entry),
            greeting=ui.greeting(), errors={}, **_sidebar_context(),
        )

    @app.post("/entry")
    def record_entry():
        svc = service()
        form = _form_input()
        try:
            entry = svc.record_today(form["mood"], form["journal"], form["music_urls"], form["music_titles"])
        except MoodTrackerError as exc:
            return render_template(
                "today.html", active="today", entry=None, form=form, greeting=ui.greeting(),
                errors=_form_errors(exc), **_sidebar_context(),
            ), 400
        flash("บันทึกแล้ว")
        return redirect(url_for("entry_detail", day=entry.entry_date.isoformat()))

    @app.route("/entry/<day>", methods=["GET", "POST"])
    def entry_detail(day: str):
        svc = service()
        d = _parse_date(day)
        entry = svc.get_entry(d)
        if entry is None:
            if request.method == "POST":
                abort(404)
            if d <= svc.today():
                return redirect(url_for("edit_entry", day=day))
            abort(404)
        form = {"music_urls": [], "music_titles": []}
        errors = {}
        if request.method == "POST":
            form = _form_input()
            existing = _form_from_entry(entry)
            if not any(url.strip() for url in form["music_urls"]):
                errors = {"music_url-0": "กรอกลิงก์เพลงก่อนบันทึก"}
            else:
                try:
                    svc.update_entry(
                        d, entry.mood, entry.journal,
                        existing["music_urls"] + form["music_urls"],
                        existing["music_titles"] + form["music_titles"],
                    )
                except MoodTrackerError as exc:
                    errors = _form_errors(exc)
                    if exc.field_key.startswith("music_url-"):
                        index = int(exc.field_key.rsplit("-", 1)[1]) - len(entry.music_list)
                        errors = {f"music_url-{index}": exc.message_th}
                else:
                    flash("บันทึกเพลงแล้ว")
                    return redirect(url_for("entry_detail", day=day), code=303)
        prev_entry, next_entry = svc.adjacent_entries(d)
        return render_template(
            "entry_detail.html", active="calendar", entry=entry,
            prev_entry=prev_entry, next_entry=next_entry,
            confirm_delete=request.args.get("confirm_delete") == "1",
            form=form, errors=errors,
        ), (400 if errors else 200)

    @app.route("/entry/<day>/edit", methods=["GET", "POST"])
    def edit_entry(day: str):
        svc = service()
        d = _parse_date(day)
        if d > svc.today():
            return render_template("message.html", active="calendar", variant="future", title="ยังเขียนล่วงหน้าไม่ได้",
                                   message="หน้านี้ยังมาไม่ถึง ไว้ถึงวันนั้นค่อยกลับมาเขียนนะ"), 400
        entry = svc.get_entry(d)
        errors: dict[str, str] = {}
        if request.method == "POST":
            form = _form_input()
            try:
                saved = svc.update_entry(d, form["mood"], form["journal"], form["music_urls"], form["music_titles"])
            except MoodTrackerError as exc:
                errors = _form_errors(exc)
            else:
                flash("บันทึกแล้ว")
                return redirect(url_for("entry_detail", day=saved.entry_date.isoformat()))
        else:
            form = _form_from_entry(entry)
        return render_template("entry_form.html", active="calendar", day=d, entry=entry,
                               form=form, errors=errors), (400 if errors else 200)

    @app.post("/entry/<day>/delete")
    def delete_entry(day: str):
        d = _parse_date(day)
        if service().delete_entry(d):
            flash("ลบหน้านี้แล้ว")
        return redirect(url_for("calendar_page", year=d.year, month=d.month))

    @app.get("/calendar")
    def calendar_page():
        svc = service()
        today = svc.today()
        year, month = _year_month(today)
        if (year, month) > (today.year, today.month) or not _month_args_valid(year, month):
            return redirect(url_for("calendar_page"))
        cal = svc.get_calendar(year, month)
        stats = svc.get_statistics(year, month)
        selected = _pick_selected(cal, stats, today)
        return render_template(
            "calendar.html", active="calendar", cal=cal, stats=stats,
            selected_date=selected, selected_entry=svc.get_entry(selected) if selected else None,
            prev_ym=cal.previous_month(), next_ym=cal.next_month(),
            is_current=(year, month) == (today.year, today.month),
        )

    @app.get("/stats")
    def stats_page():
        svc = service()
        year, month = _year_month(svc.today())
        stats = svc.get_statistics(year, month)
        cal = svc.get_calendar(year, month)
        by_day = {e.entry_date.day: e for e in stats.entries}
        daily = [
            {"day": day, "valence": by_day[day].mood.valence if day in by_day else None,
             "mood": by_day[day].mood.name if day in by_day else None}
            for day in range(1, cal.days_in_month() + 1)
        ]
        top = stats.most_frequent_mood()
        first_five = [{"day": day, "entry": by_day.get(day)} for day in range(1, 6)]
        return render_template(
            "stats.html", active="stats", stats=stats, cal=cal, top=top,
            first_five=first_five,
            chart_data={"daily": daily,
                        "colors": {m.name: m.color for m in Mood},
                        "labels": {m.name: m.label_th for m in Mood}},
            month_options=_month_options(svc.today()),
            prev_ym=cal.previous_month(), next_ym=cal.next_month(),
        )

    @app.get("/profile")
    def profile_page():
        svc = service()
        stats = svc.get_overall_statistics()
        top = stats.most_frequent_mood()
        return render_template(
            "profile.html", active="profile", stats=stats, top=top,
            top_count=stats.distribution().get(top, 0) if top else 0,
            sticker_count=len(badge_book().earned(stats.entries)),
        )

    @app.get("/about")
    def about_page():
        return render_template("about.html", active="about", blurbs=ui.MOOD_BLURBS)

    @app.get("/export.csv")
    def export_csv():
        body = "﻿" + service().export_csv()
        return Response(body, mimetype="text/csv",
                        headers={"Content-Disposition": "attachment; filename=mood_entries.csv"})

    @app.get("/api/spotify-metadata")
    def spotify_metadata():
        url = request.args.get("url", "")
        try:
            music = SpotifyMusic(url)
        except ValueError:
            return jsonify({}), 400
        query = urlencode({"url": music.canonical_url})
        try:
            with urlopen(f"https://open.spotify.com/oembed?{query}", timeout=2) as response:
                metadata = json.loads(response.read(65536))
        except (OSError, ValueError):
            return jsonify({}), 502
        if not isinstance(metadata, dict):
            return jsonify({}), 502
        return jsonify(title=metadata.get("title"), thumbnail_url=metadata.get("thumbnail_url"))

    @app.get("/api/preview-music")
    def preview_music():
        url = request.args.get("url", "")
        try:
            music = MusicFactory.create(url)
        except MoodTrackerError as exc:
            return jsonify({"error": exc.message_th, "field": exc.field}), 400
        return jsonify({"platform": music.platform_name, "embed_html": music.get_embed_html(),
                        "display": music.get_display_link()})

    @app.errorhandler(400)
    def bad_request(_err):
        return _message_page(400, "expired", "หน้านี้เปิดค้างไว้นานเกินไป", "ลองกลับไปแล้วทำใหม่อีกครั้งนะ")

    @app.errorhandler(404)
    @app.errorhandler(405)
    def not_found(err):
        return _message_page(getattr(err, "code", 404), "missing", "หน้านี้ไม่มีในสมุด",
                             "ลิงก์อาจพิมพ์ผิด หรือหน้านี้ถูกลบไปแล้ว")

    @app.errorhandler(500)
    def server_error(_err):
        return _message_page(500, "broken", "มีบางอย่างผิดพลาด", "ลองใหม่อีกครั้งในอีกสักครู่")


# Polymorphism: works for any MoodTrackerError subclass.
def _form_errors(exc: MoodTrackerError) -> dict[str, str]:
    return {exc.field_key: exc.message_th}


def _pick_selected(cal, stats, today: date) -> date | None:
    raw = request.args.get("selected")
    if raw:
        try:
            d = date.fromisoformat(raw)
            if (d.year, d.month) == (cal.year, cal.month) and d <= today:
                return d
        except ValueError:
            pass
    if (today.year, today.month) == (cal.year, cal.month):
        return today
    return stats.entries[-1].entry_date if stats.entries else None


def _month_options(today: date, count: int = 12) -> list[tuple[int, int]]:
    options = []
    y, m = today.year, today.month
    for _ in range(count):
        options.append((y, m))
        y, m = (y - 1, 12) if m == 1 else (y, m - 1)
    return options


if __name__ == "__main__":
    create_app().run(debug=True)
