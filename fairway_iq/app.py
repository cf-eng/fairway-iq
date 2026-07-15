import os
import secrets
from datetime import datetime, date
from pathlib import Path
from statistics import mean

from flask import (
    Flask, render_template, redirect, url_for, request,
    flash, abort, jsonify
)
from flask_login import (
    LoginManager, UserMixin, login_user, logout_user,
    login_required, current_user
)
from flask_sqlalchemy import SQLAlchemy
from sqlalchemy import func
from werkzeug.security import generate_password_hash, check_password_hash
from werkzeug.utils import secure_filename

BASE_DIR = Path(__file__).resolve().parent
UPLOAD_FOLDER = BASE_DIR / "static" / "uploads"
UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)

app = Flask(__name__)
app.config["SECRET_KEY"] = os.environ.get("SECRET_KEY", "dev-" + secrets.token_hex(16))
database_url = os.environ.get("DATABASE_URL", f"sqlite:///{BASE_DIR / 'fairway_iq.db'}")
if database_url.startswith("postgres://"):
    database_url = database_url.replace("postgres://", "postgresql://", 1)
app.config["SQLALCHEMY_DATABASE_URI"] = database_url
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False
app.config["MAX_CONTENT_LENGTH"] = 80 * 1024 * 1024
app.config["UPLOAD_FOLDER"] = str(UPLOAD_FOLDER)

db = SQLAlchemy(app)
login_manager = LoginManager(app)
login_manager.login_view = "login"
login_manager.login_message_category = "info"

ALLOWED_VIDEO_EXTENSIONS = {"mp4", "mov", "m4v", "webm"}
CLUBS = [
    "Driver", "3 Wood", "5 Wood", "Hybrid", "3 Iron", "4 Iron",
    "5 Iron", "6 Iron", "7 Iron", "8 Iron", "9 Iron",
    "Pitching Wedge", "Gap Wedge", "Sand Wedge", "Lob Wedge", "Putter"
]


class User(UserMixin, db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(80), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(255), nullable=False)
    handicap = db.Column(db.Float, default=18.0)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    rounds = db.relationship("Round", backref="user", lazy=True, cascade="all, delete-orphan")
    practices = db.relationship("Practice", backref="user", lazy=True, cascade="all, delete-orphan")
    clubs = db.relationship("ClubDistance", backref="user", lazy=True, cascade="all, delete-orphan")
    swings = db.relationship("Swing", backref="user", lazy=True, cascade="all, delete-orphan")


