from flask import Flask, render_template, request, jsonify, session
from pathlib import Path
from threading import Lock
from werkzeug.utils import secure_filename
from twilio.rest import Client
import json
import os
import time

app = Flask(__name__)
app.secret_key = os.getenv("FLASK_SECRET_KEY", "promise-vote-secret-2026")
app.config["MAX_CONTENT_LENGTH"] = 2 * 1024 * 1024

SCHOOL_NAME = "Promise Senior Secondary School"
SCHOOL_MOTTO = "Knowledge, Integrity and Service"
SCHOOL_LOGO = "/static/promise-school-logo.svg"
ADMIN_CODE = os.getenv("PROMISE_VOTE_ADMIN_CODE", "PROMISE2026")
ADMIN_PHONE = os.getenv("ADMIN_PHONE", "+255658358232")
TWILIO_ACCOUNT_SID = os.getenv("TWILIO_ACCOUNT_SID")
TWILIO_AUTH_TOKEN = os.getenv("TWILIO_AUTH_TOKEN")
TWILIO_FROM_NUMBER = os.getenv("TWILIO_FROM_NUMBER")
UPLOAD_FOLDER = Path(__file__).parent / "static" / "uploads"
ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

POSITIONS = [
    {
        "key": "president",
        "title": "School President",
        "description": "Represents all students and leads the student council.",
        "candidates": [
            {"id": "esther_w", "name": "Esther Wanjiku Mwangi", "class_name": "Form 6 East", "manifesto": "Transparency, student unity, and stronger mentorship programs.", "combination": "PCM", "photo_url": "https://randomuser.me/api/portraits/women/44.jpg"},
            {"id": "brian_o", "name": "Brian Otieno Ouma", "class_name": "Form 6 West", "manifesto": "Better clubs, modern study spaces, and active student voice.", "combination": "PMCs", "photo_url": "https://randomuser.me/api/portraits/men/32.jpg"},
            {"id": "faith_m", "name": "Faith Mwende Mutiso", "class_name": "Form 6 North", "manifesto": "A safer, more inclusive, and academically focused school culture.", "combination": "PCB", "photo_url": "https://randomuser.me/api/portraits/women/63.jpg"},
        ],
    },
    {
        "key": "vice_president",
        "title": "Vice President",
        "description": "Supports the president and coordinates student programs.",
        "candidates": [
            {"id": "kevin_k", "name": "Kevin Kiptoo Cheruiyot", "class_name": "Form 6 Central", "manifesto": "Teamwork, discipline, and better student welfare coordination.", "combination": "PCM", "photo_url": "https://randomuser.me/api/portraits/men/45.jpg"},
            {"id": "lilian_a", "name": "Lilian Achieng Atieno", "class_name": "Form 6 South", "manifesto": "Clear communication between students, teachers, and administration.", "combination": "PMCs", "photo_url": "https://randomuser.me/api/portraits/women/21.jpg"},
        ],
    },
    {
        "key": "secretary",
        "title": "Secretary",
        "description": "Keeps records and shares announcements with learners.",
        "candidates": [
            {"id": "mark_t", "name": "Mark Thomas Mwakalinga", "class_name": "Form 5 Blue", "manifesto": "Timely notices, clear records, and reliable communication.", "combination": "PMCs", "photo_url": "https://randomuser.me/api/portraits/men/51.jpg"},
            {"id": "sarah_n", "name": "Sarah Naliaka Wekesa", "class_name": "Form 5 Gold", "manifesto": "Organized updates for every class and school event.", "combination": "PCB", "photo_url": "https://randomuser.me/api/portraits/women/50.jpg"},
        ],
    },
    {
        "key": "treasurer",
        "title": "Treasurer",
        "description": "Promotes accountability in student activities and projects.",
        "candidates": [
            {"id": "dan_k", "name": "Daniel Kimani Kariuki", "class_name": "Form 5 East", "manifesto": "Responsible budgeting and transparent event support.", "combination": "PCM", "photo_url": "https://randomuser.me/api/portraits/men/61.jpg"},
            {"id": "mercy_p", "name": "Mercy Pendo Mushi", "class_name": "Form 5 North", "manifesto": "Honest reporting, fairness, and smart use of student funds.", "combination": "PCB", "photo_url": "https://randomuser.me/api/portraits/women/68.jpg"},
        ],
    },
    {
        "key": "sports_games",
        "title": "Sports and Games Minister",
        "description": "Leads school sports, talent activities and inter-class games.",
        "candidates": [
            {"id": "joan_s", "name": "Joan Simiyu Nandwa", "class_name": "Form 4 Green", "manifesto": "More tournaments, modern equipment, and talent showcases.", "combination": "PMCs", "photo_url": "https://randomuser.me/api/portraits/women/75.jpg"},
            {"id": "peter_m", "name": "Peter Maina Njuguna", "class_name": "Form 4 Red", "manifesto": "Weekly games, stronger team spirit, and inclusive sports days.", "combination": "PCM", "photo_url": "https://randomuser.me/api/portraits/men/73.jpg"},
        ],
    },
    {
        "key": "discipline",
        "title": "Discipline Minister",
        "description": "Promotes respect, order and positive student behavior.",
        "candidates": [
            {"id": "ann_k", "name": "Ann Kendi Mutheu", "class_name": "Form 4 Blue", "manifesto": "Fair rules, respectful conduct, and positive peer leadership.", "combination": "PCB", "photo_url": "https://randomuser.me/api/portraits/women/41.jpg"},
            {"id": "joshua_l", "name": "Joshua Limo Kipruto", "class_name": "Form 4 Gold", "manifesto": "Better punctuality, calm conflict resolution, and accountability.", "combination": "PMCs", "photo_url": "https://randomuser.me/api/portraits/men/28.jpg"},
        ],
    },
    {
        "key": "academic_ministry",
        "title": "Academic Minister",
        "description": "Supports study programs, revision groups and academic excellence.",
        "candidates": [
            {"id": "grace_n", "name": "Grace Njeri Wambui", "class_name": "Form 6 South", "manifesto": "Peer tutoring, revision clinics, and stronger exam readiness.", "combination": "PCB", "photo_url": "https://randomuser.me/api/portraits/women/57.jpg"},
            {"id": "samuel_r", "name": "Samuel Rotich Bett", "class_name": "Form 6 West", "manifesto": "Motivation, performance tracking, and support for every learner.", "combination": "PCM", "photo_url": "https://randomuser.me/api/portraits/men/64.jpg"},
        ],
    },
]

