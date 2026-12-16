from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash,
    jsonify
)

import sqlite3
import os
import re
import secrets
import requests
import glob
import shapefile
from shapely.geometry import shape, Point
from datetime import datetime
from werkzeug.utils import secure_filename
from werkzeug.security import generate_password_hash, check_password_hash


# --------------------------------------------------
# FLASK CONFIGURATION
# --------------------------------------------------

app = Flask(__name__)

app.secret_key = os.environ.get(
    "CLEANTRACK_SECRET_KEY",
    "change-this-development-secret-before-deployment"
)

DATABASE = "cleantrack.db"
UPLOAD_FOLDER = os.path.join("static", "uploads")

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER
app.config["MAX_CONTENT_LENGTH"] = 5 * 1024 * 1024

ALLOWED_EXTENSIONS = {
    "jpg",
    "jpeg",
    "png",
    "webp",
    "gif"
}

os.makedirs(UPLOAD_FOLDER, exist_ok=True)


# --------------------------------------------------
# DATABASE CONNECTION
# --------------------------------------------------

def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# --------------------------------------------------
# CREATE AND UPDATE DATABASE TABLES
# --------------------------------------------------

def create_database():

    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            category TEXT NOT NULL,
            description TEXT,
            location TEXT,
            city TEXT,
            district TEXT,
            state TEXT,
            country TEXT,
            pincode TEXT,
            latitude TEXT,
            longitude TEXT,
            photo TEXT,
            installation TEXT,
            status TEXT DEFAULT 'Submitted',
            created_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS authorities (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            pincode TEXT NOT NULL,
            department TEXT NOT NULL
        )
    """)
        # STRAY ANIMAL COMPLAINTS TABLE

    conn.execute("""
        CREATE TABLE IF NOT EXISTS animal_complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            animal_type TEXT NOT NULL,
            animal_condition TEXT NOT NULL,
            animal_count INTEGER NOT NULL,
            location TEXT NOT NULL,
            city TEXT,
            district TEXT,
            pincode TEXT,
            latitude TEXT,
            longitude TEXT,
            photo TEXT,
            description TEXT,
            status TEXT DEFAULT 'Submitted',
            closure_reason TEXT,
            created_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
        # INFRASTRUCTURE COMPLAINTS TABLE

    conn.execute("""
        CREATE TABLE IF NOT EXISTS infrastructure_complaints (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            infrastructure_type TEXT NOT NULL,
            infrastructure_condition TEXT NOT NULL,
            location TEXT NOT NULL,
            street_name TEXT,
            city TEXT,
            district TEXT,
            state TEXT,
            country TEXT,
            pincode TEXT,
            latitude TEXT,
            longitude TEXT,
            photo TEXT,
            description TEXT,
            status TEXT DEFAULT 'Submitted',
            created_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)
    
    # INSTALLATION REQUESTS TABLE

    conn.execute("""
        CREATE TABLE IF NOT EXISTS installation_requests (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            complaint_id TEXT UNIQUE NOT NULL,
            user_id INTEGER NOT NULL,
            installation_category TEXT NOT NULL,
            installation_type TEXT NOT NULL,
            installation_count INTEGER NOT NULL,
            location TEXT NOT NULL,
            street_name TEXT,
            city TEXT,
            district TEXT,
            state TEXT,
            country TEXT,
            pincode TEXT,
            latitude TEXT,
            longitude TEXT,
            photo TEXT,
            description TEXT,
            status TEXT DEFAULT 'Submitted',
            created_at TEXT,
            FOREIGN KEY (user_id) REFERENCES users(id)
        )
    """)


    # Add missing columns to existing databases.
    # This preserves previously saved complaints.

    columns = conn.execute(
        "PRAGMA table_info(complaints)"
    ).fetchall()

    existing_columns = {
        column["name"] for column in columns
    }

    new_columns = {
        "district": "TEXT",
        "state": "TEXT",
        "country": "TEXT",
        "latitude": "TEXT",
        "longitude": "TEXT",
        "photo": "TEXT",
        "installation": "TEXT",
        "reporter_name": "TEXT",
        "reporter_email": "TEXT",
        "street_name": "TEXT" 
    }

    for column, data_type in new_columns.items():

        if column not in existing_columns:

            conn.execute(
                f"ALTER TABLE complaints ADD COLUMN {column} {data_type}"
            )

    conn.commit()
    conn.close()


# --------------------------------------------------
# HELPER FUNCTIONS
# --------------------------------------------------

def valid_email(email):
    return bool(
        re.fullmatch(
            r"[^@\s]+@[^@\s]+\.[^@\s]+",
            email
        )
    )


def allowed_file(filename):

    return (
        "." in filename
        and filename.rsplit(".", 1)[1].lower()
        in ALLOWED_EXTENSIONS
    )


def generate_complaint_id(conn):

    while True:

        complaint_id = (
            "CT"
            + datetime.now().strftime("%Y%m%d")
            + secrets.token_hex(4).upper()
        )

        exists = conn.execute(
            "SELECT id FROM complaints WHERE complaint_id = ?",
            (complaint_id,)
        ).fetchone()

        if not exists:
            return complaint_id


# --------------------------------------------------
# HOME
# --------------------------------------------------

@app.route("/")
def home():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("index.html")


# --------------------------------------------------
# REGISTER
# --------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form.get("name", "").strip()
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "")
        confirm_password = request.form.get(
            "confirm_password", ""
        )

        if not name or not email or not password:
            flash("Please fill in all required fields.")
            return redirect(url_for("register"))

        if not valid_email(email):
            flash("Please enter a valid email address.")
            return redirect(url_for("register"))

        if password != confirm_password:
            flash("Passwords do not match.")
            return redirect(url_for("register"))

        if len(password) < 8:
            flash("Password must contain at least 8 characters.")
            return redirect(url_for("register"))

        conn = get_db()

        try:

            conn.execute("""
                INSERT INTO users (name, email, password)
                VALUES (?, ?, ?)
            """, (
                name,
                email,
                generate_password_hash(password)
            ))

            conn.commit()

            flash("Registration successful. Please log in.")
            return redirect(url_for("login"))

        except sqlite3.IntegrityError:

            flash("This email is already registered.")
            return redirect(url_for("register"))

        finally:
            conn.close()

    return render_template("register.html")


# --------------------------------------------------
# LOGIN
# --------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        conn = get_db()

        user = conn.execute(
            "SELECT * FROM users WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if user:

            stored_password = user["password"]

            # Supports old plaintext passwords during migration
            # and newly hashed passwords.

            password_ok = False

            try:
                password_ok = check_password_hash(
                    stored_password,
                    password
                )
            except (ValueError, TypeError):
                password_ok = False

            if not password_ok and stored_password == password:

                password_ok = True

                conn = get_db()

                conn.execute(
                    "UPDATE users SET password = ? WHERE id = ?",
                    (
                        generate_password_hash(password),
                        user["id"]
                    )
                )

                conn.commit()
                conn.close()

            if password_ok:

                session.clear()

                session["user_id"] = user["id"]
                session["user_name"] = user["name"]
                session["user_email"] = user["email"]

                return redirect(url_for("home"))

        flash("Invalid email or password.")
        return redirect(url_for("login"))

    return render_template("login.html")


# --------------------------------------------------
# USER LOGOUT
# --------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# --------------------------------------------------
# REPORT PAGE
# --------------------------------------------------

@app.route("/report")
def report():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("report.html")

# STRAY ANIMALS PAGE

@app.route("/stray-animals")
def stray_animals():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("stray_animals.html")

# INFRASTRUCTURE PAGE

@app.route("/infrastructure")
def infrastructure():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("infrastructure.html")


# INSTALLATION PAGE

@app.route("/installation")
def installation():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("installation.html")

# --------------------------------------------------
# SUBMIT COMPLAINT
# --------------------------------------------------

@app.route("/submit_complaint", methods=["POST"])
def submit_complaint():

    if "user_id" not in session:
        return redirect(url_for("login"))

    # Read manually entered reporter details.

    reporter_name = request.form.get(
        "name", ""
    ).strip()

    reporter_email = request.form.get(
        "email", ""
    ).strip().lower()

    category = request.form.get(
        "issue_type", ""
    ).strip()

    description = request.form.get(
        "description", ""
    ).strip()

    location = request.form.get(
        "location", ""
    ).strip()
    
    street_name =request.form.get(
        "street_name",""
    ).strip()

    city = request.form.get("city", "").strip()
    district = request.form.get("district", "").strip()
    state = request.form.get("state", "").strip()
    country = request.form.get("country", "").strip()
    pincode = request.form.get("pincode", "").strip()

    latitude = request.form.get("latitude", "").strip()
    longitude = request.form.get("longitude", "").strip()

    # Validate required fields.

    if not reporter_name or not reporter_email:
        flash("Please enter your name and email.")
        return redirect(url_for("report"))

    if not valid_email(reporter_email):
        flash("Please enter a valid email address.")
        return redirect(url_for("report"))

    if not category or not location:
        flash("Please select an issue and enter its location.")
        return redirect(url_for("report"))

    if pincode and not re.fullmatch(r"\d{6}", pincode):
        flash("PIN code must contain exactly 6 digits.")
        return redirect(url_for("report"))

    if latitude or longitude:

        try:

            lat = float(latitude)
            lon = float(longitude)

            if not (-90 <= lat <= 90):
                raise ValueError()

            if not (-180 <= lon <= 180):
                raise ValueError()

        except (ValueError, TypeError):

            flash("Invalid GPS coordinates.")
            return redirect(url_for("report"))

    # Collect installation options.

    installation_list = request.form.getlist("installation")

    valid_installations = {
        "Dustbin",
        "Camera",
        "Notice Board",
        "Other"
    }

    installation_list = [
        item for item in installation_list
        if item in valid_installations
    ]

    installation_description = request.form.get(
        "installation_description", ""
    ).strip()

    installation = ", ".join(installation_list)

    if "Other" in installation_list:

        if not installation_description:

            flash("Please describe the Other installation request.")
            return redirect(url_for("report"))

        installation += (
            " (Details: "
            + installation_description[:500]
            + ")"
        )

    # Validate and save an optional photo.

    photo_name = ""
    photo = request.files.get("photo")

    if photo and photo.filename:

        if not allowed_file(photo.filename):

            flash(
                "Unsupported photo format. "
                "Use JPG, JPEG, PNG, WEBP, or GIF."
            )

            return redirect(url_for("report"))

        safe_filename = secure_filename(photo.filename)

        extension = safe_filename.rsplit(
            ".", 1
        )[1].lower()

        photo_name = (
            secrets.token_hex(12)
            + "."
            + extension
        )

        photo_path = os.path.join(
            app.config["UPLOAD_FOLDER"],
            photo_name
        )

        photo.save(photo_path)

    # Save complaint in SQLite.

    conn = get_db()

    try:

        complaint_id = generate_complaint_id(conn)

        conn.execute("""
            INSERT INTO complaints (
                complaint_id,
                user_id,
                category,
                description,
                location,
                street_name,
                city,
                district,
                state,
                country,
                pincode,
                latitude,
                longitude,
                photo,
                installation,
                status,
                created_at,
                reporter_name,
                reporter_email
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            complaint_id,
            session["user_id"],
            category,
            description,
            location,
            street_name,
            city,
            district,
            state,
            country,
            pincode,
            latitude,
            longitude,
            photo_name,
            installation,
            "Submitted",
            datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            reporter_name,
            reporter_email
        ))

        conn.commit()

    except sqlite3.Error:

        conn.rollback()

        # Remove the photo if database saving failed.

        if photo_name:

            photo_path = os.path.join(
                app.config["UPLOAD_FOLDER"],
                photo_name
            )

            if os.path.exists(photo_path):
                os.remove(photo_path)

        app.logger.exception("Could not save complaint")

        flash("Unable to save your complaint. Please try again.")
        return redirect(url_for("report"))

    finally:
        conn.close()

    return redirect(
        url_for(
            "success",
            complaint_id=complaint_id
        )
    )