class Round(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    played_on = db.Column(db.Date, nullable=False, default=date.today)
    course = db.Column(db.String(140), nullable=False)
    score = db.Column(db.Integer, nullable=False)
    par = db.Column(db.Integer, nullable=False, default=72)
    fairways_hit = db.Column(db.Integer, default=0)
    fairways_total = db.Column(db.Integer, default=14)
    greens_hit = db.Column(db.Integer, default=0)
    putts = db.Column(db.Integer, default=36)
    penalties = db.Column(db.Integer, default=0)
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class Practice(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    practiced_on = db.Column(db.Date, nullable=False, default=date.today)
    focus = db.Column(db.String(80), nullable=False)
    duration = db.Column(db.Integer, nullable=False)
    balls_hit = db.Column(db.Integer, default=0)
    rating = db.Column(db.Integer, default=3)
    notes = db.Column(db.Text, default="")
    created_at = db.Column(db.DateTime, default=datetime.utcnow)


class ClubDistance(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    club = db.Column(db.String(60), nullable=False)
    carry = db.Column(db.Integer, nullable=False)
    total = db.Column(db.Integer, nullable=False)
    dispersion = db.Column(db.Integer, default=15)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    __table_args__ = (db.UniqueConstraint("user_id", "club", name="unique_user_club"),)


class Swing(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("user.id"), nullable=False, index=True)
    uploaded_on = db.Column(db.DateTime, default=datetime.utcnow)
    club = db.Column(db.String(60), nullable=False)
    view = db.Column(db.String(30), nullable=False)
    filename = db.Column(db.String(255), nullable=False)
    notes = db.Column(db.Text, default="")


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(User, int(user_id))


def percent(part, total):
    return round((part / total) * 100) if total else 0


def user_stats(user_id):
    rounds = Round.query.filter_by(user_id=user_id).order_by(Round.played_on.desc()).all()
    if not rounds:
        return {
            "round_count": 0, "avg_score": None, "best_score": None,
            "fairway_pct": 0, "gir_pct": 0, "avg_putts": None,
            "avg_penalties": None, "trend": [], "areas": {}
        }

    fairways_hit = sum(r.fairways_hit for r in rounds)
    fairways_total = sum(r.fairways_total for r in rounds)
    return {
        "round_count": len(rounds),
        "avg_score": round(mean(r.score for r in rounds), 1),
        "best_score": min(r.score for r in rounds),
        "fairway_pct": percent(fairways_hit, fairways_total),
        "gir_pct": percent(sum(r.greens_hit for r in rounds), 18 * len(rounds)),
        "avg_putts": round(mean(r.putts for r in rounds), 1),
        "avg_penalties": round(mean(r.penalties for r in rounds), 1),
        "trend": [
            {"label": r.played_on.strftime("%d %b"), "score": r.score}
            for r in reversed(rounds[:8])
        ],
        "areas": {}
    }


def coach_recommendations(stats):
    if not stats["round_count"]:
        return [
            {
                "title": "Create your baseline",
                "text": "Log your first round so Fairway IQ can identify where you lose strokes.",
                "drill": "Play 9 or 18 holes and record fairways, greens, putts and penalties.",
                "priority": "Start here"
            },
            {
                "title": "Map your distances",
                "text": "Add carry distances for at least five clubs to improve club selection.",
                "drill": "Hit 10 solid shots with each club and record the median carry.",
                "priority": "Foundation"
            }
        ]

    items = []
    if stats["fairway_pct"] < 45:
        items.append({
            "title": "Tighten driver dispersion",
            "text": f"Your fairway rate is {stats['fairway_pct']}%. A more reliable start line should reduce recovery shots.",
            "drill": "Hit 20 drives through a 25-yard imaginary fairway. Use a smooth 80% swing.",
            "priority": "High"
        })
    if stats["gir_pct"] < 35:
        items.append({
            "title": "Improve approach contact",
            "text": f"You are hitting {stats['gir_pct']}% of greens. Centre contact and distance control offer the biggest scoring gain.",
            "drill": "Hit three-ball ladders to 100, 120 and 140 yards. Score one point for each green-sized target.",
            "priority": "High"
        })
    if stats["avg_putts"] and stats["avg_putts"] > 34:
        items.append({
            "title": "Reduce three-putts",
            "text": f"You average {stats['avg_putts']} putts. Better pace control can quickly save strokes.",
            "drill": "Do a 20–30–40 foot ladder. Finish every ball inside a three-foot circle.",
            "priority": "High"
        })
    if stats["avg_penalties"] and stats["avg_penalties"] > 1:
        items.append({
            "title": "Protect the scorecard",
            "text": f"You average {stats['avg_penalties']} penalty shots. Smarter targets may save more than swing changes.",
            "drill": "Before each tee shot, name the safe miss and choose the club that keeps trouble out of play.",
            "priority": "Medium"
        })
    if len(items) < 3:
        items.append({
            "title": "Build scoring confidence",
            "text": "Your core numbers are moving in the right direction. Add pressure practice around the green.",
            "drill": "Play an up-and-down challenge from nine locations. Target at least four successful saves.",
            "priority": "Progress"
        })
    return items[:3]


@app.context_processor
def inject_globals():
    return {"current_year": datetime.now().year}


@app.route("/")
def index():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    return render_template("landing.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        try:
            handicap = float(request.form.get("handicap", 18))
        except ValueError:
            handicap = 18.0

        if len(name) < 2 or "@" not in email or len(password) < 8:
            flash("Use a valid name and email, and a password of at least 8 characters.", "danger")
            return render_template("register.html")
        if User.query.filter_by(email=email).first():
            flash("An account already exists for that email.", "warning")
            return render_template("login.html")

        user = User(
            name=name, email=email, handicap=handicap,
            password_hash=generate_password_hash(password)
        )
        db.session.add(user)
        db.session.commit()
        login_user(user)
        flash("Welcome to Fairway IQ — your golf baseline starts today.", "success")
        return redirect(url_for("dashboard"))
    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("dashboard"))
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        user = User.query.filter_by(email=email).first()
        if user and check_password_hash(user.password_hash, password):
            login_user(user, remember=bool(request.form.get("remember")))
            return redirect(request.args.get("next") or url_for("dashboard"))
        flash("Incorrect email or password.", "danger")
    return render_template("login.html")


@app.route("/logout")
@login_required
def logout():
    logout_user()
    return redirect(url_for("index"))


@app.route("/dashboard")
@login_required
def dashboard():
    stats = user_stats(current_user.id)
    rounds = Round.query.filter_by(user_id=current_user.id).order_by(Round.played_on.desc()).limit(5).all()
    practices = Practice.query.filter_by(user_id=current_user.id).order_by(Practice.practiced_on.desc()).limit(4).all()
    recommendations = coach_recommendations(stats)
    return render_template(
        "dashboard.html", stats=stats, rounds=rounds,
        practices=practices, recommendations=recommendations
    )


@app.route("/rounds")
@login_required
def rounds():
    data = Round.query.filter_by(user_id=current_user.id).order_by(Round.played_on.desc()).all()
    return render_template("rounds.html", rounds=data, stats=user_stats(current_user.id))


@app.route("/rounds/add", methods=["GET", "POST"])
@login_required
def add_round():
    if request.method == "POST":
        try:
            item = Round(
                user_id=current_user.id,
                played_on=datetime.strptime(request.form["played_on"], "%Y-%m-%d").date(),
                course=request.form["course"].strip(),
                score=int(request.form["score"]),
                par=int(request.form.get("par", 72)),
                fairways_hit=int(request.form.get("fairways_hit", 0)),
                fairways_total=int(request.form.get("fairways_total", 14)),
                greens_hit=int(request.form.get("greens_hit", 0)),
                putts=int(request.form.get("putts", 36)),
                penalties=int(request.form.get("penalties", 0)),
                notes=request.form.get("notes", "").strip()
            )
            if not item.course or item.score < 40 or item.score > 200:
                raise ValueError
            db.session.add(item)
            db.session.commit()
            flash("Round added. Your coaching plan has been refreshed.", "success")
            return redirect(url_for("rounds"))
        except (ValueError, KeyError):
            flash("Please check the round details.", "danger")
    return render_template("round_form.html", today=date.today().isoformat())


@app.route("/rounds/<int:round_id>/delete", methods=["POST"])
@login_required
def delete_round(round_id):
    item = Round.query.filter_by(id=round_id, user_id=current_user.id).first_or_404()
    db.session.delete(item)
    db.session.commit()
    flash("Round deleted.", "info")
    return redirect(url_for("rounds"))


@app.route("/practice", methods=["GET", "POST"])
@login_required
def practice():
    if request.method == "POST":
        try:
            item = Practice(
                user_id=current_user.id,
                practiced_on=datetime.strptime(request.form["practiced_on"], "%Y-%m-%d").date(),
                focus=request.form["focus"],
                duration=int(request.form["duration"]),
                balls_hit=int(request.form.get("balls_hit", 0)),
                rating=max(1, min(5, int(request.form.get("rating", 3)))),
                notes=request.form.get("notes", "").strip()
            )
            db.session.add(item)
            db.session.commit()
            flash("Practice session saved.", "success")
            return redirect(url_for("practice"))
        except (ValueError, KeyError):
            flash("Please check the practice details.", "danger")

    sessions = Practice.query.filter_by(user_id=current_user.id).order_by(Practice.practiced_on.desc()).all()
    return render_template("practice.html", sessions=sessions, today=date.today().isoformat())


@app.route("/clubs", methods=["GET", "POST"])
@login_required
def clubs():
    if request.method == "POST":
        club_name = request.form.get("club")
        try:
            carry = int(request.form["carry"])
            total = int(request.form["total"])
            dispersion = int(request.form.get("dispersion", 15))
        except (ValueError, KeyError):
            flash("Distances must be valid numbers.", "danger")
            return redirect(url_for("clubs"))

        item = ClubDistance.query.filter_by(user_id=current_user.id, club=club_name).first()
        if item:
            item.carry, item.total, item.dispersion = carry, total, dispersion
        else:
            db.session.add(ClubDistance(
                user_id=current_user.id, club=club_name,
                carry=carry, total=total, dispersion=dispersion
            ))
        db.session.commit()
        flash(f"{club_name} distances updated.", "success")
        return redirect(url_for("clubs"))

    data = ClubDistance.query.filter_by(user_id=current_user.id).order_by(ClubDistance.carry.desc()).all()
    return render_template("clubs.html", clubs=data, club_names=CLUBS)


@app.route("/swings", methods=["GET", "POST"])
@login_required
def swings():
    if request.method == "POST":
        upload = request.files.get("video")
        club = request.form.get("club", "Driver")
        view = request.form.get("view", "Down the line")
        notes = request.form.get("notes", "").strip()

        if not upload or not upload.filename:
            flash("Choose a video to upload.", "danger")
            return redirect(url_for("swings"))

        ext = upload.filename.rsplit(".", 1)[-1].lower() if "." in upload.filename else ""
        if ext not in ALLOWED_VIDEO_EXTENSIONS:
            flash("Use MP4, MOV, M4V or WEBM video.", "danger")
            return redirect(url_for("swings"))

        safe_name = secure_filename(upload.filename)
        unique_name = f"{current_user.id}_{secrets.token_hex(8)}_{safe_name}"
        upload.save(UPLOAD_FOLDER / unique_name)
        db.session.add(Swing(
            user_id=current_user.id, club=club, view=view,
            filename=unique_name, notes=notes
        ))
        db.session.commit()
        flash("Swing uploaded to your library.", "success")
        return redirect(url_for("swings"))

    data = Swing.query.filter_by(user_id=current_user.id).order_by(Swing.uploaded_on.desc()).all()
    return render_template("swings.html", swings=data, club_names=CLUBS)


@app.route("/coach")
@login_required
def coach():
    stats = user_stats(current_user.id)
    recommendations = coach_recommendations(stats)
    return render_template("coach.html", stats=stats, recommendations=recommendations)


@app.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    if request.method == "POST":
        name = request.form.get("name", "").strip()
        try:
            handicap = float(request.form.get("handicap", current_user.handicap))
        except ValueError:
            flash("Enter a valid handicap.", "danger")
            return redirect(url_for("profile"))
        if len(name) < 2:
            flash("Enter your name.", "danger")
            return redirect(url_for("profile"))
        current_user.name = name
        current_user.handicap = handicap
        db.session.commit()
        flash("Profile updated.", "success")
        return redirect(url_for("profile"))
    return render_template("profile.html")


@app.route("/api/stats")
@login_required
def api_stats():
    return jsonify(user_stats(current_user.id))


@app.errorhandler(413)
def too_large(_):
    flash("That file is too large. The current limit is 80 MB.", "danger")
    return redirect(url_for("swings"))


@app.errorhandler(404)
def not_found(_):
    return render_template("404.html"), 404


with app.app_context():
    db.create_all()


if __name__ == "__main__":
    app.run(debug=True)