DATA_FILE = Path(__file__).parent / "data" / "votes.json"
storage_lock = Lock()


def build_empty_results():
    return {
        position["key"]: {candidate["id"]: 0 for candidate in position["candidates"]}
        for position in POSITIONS
    }


def ensure_storage():
    DATA_FILE.parent.mkdir(parents=True, exist_ok=True)
    UPLOAD_FOLDER.mkdir(parents=True, exist_ok=True)
    if not DATA_FILE.exists():
        DATA_FILE.write_text(
            json.dumps({"voters": {}, "results": build_empty_results(), "candidate_photos": {}}, indent=2),
            encoding="utf-8",
        )


def load_data():
    ensure_storage()
    with storage_lock:
        try:
            data = json.loads(DATA_FILE.read_text(encoding="utf-8"))
        except json.JSONDecodeError:
            data = {"voters": {}, "results": build_empty_results(), "candidate_photos": {}}

    data.setdefault("voters", {})
    data.setdefault("results", {})
    data.setdefault("candidate_photos", {})

    for position in POSITIONS:
        position_bucket = data["results"].setdefault(position["key"], {})
        for candidate in position["candidates"]:
            position_bucket.setdefault(candidate["id"], 0)

    return data


def save_data(data):
    with storage_lock:
        DATA_FILE.write_text(json.dumps(data, indent=2), encoding="utf-8")


def build_positions_for_view(data):
    display_positions = []
    candidate_photos = data.get("candidate_photos", {})

    for position in POSITIONS:
        result_bucket = data["results"].get(position["key"], {})
        total_votes = sum(result_bucket.values())
        enriched_candidates = []

        for candidate in position["candidates"]:
            votes = result_bucket.get(candidate["id"], 0)
            percent = round((votes / total_votes) * 100, 1) if total_votes else 0
            enriched_candidates.append(
                {
                    **candidate,
                    "votes": votes,
                    "percent": percent,
                    "photo_url": candidate_photos.get(candidate["id"]) or candidate.get("photo_url", ""),
                }
            )

        display_positions.append(
            {
                "key": position["key"],
                "title": position["title"],
                "description": position["description"],
                "candidates": enriched_candidates,
            }
        )

    return display_positions


def allowed_file(filename):
    return "." in filename and filename.rsplit(".", 1)[1].lower() in ALLOWED_EXTENSIONS


def is_valid_candidate(candidate_id):
    return any(
        candidate["id"] == candidate_id
        for position in POSITIONS
        for candidate in position["candidates"]
    )


def send_admin_sms(student_name, admission_number, selections):
    """Send SMS alert to admin when a vote is recorded."""
    summary = ", ".join([f"{position}: {candidate_id}" for position, candidate_id in selections.items()])
    message_body = (
        f"New vote cast by {student_name} ({admission_number}). "
        f"Selections: {summary}."
    )

    if not (TWILIO_ACCOUNT_SID and TWILIO_AUTH_TOKEN and TWILIO_FROM_NUMBER):
        print("SMS not sent (Twilio credentials missing).", message_body)
        return False

    try:
        client = Client(TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN)
        message = client.messages.create(
            body=message_body,
            from_=TWILIO_FROM_NUMBER,
            to=ADMIN_PHONE,
        )
        print("SMS sent to admin, SID:", message.sid)
        return True
    except Exception as e:
        print("Failed to send SMS to admin:", e)
        return False


def is_admin_logged_in():
    return bool(session.get("is_admin_logged_in"))


def get_student_session():
    student = session.get("student_session", {})
    return {
        "student_name": str(student.get("student_name", "")).strip(),
        "admission_number": str(student.get("admission_number", "")).strip().upper(),
    }


def is_student_logged_in():
    student = get_student_session()
    return bool(student["student_name"] and student["admission_number"])


@app.route("/")
def index():
    data = load_data()
    student_session = get_student_session()
    student_has_voted = bool(
        student_session.get("admission_number")
        and student_session["admission_number"] in data["voters"]
    )
    return render_template(
        "index.html",
        positions=build_positions_for_view(data),
        turnout=len(data["voters"]),
        school_name=SCHOOL_NAME,
        school_motto=SCHOOL_MOTTO,
        school_logo=SCHOOL_LOGO,
        admin_logged_in=is_admin_logged_in(),
        student_logged_in=is_student_logged_in(),
        student_session=student_session,
        student_has_voted=student_has_voted,
    )


@app.route("/admin")
def admin_login_page():
    return render_template(
        "admin_login.html",
        school_name=SCHOOL_NAME,
        school_logo=SCHOOL_LOGO,
    )


@app.route("/student/login", methods=["POST"])
def student_login():
    payload = request.get_json(silent=True) or request.form
    student_name = str(payload.get("student_name", "")).strip()
    admission_number = str(payload.get("admission_number", "")).strip().upper()

    if not student_name or not admission_number:
        return jsonify({"error": "Student name and admission number are required."}), 400

    session["student_session"] = {
        "student_name": student_name,
        "admission_number": admission_number,
    }

    data = load_data()
    has_voted = admission_number in data["voters"]
    message = (
        f"Welcome back, {student_name}. This admission number has already voted."
        if has_voted
        else f"Welcome, {student_name}. Your ballot is now unlocked."
    )

    return jsonify(
        {
            "message": message,
            "logged_in": True,
            "student": session["student_session"],
            "has_voted": has_voted,
        }
    )


@app.route("/student/logout", methods=["POST"])
def student_logout():
    session.pop("student_session", None)
    return jsonify({"message": "Student signed out successfully.", "logged_in": False})


@app.route("/vote", methods=["POST"])
def vote():
    if not is_student_logged_in():
        return jsonify({"error": "Please log in as a student before voting."}), 403

    payload = request.get_json(silent=True) or request.form
    student_session = get_student_session()
    student_name = student_session["student_name"]
    admission_number = student_session["admission_number"]

    data = load_data()

    if admission_number in data["voters"]:
        return jsonify({"error": "This admission number has already voted."}), 409

    selections = {}
    for position in POSITIONS:
        candidate_id = str(payload.get(position["key"], "")).strip()
        valid_ids = {candidate["id"] for candidate in position["candidates"]}

        if candidate_id not in valid_ids:
            return jsonify({"error": f"Please select a valid candidate for {position['title']}."}), 400

        selections[position["key"]] = candidate_id

    data["voters"][admission_number] = {
        "student_name": student_name,
        "choices": selections,
    }

    for position_key, candidate_id in selections.items():
        data["results"][position_key][candidate_id] += 1

    save_data(data)

    # Send admin notification (SMS)
    sms_success = send_admin_sms(student_name, admission_number, selections)
    sms_status = "Admin SMS sent." if sms_success else "Admin SMS not sent. Check Twilio config."

    return jsonify(
        {
            "message": f"Thank you, {student_name}. Your vote has been recorded successfully!",
            "turnout": len(data["voters"]),
            "positions": build_positions_for_view(data),
            "sms_status": sms_status,
        }
    )


@app.route("/api/results")
def results():
    data = load_data()
    return jsonify(
        {
            "turnout": len(data["voters"]),
            "positions": build_positions_for_view(data),
            "school_name": SCHOOL_NAME,
        }
    )


@app.route("/admin/login", methods=["POST"])
def admin_login():
    payload = request.get_json(silent=True) or request.form
    admin_code = str(payload.get("admin_code", "")).strip()

    if admin_code != ADMIN_CODE:
        return jsonify({"error": "Invalid admin code. Please try again."}), 403

    session["is_admin_logged_in"] = True
    return jsonify({"message": "Admin access granted.", "logged_in": True})


@app.route("/admin/logout", methods=["POST"])
def admin_logout():
    session.pop("is_admin_logged_in", None)
    return jsonify({"message": "Admin dashboard locked.", "logged_in": False})


@app.route("/admin/export-results")
def export_results():
    if not is_admin_logged_in():
        return jsonify({"error": "Please log in as admin first."}), 403

    data = load_data()
    export_payload = {
        "school_name": SCHOOL_NAME,
        "school_motto": SCHOOL_MOTTO,
        "exported_at": time.strftime("%Y-%m-%d %H:%M:%S"),
        "turnout": len(data["voters"]),
        "positions": build_positions_for_view(data),
    }

    response = app.response_class(
        response=json.dumps(export_payload, indent=2),
        mimetype="application/json",
    )
    response.headers["Content-Disposition"] = "attachment; filename=promise-vote-results.json"
    return response


@app.route("/admin/candidate-photo", methods=["POST"])
def update_candidate_photo():
    if not is_admin_logged_in():
        return jsonify({"error": "Please log in as admin first."}), 403

    candidate_id = str(request.form.get("candidate_id", "")).strip()
    photo_url = str(request.form.get("photo_url", "")).strip()
    photo_file = request.files.get("photo")

    if not is_valid_candidate(candidate_id):
        return jsonify({"error": "Please choose a valid candidate."}), 400

    data = load_data()

    if photo_url:
        data["candidate_photos"][candidate_id] = photo_url
    elif photo_file and photo_file.filename:
        if not allowed_file(photo_file.filename):
            return jsonify({"error": "Please upload a PNG, JPG, JPEG, GIF, or WEBP image."}), 400

        filename = secure_filename(f"{candidate_id}_{int(time.time())}_{photo_file.filename}")
        destination = UPLOAD_FOLDER / filename
        photo_file.save(destination)
        data["candidate_photos"][candidate_id] = f"/static/uploads/{filename}"
    else:
        return jsonify({"error": "Add a photo URL or upload an image file."}), 400

    save_data(data)

    return jsonify(
        {
            "message": "Candidate photo updated successfully.",
            "photo_url": data["candidate_photos"][candidate_id],
            "positions": build_positions_for_view(data),
        }
    )


@app.route("/admin/clear-results", methods=["POST"])
def clear_results():
    payload = request.get_json(silent=True) or request.form
    admin_code = str(payload.get("admin_code", "")).strip()

    if not is_admin_logged_in() and admin_code != ADMIN_CODE:
        return jsonify({"error": "Invalid admin code. Please try again."}), 403

    current_data = load_data()
    reset_data = {
        "voters": {},
        "results": build_empty_results(),
        "candidate_photos": current_data.get("candidate_photos", {}),
    }
    save_data(reset_data)

    return jsonify(
        {
            "message": "All results have been cleared successfully.",
            "turnout": 0,
            "positions": build_positions_for_view(reset_data),
        }
    )


if __name__ == "__main__":
    ensure_storage()
    app.run(debug=True, host="0.0.0.0", port=5000)