# --------------------------------------------------
# SUBMIT STRAY ANIMAL COMPLAINT
# --------------------------------------------------

@app.route("/submit_animal_complaint", methods=["POST"])
def submit_animal_complaint():

    if "user_id" not in session:
        return redirect(url_for("login"))

    animal_type = request.form.get(
        "animal_type", ""
    ).strip()

    animal_condition = request.form.get(
        "animal_condition", ""
    ).strip()

    animal_count = request.form.get(
        "animal_count", ""
    ).strip()

    location = request.form.get(
        "location", ""
    ).strip()

    pincode = request.form.get(
        "pincode", ""
    ).strip()

    city = request.form.get("city", "").strip()
    district = request.form.get("district", "").strip()

    latitude = request.form.get("latitude", "").strip()
    longitude = request.form.get("longitude", "").strip()

    description = request.form.get(
        "description", ""
    ).strip()

    # Validate required fields

    valid_animals = {
        "Dog", "Cat", "Cow", "Buffalo", "Goat", "Other"
    }

    valid_conditions = {
        "Injured", "Sick", "Abandoned",
        "Aggressive", "Stray", "Trapped"
    }

    if animal_type not in valid_animals:
        flash("Please select a valid animal type.")
        return redirect(url_for("stray_animals"))

    if animal_condition not in valid_conditions:
        flash("Please select the animal's condition.")
        return redirect(url_for("stray_animals"))

    if not location:
        flash("Please enter the animal's location.")
        return redirect(url_for("stray_animals"))

    try:
        animal_count = int(animal_count)

        if animal_count < 1:
            raise ValueError()

    except (ValueError, TypeError):
        flash("Please enter a valid animal count.")
        return redirect(url_for("stray_animals"))

    if pincode and not re.fullmatch(r"\d{6}", pincode):
        flash("PIN code must contain exactly 6 digits.")
        return redirect(url_for("stray_animals"))

    # Validate GPS coordinates

    if latitude or longitude:

        try:
            lat = float(latitude)
            lon = float(longitude)

            if not (-90 <= lat <= 90):
                raise ValueError()

            if not (-180 <= lon <= 180):
                raise ValueError()

        except (ValueError, TypeError):
            flash("Invalid GPS coordinates.")
            return redirect(url_for("stray_animals"))

    # Save uploaded photo

    photo_name = ""
    photo = request.files.get("photo")

    if not photo or not photo.filename:
        flash("Please upload an animal photo.")
        return redirect(url_for("stray_animals"))

    if not allowed_file(photo.filename):
        flash("Unsupported photo format.")
        return redirect(url_for("stray_animals"))

    safe_filename = secure_filename(photo.filename)

    extension = safe_filename.rsplit(".", 1)[1].lower()

    photo_name = secrets.token_hex(12) + "." + extension

    photo_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        photo_name
    )

    photo.save(photo_path)

    # Save complaint in animal_complaints table

    conn = get_db()

    try:

        complaint_id = generate_complaint_id(conn)

        conn.execute("""
            INSERT INTO animal_complaints (
                complaint_id,
                user_id,
                animal_type,
                animal_condition,
                animal_count,
                location,
                city,
                district,
                pincode,
                latitude,
                longitude,
                photo,
                description,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            complaint_id,
            session["user_id"],
            animal_type,
            animal_condition,
            animal_count,
            location,
            city,
            district,
            pincode,
            latitude,
            longitude,
            photo_name,
            description,
            "Submitted",
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()

    except sqlite3.Error:

        conn.rollback()

        if os.path.exists(photo_path):
            os.remove(photo_path)

        app.logger.exception(
            "Could not save stray animal complaint"
        )

        flash("Unable to submit your complaint. Please try again.")
        return redirect(url_for("stray_animals"))

    finally:
        conn.close()

    return redirect(
        url_for(
            "success",
            complaint_id=complaint_id
        )
    )

# --------------------------------------------------
# SUBMIT INFRASTRUCTURE COMPLAINT
# --------------------------------------------------

@app.route("/submit_infrastructure_complaint", methods=["POST"])
def submit_infrastructure_complaint():

    if "user_id" not in session:
        return redirect(url_for("login"))

    infrastructure_type = request.form.get(
        "infrastructure_type", ""
    ).strip()

    infrastructure_condition = request.form.get(
        "infrastructure_condition", ""
    ).strip()

    location = request.form.get("location", "").strip()
    street_name = request.form.get("street_name", "").strip()

    pincode = request.form.get("pincode", "").strip()
    city = request.form.get("city", "").strip()
    district = request.form.get("district", "").strip()
    state = request.form.get("state", "").strip()
    country = request.form.get("country", "").strip()

    latitude = request.form.get("latitude", "").strip()
    longitude = request.form.get("longitude", "").strip()

    description = request.form.get(
        "description", ""
    ).strip()

    valid_types = {
        "Damaged Road",
        "Potholes",
        "Broken Streetlight",
        "Damaged Footpath",
        "Open Drainage",
        "Water Leakage",
        "Damaged Public Property",
        "Other"
    }

    valid_conditions = {
        "Minor",
        "Moderate",
        "Severe",
        "Urgent"
    }

    # Validate form

    if infrastructure_type not in valid_types:
        flash("Please select a valid infrastructure problem.")
        return redirect(url_for("infrastructure"))

    if infrastructure_condition not in valid_conditions:
        flash("Please select the problem condition.")
        return redirect(url_for("infrastructure"))

    if not location:
        flash("Please enter the complaint location.")
        return redirect(url_for("infrastructure"))

    if pincode and not re.fullmatch(r"\d{6}", pincode):
        flash("PIN code must contain exactly 6 digits.")
        return redirect(url_for("infrastructure"))

    # Validate GPS coordinates

    if latitude or longitude:

        try:
            lat = float(latitude)
            lon = float(longitude)

            if not (-90 <= lat <= 90):
                raise ValueError()

            if not (-180 <= lon <= 180):
                raise ValueError()

        except (ValueError, TypeError):
            flash("Invalid GPS coordinates.")
            return redirect(url_for("infrastructure"))

    # Validate and save photo

    photo = request.files.get("photo")

    if not photo or not photo.filename:
        flash("Please upload a photo of the infrastructure problem.")
        return redirect(url_for("infrastructure"))

    if not allowed_file(photo.filename):
        flash("Unsupported photo format.")
        return redirect(url_for("infrastructure"))

    safe_filename = secure_filename(photo.filename)
    extension = safe_filename.rsplit(".", 1)[1].lower()

    photo_name = secrets.token_hex(12) + "." + extension

    photo_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        photo_name
    )

    photo.save(photo_path)

    # Save complaint in database

    conn = get_db()

    try:

        complaint_id = generate_complaint_id(conn)

        conn.execute("""
            INSERT INTO infrastructure_complaints (
                complaint_id,
                user_id,
                infrastructure_type,
                infrastructure_condition,
                location,
                street_name,
                city,
                district,
                state,
                country,
                pincode,
                latitude,
                longitude,
                photo,
                description,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            complaint_id,
            session["user_id"],
            infrastructure_type,
            infrastructure_condition,
            location,
            street_name,
            city,
            district,
            state,
            country,
            pincode,
            latitude,
            longitude,
            photo_name,
            description,
            "Submitted",
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()

    except sqlite3.Error:

        conn.rollback()

        if os.path.exists(photo_path):
            os.remove(photo_path)

        app.logger.exception(
            "Could not save infrastructure complaint"
        )

        flash("Unable to submit your complaint. Please try again.")
        return redirect(url_for("infrastructure"))

    finally:
        conn.close()

    return redirect(
        url_for(
            "success",
            complaint_id=complaint_id
        )
    )
# --------------------------------------------------
# SUCCESS PAGE
# --------------------------------------------------

@app.route("/success")
def success():

    if "user_id" not in session:
        return redirect(url_for("login"))

    complaint_id = request.args.get("complaint_id", "")

    return render_template(
        "success.html",
        complaint_id=complaint_id
    )


# SUBMIT INSTALLATION REQUEST

@app.route("/submit_installation", methods=["POST"])
def submit_installation():

    if "user_id" not in session:
        return redirect(url_for("login"))

    installation_category = request.form.get(
        "installation_category", ""
    ).strip()

    installation_type = request.form.get(
        "installation_type", ""
    ).strip()

    location = request.form.get("location", "").strip()
    street_name = request.form.get("street_name", "").strip()

    city = request.form.get("city", "").strip()
    district = request.form.get("district", "").strip()
    state = request.form.get("state", "").strip()
    country = request.form.get("country", "").strip()
    pincode = request.form.get("pincode", "").strip()

    latitude = request.form.get("latitude", "").strip()
    longitude = request.form.get("longitude", "").strip()

    description = request.form.get("description", "").strip()

    # VALID INSTALLATION OPTIONS

    public_facilities = {
        "Public Chairs / Benches",
        "Streetlights",
        "Dustbins",
        "CCTV Cameras",
        "Notice Boards",
        "Bus Shelters",
        "Public Drinking Water Facility"
    }

    animal_facilities = {
        "Animal Feeding Point",
        "Animal Water Point",
        "Animal Feeding and Water Point"
    }

    valid_facilities = {
        "Public Facility": public_facilities,
        "Animal Facility": animal_facilities
    }

    if installation_category not in valid_facilities:
        flash("Please select a valid installation category.")
        return redirect(url_for("installation"))

    if installation_type not in valid_facilities[installation_category]:
        flash("Please select a valid installation facility.")
        return redirect(url_for("installation"))

    # VALIDATE QUANTITY

    try:
        installation_count = int(
            request.form.get("installation_count", "")
        )

        if not 1 <= installation_count <= 100:
            raise ValueError()

    except (ValueError, TypeError):
        flash("Enter a valid installation quantity.")
        return redirect(url_for("installation"))

    if not location:
        flash("Please enter the proposed installation location.")
        return redirect(url_for("installation"))

    if not description:
        flash("Please explain why the installation is needed.")
        return redirect(url_for("installation"))

    if pincode and not re.fullmatch(r"\d{6}", pincode):
        flash("PIN code must contain exactly 6 digits.")
        return redirect(url_for("installation"))

    # VALIDATE GPS COORDINATES

    if latitude or longitude:
        try:
            lat = float(latitude)
            lon = float(longitude)

            if not (-90 <= lat <= 90):
                raise ValueError()

            if not (-180 <= lon <= 180):
                raise ValueError()

        except (ValueError, TypeError):
            flash("Invalid GPS coordinates.")
            return redirect(url_for("installation"))

    # PHOTO UPLOAD

    photo = request.files.get("photo")

    if not photo or not photo.filename:
        flash("Please upload a photo of the proposed area.")
        return redirect(url_for("installation"))

    if not allowed_file(photo.filename):
        flash("Unsupported photo format.")
        return redirect(url_for("installation"))

    safe_filename = secure_filename(photo.filename)
    extension = safe_filename.rsplit(".", 1)[1].lower()

    photo_name = secrets.token_hex(12) + "." + extension

    photo_path = os.path.join(
        app.config["UPLOAD_FOLDER"],
        photo_name
    )

    photo.save(photo_path)

    # SAVE TO DATABASE

    conn = get_db()

    try:
        complaint_id = generate_complaint_id(conn)

        conn.execute("""
            INSERT INTO installation_requests (
                complaint_id,
                user_id,
                installation_category,
                installation_type,
                installation_count,
                location,
                street_name,
                city,
                district,
                state,
                country,
                pincode,
                latitude,
                longitude,
                photo,
                description,
                status,
                created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            complaint_id,
            session["user_id"],
            installation_category,
            installation_type,
            installation_count,
            location,
            street_name,
            city,
            district,
            state,
            country,
            pincode,
            latitude,
            longitude,
            photo_name,
            description,
            "Submitted",
            datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ))

        conn.commit()

    except sqlite3.Error:
        conn.rollback()

        if os.path.exists(photo_path):
            os.remove(photo_path)

        app.logger.exception(
            "Could not save installation request"
        )

        flash("Unable to submit installation request. Please try again.")
        return redirect(url_for("installation"))

    finally:
        conn.close()

    return redirect(
        url_for("success", complaint_id=complaint_id)
    )


# --------------------------------------------------
# TRACK COMPLAINTS
# --------------------------------------------------


# --------------------------------------------------
# TRACK NORMAL AND STRAY ANIMAL COMPLAINTS
# --------------------------------------------------

@app.route("/track")
def track():

    if "user_id" not in session:
        return redirect(url_for("login"))

    keyword = request.args.get(
        "keyword", ""
    ).strip()

    conn = get_db()

    try:

        if keyword:

            search_term = "%" + keyword + "%"

            complaints = conn.execute("""
                SELECT
                    complaint_id,
                    category,
                    description,
                    location,
                    city,
                    district,
                    pincode,
                    status,
                    created_at,
                    photo,
                    'Normal' AS complaint_type
                FROM complaints
                WHERE user_id = ?
                AND (
                    complaint_id LIKE ?
                    OR city LIKE ?
                    OR pincode LIKE ?
                    OR category LIKE ?
                    OR location LIKE ?
                )

                UNION ALL

                SELECT
                    complaint_id,
                    animal_type AS category,
                    description,
                    location,
                    city,
                    district,
                    pincode,
                    status,
                    created_at,
                    photo,
                    'Stray Animal' AS complaint_type
                FROM animal_complaints
                WHERE user_id = ?
                AND (
                    complaint_id LIKE ?
                    OR city LIKE ?
                    OR pincode LIKE ?
                    OR animal_type LIKE ?
                    OR location LIKE ?
                )

                ORDER BY created_at DESC
            """, (
                session["user_id"],
                search_term,
                search_term,
                search_term,
                search_term,
                search_term,
                session["user_id"],
                search_term,
                search_term,
                search_term,
                search_term,
                search_term
            )).fetchall()

        else:

         # Do not display complaints before the user searches.
            complaints = []
    finally:
        conn.close()

    return render_template(
        "track.html",
        complaints=complaints
    )


# --------------------------------------------------
# ABOUT
# --------------------------------------------------

@app.route("/about")
def about():
    return render_template("about.html")

@app.route("/profile")
def profile():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    try:
        user = conn.execute(
            "SELECT * FROM users WHERE id = ?",
            (session["user_id"],)
        ).fetchone()

    finally:
        conn.close()

    return render_template("profile.html", user=user)

@app.route("/my-complaints")
def my_complaints():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    try:
        complaints = conn.execute("""
            SELECT complaint_id, category,
                   'Normal' AS complaint_type,
                   location, status, created_at
            FROM complaints
            WHERE user_id = ?

            UNION ALL

            SELECT complaint_id, animal_type AS category,
                   'Stray Animal' AS complaint_type,
                   location, status, created_at
            FROM animal_complaints
            WHERE user_id = ?

            UNION ALL

            SELECT complaint_id,
                   infrastructure_type AS category,
                   'Infrastructure' AS complaint_type,
                   location, status, created_at
            FROM infrastructure_complaints
            WHERE user_id = ?

            UNION ALL

            SELECT complaint_id,
                   installation_type AS category,
                   'Installation' AS complaint_type,
                   location, status, created_at
            FROM installation_requests
            WHERE user_id = ?

            ORDER BY created_at DESC
        """, (
            session["user_id"],
            session["user_id"],
            session["user_id"],
            session["user_id"]
        )).fetchall()

    finally:
        conn.close()

    return render_template(
        "my_complaints.html",
        complaints=complaints
    )
    


@app.route("/account-settings", methods=["GET", "POST"])
def account_settings():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    try:
        user = conn.execute(
            "SELECT * FROM users WHERE id = ?",
            (session["user_id"],)
        ).fetchone()

        if not user:
            session.clear()
            return redirect(url_for("login"))

        if request.method == "POST":

            name = request.form.get("name", "").strip()
            email = request.form.get("email", "").strip().lower()

            if not name or not email:
                flash("Please fill in all required fields.")

            elif not valid_email(email):
                flash("Please enter a valid email address.")

            else:
                try:
                    conn.execute("""
                        UPDATE users
                        SET name = ?, email = ?
                        WHERE id = ?
                    """, (
                        name,
                        email,
                        session["user_id"]
                    ))

                    conn.commit()

                    session["user_name"] = name
                    session["user_email"] = email

                    flash("Account information updated successfully.")

                    return redirect(url_for("account_settings"))

                except sqlite3.IntegrityError:
                    flash("This email address is already registered.")

        user = conn.execute(
            "SELECT * FROM users WHERE id = ?",
            (session["user_id"],)
        ).fetchone()

    finally:
        conn.close()

    return render_template(
        "account_settings.html",
        user=user
    )

@app.route("/change-password", methods=["GET", "POST"])
def change_password():

    if "user_id" not in session:
        return redirect(url_for("login"))

    if request.method == "POST":

        current_password = request.form.get("current_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        conn = get_db()

        try:
            user = conn.execute(
                "SELECT password FROM users WHERE id = ?",
                (session["user_id"],)
            ).fetchone()

            if not user:
                flash("User account not found.")

            else:
                stored_password = user["password"]

                if not (
                    check_password_hash(stored_password, current_password)
                    if stored_password.startswith(("pbkdf2:", "scrypt:"))
                    else stored_password == current_password
                ):
                    flash("Current password is incorrect.")

                elif len(new_password) < 8:
                    flash("New password must be at least 8 characters.")

                elif new_password != confirm_password:
                    flash("New passwords do not match.")

                else:
                    conn.execute(
                        "UPDATE users SET password = ? WHERE id = ?",
                        (
                            generate_password_hash(new_password),
                            session["user_id"]
                        )
                    )
                    conn.commit()

                    flash("Password changed successfully.")
                    return redirect(url_for("profile"))

        finally:
            conn.close()

    return render_template("change_password.html")
# --------------------------------------------------
# LOCATION PAGE
# --------------------------------------------------

@app.route("/location")
def location():

    if "user_id" not in session:
        return redirect(url_for("login"))

    return render_template("location.html")
# --------------------------------------------------
# SAVE USER'S CURRENT LOCATION
# --------------------------------------------------

@app.route("/save_current_location", methods=["POST"])
def save_current_location():

    if "user_id" not in session:
        return jsonify({
            "success": False,
            "message": "Please log in first."
        }), 401

    data = request.get_json(silent=True) or {}

    latitude = data.get("latitude")
    longitude = data.get("longitude")

    try:
        latitude = float(latitude)
        longitude = float(longitude)

        if not (-90 <= latitude <= 90):
            raise ValueError()

        if not (-180 <= longitude <= 180):
            raise ValueError()

    except (ValueError, TypeError):
        return jsonify({
            "success": False,
            "message": "Invalid location coordinates."
        }), 400

    session["current_latitude"] = latitude
    session["current_longitude"] = longitude
    session["current_address"] = str(data.get("address", ""))[:500]
    session["current_city"] = str(data.get("city", ""))[:100]
    session["current_district"] = str(data.get("district", ""))[:100]
    session["current_state"] = str(data.get("state", ""))[:100]
    session["current_pincode"] = str(data.get("pincode", ""))[:6]

    return jsonify({
        "success": True,
        "message": "Location saved successfully."
    })


@app.route("/test-constituency")
def test_constituency():
    # Test coordinates: Bengaluru
    result = find_constituencies(12.9716, 77.5946)
    return jsonify(result)

def find_constituencies(latitude, longitude):

    point = Point(float(longitude), float(latitude))

    # Find shapefiles even if Windows added download suffixes.
    assembly_files = glob.glob("data/assembly/*.shp")
    parliamentary_files = glob.glob("data/parliamentary/*.shp")

    if not assembly_files or not parliamentary_files:
        raise FileNotFoundError(
            "Assembly or parliamentary shapefile is missing."
        )

    assembly_reader = shapefile.Reader(assembly_files[0])
    parliamentary_reader = shapefile.Reader(parliamentary_files[0])

    assembly_name = None
    parliamentary_name = None
    assembly_state = None

    # Assembly constituency
    assembly_fields = [
        field[0] for field in assembly_reader.fields[1:]
    ]

    for record, shape_record in zip(
        assembly_reader.records(),
        assembly_reader.shapes()
    ):

        boundary = shape(shape_record.__geo_interface__)

        if boundary.covers(point):

            data = dict(zip(assembly_fields, record))

            assembly_name = data.get("AC_NAME")
            assembly_state = data.get("ST_NAME")
            break

    # Parliamentary constituency
    pc_fields = [
        field[0] for field in parliamentary_reader.fields[1:]
    ]

    for record, shape_record in zip(
        parliamentary_reader.records(),
        parliamentary_reader.shapes()
    ):

        boundary = shape(shape_record.__geo_interface__)

        if boundary.covers(point):

            data = dict(zip(pc_fields, record))

            parliamentary_name = data.get("PC_NAME")

            if not assembly_state:
                assembly_state = data.get("ST_NAME")

            break

    assembly_reader.close()
    parliamentary_reader.close()

    return {
        "assembly_constituency": assembly_name,
        "parliamentary_constituency": parliamentary_name,
        "state": assembly_state
    }


    # Find Parliamentary Constituency
    pc_fields = [
        field[0] for field in parliamentary_reader.fields[1:]
    ]

    for record, shape_record in zip(
        parliamentary_reader.records(),
        parliamentary_reader.shapes()
    ):
        boundary = shape(shape_record.__geo_interface__)

        if boundary.contains(point):
            data = dict(zip(pc_fields, record))

            parliamentary_name = data.get("PC_NAME")
            assembly_state = assembly_state or data.get("ST_NAME")
            break

    return {
        "assembly_constituency": assembly_name,
        "parliamentary_constituency": parliamentary_name,
        "state": assembly_state
    }
    
@app.route("/api/authority_lookup", methods=["POST"])
def authority_lookup():

    if "user_id" not in session:
        return jsonify({
            "message": "Please log in first."
        }), 401

    data = request.get_json(silent=True) or {}

    address = str(data.get("address") or "").strip()

    latitude = data.get("latitude")
    longitude = data.get("longitude")

    if not address and (
        latitude is None or longitude is None
    ):
        return jsonify({
            "message": "Please enter an address or detect your location."
        }), 400

    location_details = {}
    coordinates_available = False

    try:

        # --------------------------------
        # GPS LOCATION: USE PROVIDED COORDINATES
        # --------------------------------

        if latitude is not None and longitude is not None:

            latitude = float(latitude)
            longitude = float(longitude)

            if not (-90 <= latitude <= 90):
                raise ValueError("Invalid latitude")

            if not (-180 <= longitude <= 180):
                raise ValueError("Invalid longitude")

            response = requests.get(
                "https://nominatim.openstreetmap.org/reverse",
                params={
                    "format": "jsonv2",
                    "lat": latitude,
                    "lon": longitude,
                    "addressdetails": 1
                },
                headers={
                    "User-Agent": "CleanTrackCollegeProject/1.0"
                },
                timeout=10
            )

            response.raise_for_status()

            result = response.json()

            location_details = result.get("address", {})

            address = result.get("display_name", address)

            coordinates_available = True

        # --------------------------------
        # MANUAL ADDRESS: FIND COORDINATES
        # --------------------------------

        else:

            response = requests.get(
                "https://nominatim.openstreetmap.org/search",
                params={
                    "format": "jsonv2",
                    "q": address,
                    "countrycodes": "in",
                    "addressdetails": 1,
                    "limit": 1
                },
                headers={
                    "User-Agent": "CleanTrackCollegeProject/1.0"
                },
                timeout=10
            )

            response.raise_for_status()

            results = response.json()

            if results:

                result = results[0]

                latitude = float(result["lat"])
                longitude = float(result["lon"])

                location_details = result.get("address", {})

                address = result.get("display_name", address)

                coordinates_available = True

        # --------------------------------
        # EXTRACT LOCATION DETAILS
        # --------------------------------

        pincode = (
            location_details.get("postcode")
            or None
        )

        if not pincode:

            match = re.search(r"\b\d{6}\b", address)

            pincode = match.group(0) if match else None

        city = (
            location_details.get("city")
            or location_details.get("town")
            or location_details.get("village")
            or location_details.get("municipality")
            or "Not identified"
        )

        district = (
            location_details.get("state_district")
            or location_details.get("county")
            or "Not identified"
        )

        state = location_details.get(
            "state", "Not identified"
        )

        # --------------------------------
        # FIND CONSTITUENCIES
        # --------------------------------

        constituency_details = {
            "assembly_constituency": None,
            "parliamentary_constituency": None,
            "state": state
        }

        if coordinates_available:

            constituency_details = find_constituencies(
                latitude,
                longitude
            )

        assembly_name = constituency_details.get(
            "assembly_constituency"
        )

        parliamentary_name = constituency_details.get(
            "parliamentary_constituency"
        )

        # --------------------------------
        # FIND MLA AND MP NAMES
        # --------------------------------

        mla_name = MLA_NAMES.get(
            normalize_name(assembly_name),
            "Not available"
        )

        mp_name = MP_NAMES.get(
            normalize_name(parliamentary_name),
            "Not available"
        )

        # --------------------------------
        # FINAL RESPONSE
        # --------------------------------

        authority_details = {

            "address": address,

            "latitude": latitude,
            "longitude": longitude,

            "pincode": pincode or "Not available",

            "city": city,
            "district": district,

            "state": (
                constituency_details.get("state")
                or state
            ),

            "mla_name": mla_name,
            "mp_name": mp_name,

            "mla_constituency": (
                assembly_name or "Not identified"
            ),

            "mp_constituency": (
                parliamentary_name or "Not identified"
            ),

            "department": "Municipal Sanitation Department",

            "officer_name": "Not available",

            "area": city,

            "message": (
                "Location and constituency lookup completed."
                if assembly_name or parliamentary_name
                else "Location retrieved, but constituency could not be identified."
            )
        }

        return jsonify(authority_details)

    except requests.exceptions.RequestException:

        app.logger.exception("Geocoding error")

        return jsonify({
            "message": (
                "Could not retrieve location details. "
                "Please try again."
            )
        }), 502

    except (ValueError, TypeError):

        return jsonify({
            "message": "Invalid location coordinates."
        }), 400

    except Exception:

        app.logger.exception("Authority lookup error")

        return jsonify({
            "message": "An error occurred during authority lookup."
        }), 500


@app.route("/authority")
def authority():

    if "user_id" not in session:
        return redirect(url_for("login"))

    authority_details = {
        "mla_name": "Details not available",
        "mp_name": "Details not available",
        "mla_constituency": "Not verified",
        "mp_constituency": "Not verified",
        "department": "Municipal Sanitation Department",
        "officer_name": "Details not available",
        "pincode": session.get(
            "current_pincode",
            "Not available"
        ),
        "city": session.get(
            "current_city",
            "Not available"
        ),
        "district": session.get(
            "current_district",
            "Not available"
        ),
        "state": session.get(
            "current_state",
            "Not available"
        ),
        "latitude": session.get("current_latitude"),
        "longitude": session.get("current_longitude")
    }

    return render_template(
        "authority.html",
        authority=authority_details
    )

# --------------------------------------------------
# AUTHORITY LOGIN
# --------------------------------------------------

@app.route("/authority_login", methods=["GET", "POST"])
def authority_login():

    if request.method == "POST":

        email = request.form.get(
            "email", ""
        ).strip().lower()

        password = request.form.get("password", "")

        conn = get_db()

        authority = conn.execute(
            "SELECT * FROM authorities WHERE email = ?",
            (email,)
        ).fetchone()

        conn.close()

        if authority:

            stored_password = authority["password"]

            password_ok = False

            try:
                password_ok = check_password_hash(
                    stored_password,
                    password
                )
            except (ValueError, TypeError):
                password_ok = False

            if not password_ok and stored_password == password:
                password_ok = True

            if password_ok:

                session.clear()

                session["authority_id"] = authority["id"]
                session["authority_name"] = authority["name"]
                session["authority_pincode"] = authority["pincode"]
                session["authority_department"] = authority["department"]

                return redirect(url_for("authority"))

        flash("Invalid authority login.")
        return redirect(url_for("authority_login"))

    return render_template("authority_login.html")


# --------------------------------------------------
# AUTHORITY LOGOUT
# --------------------------------------------------

@app.route("/authority_logout")
def authority_logout():

    session.clear()

    return redirect(url_for("authority_login"))


# --------------------------------------------------
# AUTHORITY COMPLAINT API
# --------------------------------------------------

@app.route("/api/authority")
def authority_api():

    if "authority_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    # Officers can only access their assigned PIN code.

    pincode = str(
        session.get("authority_pincode", "")
    ).strip()

    requested_pincode = request.args.get(
        "pincode", ""
    ).strip()

    if requested_pincode and requested_pincode != pincode:

        return jsonify({
            "error": "You can only view complaints for your assigned PIN code."
        }), 403

    conn = get_db()

    complaints = conn.execute("""
        SELECT
            complaints.*,
            users.name AS user_name,
            users.email AS user_email
        FROM complaints
        JOIN users
            ON complaints.user_id = users.id
        WHERE complaints.pincode = ?
        ORDER BY complaints.id DESC
    """, (pincode,)).fetchall()

    conn.close()

    result = []

    for complaint in complaints:

        result.append({
            "complaint_id": complaint["complaint_id"],
            "user_name": complaint["reporter_name"] or complaint["user_name"],
            "user_email": complaint["reporter_email"] or complaint["user_email"],
            "category": complaint["category"],
            "description": complaint["description"],
            "location": complaint["location"],
            "city": complaint["city"],
            "district": complaint["district"],
            "state": complaint["state"],
            "pincode": complaint["pincode"],
            "installation": complaint["installation"],
            "status": complaint["status"],
            "created_at": complaint["created_at"]
        })

    return jsonify({
        "pincode": pincode,
        "complaints": result
    })


# --------------------------------------------------
# STRAY ANIMAL COMPLAINTS FOR AUTHORITY
# --------------------------------------------------

@app.route("/api/authority/animal_complaints")
def authority_animal_complaints():

    if "authority_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    pincode = str(
        session.get("authority_pincode", "")
    ).strip()

    conn = get_db()

    try:

        complaints = conn.execute("""
            SELECT
                animal_complaints.*,
                users.name AS user_name,
                users.email AS user_email
            FROM animal_complaints
            JOIN users
                ON animal_complaints.user_id = users.id
            WHERE animal_complaints.pincode = ?
            ORDER BY animal_complaints.id DESC
        """, (pincode,)).fetchall()

        result = []

        for complaint in complaints:

            result.append({
                "complaint_id": complaint["complaint_id"],
                "user_name": complaint["user_name"],
                "user_email": complaint["user_email"],
                "animal_type": complaint["animal_type"],
                "animal_condition": complaint["animal_condition"],
                "animal_count": complaint["animal_count"],
                "location": complaint["location"],
                "city": complaint["city"],
                "district": complaint["district"],
                "pincode": complaint["pincode"],
                "photo": complaint["photo"],
                "description": complaint["description"],
                "status": complaint["status"],
                "created_at": complaint["created_at"]
            })

        return jsonify({
            "pincode": pincode,
            "animal_complaints": result
        })

    finally:
        conn.close()

# --------------------------------------------------
# UPDATE COMPLAINT STATUS
# --------------------------------------------------

@app.route("/api/authority/update_status", methods=["POST"])
def update_status():

    if "authority_id" not in session:
        return jsonify({"error": "Unauthorized"}), 401

    data = request.get_json(silent=True) or {}

    complaint_id = data.get("complaint_id", "")
    status = data.get("status", "")

    allowed_status = [
        "Submitted",
        "In Progress",
        "Resolved"
    ]

    if not complaint_id or status not in allowed_status:

        return jsonify({
            "error": "Invalid complaint ID or status."
        }), 400

    conn = get_db()

    result = conn.execute("""
        UPDATE complaints
        SET status = ?
        WHERE complaint_id = ?
          AND pincode = ?
    """, (
        status,
        complaint_id,
        session.get("authority_pincode")
    ))

    conn.commit()
    updated_rows = result.rowcount

    conn.close()

    if updated_rows == 0:

        return jsonify({
            "error": "Complaint not found for your assigned PIN code."
        }), 404

    return jsonify({
        "success": True,
        "message": "Complaint status updated successfully."
    })



# --------------------------------------------------
# PHOTO EVIDENCE - NORMAL + STRAY ANIMAL COMPLAINTS
# --------------------------------------------------

@app.route("/photo-evidence")
def photo_evidence():

    if "user_id" not in session:
        return redirect(url_for("login"))

    conn = get_db()

    try:

        complaints = conn.execute("""
            SELECT
                complaint_id,
                category,
                location,
                photo,
                status,
                created_at,
                'Normal' AS complaint_type
            FROM complaints
            WHERE user_id = ?
              AND photo IS NOT NULL
              AND photo != ''

            UNION ALL

            SELECT
                complaint_id,
                animal_type AS category,
                location,
                photo,
                status,
                created_at,
                'Stray Animal' AS complaint_type
            FROM animal_complaints
            WHERE user_id = ?
              AND photo IS NOT NULL
              AND photo != ''

            UNION ALL

            SELECT
                complaint_id,
                infrastructure_type AS category,
                location,
                photo,
                status,
                created_at,
                'Infrastructure' AS complaint_type
            FROM infrastructure_complaints
            WHERE user_id = ?
              AND photo IS NOT NULL
              AND photo != ''

            UNION ALL

            SELECT
                complaint_id,
                installation_type AS category,
                location,
                photo,
                status,
                created_at,
                'Installation' AS complaint_type
            FROM installation_requests
            WHERE user_id = ?
              AND photo IS NOT NULL
              AND photo != ''

            ORDER BY created_at DESC
        """, (
            session["user_id"],
            session["user_id"],
            session["user_id"],
            session["user_id"]
        )).fetchall()

    finally:
        conn.close()

    return render_template(
        "photo.html",
        complaints=complaints
    )



# --------------------------------------------------
# USER DASHBOARD
# --------------------------------------------------

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:
        return redirect(url_for("login"))

    user_id = session["user_id"]

    conn = get_db()

    all_complaints = conn.execute("""
        SELECT complaint_id, category, location, status, created_at
        FROM complaints
        WHERE user_id = ?

        UNION ALL

        SELECT complaint_id, animal_type AS category,
               location, status, created_at
        FROM animal_complaints
        WHERE user_id = ?

        UNION ALL

        SELECT complaint_id, infrastructure_type AS category,
               location, status, created_at
        FROM infrastructure_complaints
        WHERE user_id = ?

        UNION ALL

        SELECT complaint_id, installation_type AS category,
               location, status, created_at
        FROM installation_requests
        WHERE user_id = ?

        ORDER BY created_at DESC
    """, (user_id, user_id, user_id, user_id)).fetchall()

    conn.close()

    total_complaints = len(all_complaints)

    pending_complaints = sum(
        1 for c in all_complaints
        if (c["status"] or "").strip().lower()
        in ["submitted", "pending", "assigned"]
    )

    in_progress_complaints = sum(
        1 for c in all_complaints
        if (c["status"] or "").strip().lower() == "in progress"
    )

    resolved_complaints = sum(
        1 for c in all_complaints
        if (c["status"] or "").strip().lower() == "resolved"
    )

    recent_complaints = all_complaints[:10]

    return render_template(
        "dashboard.html",
        total_complaints=total_complaints,
        pending_complaints=pending_complaints,
        in_progress_complaints=in_progress_complaints,
        resolved_complaints=resolved_complaints,
        recent_complaints=recent_complaints
    )


# --------------------------------------------------
# START APPLICATION
# --------------------------------------------------

create_database()

if __name__ == "__main__":
    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )