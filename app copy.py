from flask import (
    Flask,
    render_template,
    request,
    redirect,
    url_for,
    session,
    flash
)

import sqlite3
import os
from datetime import datetime


app = Flask(__name__)

app.secret_key = "cleantrack_secret_key"

DATABASE = "cleantrack.db"


UPLOAD_FOLDER = "static/uploads"

app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER


os.makedirs(UPLOAD_FOLDER, exist_ok=True)



# =====================================================
# DATABASE
# =====================================================

def get_db():

    conn = sqlite3.connect(DATABASE)

    conn.row_factory = sqlite3.Row

    return conn



def create_database():

    conn = get_db()


    # USERS

    conn.execute("""
        CREATE TABLE IF NOT EXISTS users (

            id INTEGER PRIMARY KEY AUTOINCREMENT,

            name TEXT NOT NULL,

            email TEXT UNIQUE NOT NULL,

            password TEXT NOT NULL

        )
    """)


    # COMPLAINTS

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

            created_at TEXT

        )
    """)


    # AUTHORITY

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


    conn.commit()


    # -------------------------------------------------
    # ADD MISSING COLUMNS TO OLD DATABASE
    # -------------------------------------------------

    columns = conn.execute(
        "PRAGMA table_info(complaints)"
    ).fetchall()


    existing_columns = [
        column["name"]
        for column in columns
    ]


    new_columns = {

        "district": "TEXT",

        "state": "TEXT",

        "country": "TEXT",

        "latitude": "TEXT",

        "longitude": "TEXT",

        "photo": "TEXT",

        "installation": "TEXT"

    }


    for column, data_type in new_columns.items():

        if column not in existing_columns:

            conn.execute(
                f"ALTER TABLE complaints ADD COLUMN {column} {data_type}"
            )


    conn.commit()


    conn.close()



# =====================================================
# HOME
# =====================================================

@app.route("/")
def home():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    return render_template(
        "index.html"
    )



# =====================================================
# REGISTER
# =====================================================

@app.route(
    "/register",
    methods=["GET", "POST"]
)
def register():

    if request.method == "POST":

        name = request.form["name"]

        email = request.form["email"]

        password = request.form["password"]

        confirm_password = request.form["confirm_password"]


        if password != confirm_password:

            return "Passwords do not match."


        conn = get_db()


        try:

            conn.execute("""
                INSERT INTO users
                (name, email, password)

                VALUES (?, ?, ?)
            """, (
                name,
                email,
                password
            ))


            conn.commit()

            conn.close()


            return redirect(
                url_for("login")
            )


        except sqlite3.IntegrityError:

            conn.close()

            return "This email is already registered."


    return render_template(
        "register.html"
    )



# =====================================================
# LOGIN
# =====================================================

@app.route(
    "/login",
    methods=["GET", "POST"]
)
def login():

    if request.method == "POST":

        email = request.form["email"]

        password = request.form["password"]


        conn = get_db()


        user = conn.execute("""
            SELECT *

            FROM users

            WHERE email = ?

            AND password = ?
        """, (
            email,
            password
        )).fetchone()


        conn.close()


        if user:

            session["user_id"] = user["id"]

            session["user_name"] = user["name"]

            session["user_email"] = user["email"]


            return redirect(
                url_for("home")
            )


        return "Invalid email or password."


    return render_template(
        "login.html"
    )



# =====================================================
# LOGOUT
# =====================================================

@app.route("/logout")
def logout():

    session.clear()

    return redirect(
        url_for("login")
    )



# =====================================================
# REPORT PAGE
# =====================================================

@app.route("/report")
def report():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )


    return render_template(
        "report.html"
    )



# =====================================================
# SUBMIT COMPLAINT
# =====================================================

@app.route(
    "/submit_complaint",
    methods=["POST"]
)
def submit_complaint():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )


    category = request.form.get(
        "issue_type"
    )


    description = request.form.get(
        "description"
    )


    location = request.form.get(
        "location"
    )


    city = request.form.get(
        "city"
    )


    district = request.form.get(
        "district"
    )


    state = request.form.get(
        "state"
    )


    country = request.form.get(
        "country"
    )


    pincode = request.form.get(
        "pincode"
    )


    latitude = request.form.get(
        "latitude"
    )


    longitude = request.form.get(
        "longitude"
    )


    installation_list = request.form.getlist(
        "installation"
    )


    installation = ", ".join(
        installation_list
    )


    # -------------------------------------------------
    # COMPLAINT ID
    # -------------------------------------------------

    complaint_id = (
        "CT"
        +
        datetime.now().strftime(
            "%Y%m%d%H%M%S"
        )
    )


    # -------------------------------------------------
    # PHOTO
    # -------------------------------------------------

    photo_name = ""


    photo = request.files.get(
        "photo"
    )


    if photo and photo.filename:

        photo_name = (
            complaint_id
            +
            "_"
            +
            photo.filename
        )


        photo_path = os.path.join(
            app.config["UPLOAD_FOLDER"],
            photo_name
        )


        photo.save(photo_path)



    # -------------------------------------------------
    # SAVE COMPLAINT
    # -------------------------------------------------

    conn = get_db()


    conn.execute("""
        INSERT INTO complaints
        (
            complaint_id,
            user_id,
            category,
            description,
            location,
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
            created_at
        )

        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)

    """, (

        complaint_id,

        session["user_id"],

        category,

        description,

        location,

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

        datetime.now().strftime(
            "%Y-%m-%d %H:%M:%S"
        )

    ))


    conn.commit()

    conn.close()


    return redirect(
        url_for(
            "success",
            complaint_id=complaint_id
        )
    )



# =====================================================
# SUCCESS
# =====================================================

@app.route("/success")
def success():

    complaint_id = request.args.get(
        "complaint_id"
    )


    return render_template(
        "success.html",
        complaint_id=complaint_id
    )



# =====================================================
# TRACK
# =====================================================

@app.route("/track")
def track():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )


    keyword = request.args.get(
        "keyword",
        ""
    )


    conn = get_db()


    if keyword:

        complaints = conn.execute("""
            SELECT *

            FROM complaints

            WHERE user_id = ?

            AND (

                complaint_id LIKE ?

                OR city LIKE ?

                OR pincode LIKE ?

                OR category LIKE ?

                OR location LIKE ?

            )

            ORDER BY id DESC

        """, (

            session["user_id"],

            "%" + keyword + "%",

            "%" + keyword + "%",

            "%" + keyword + "%",

            "%" + keyword + "%",

            "%" + keyword + "%"

        )).fetchall()


    else:

        complaints = conn.execute("""
            SELECT *

            FROM complaints

            WHERE user_id = ?

            ORDER BY id DESC

        """, (
            session["user_id"],
        )).fetchall()


    conn.close()


    return render_template(
        "track.html",
        complaints=complaints
    )



# =====================================================
# ABOUT
# =====================================================

@app.route("/about")
def about():

    return render_template(
        "about.html"
    )



# =====================================================
# LOCATION
# =====================================================

@app.route("/location")
def location():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )


    return render_template(
        "location.html"
    )



# =====================================================
# AUTHORITY PAGE
# =====================================================

@app.route("/authority")
def authority():

    if "authority_id" not in session:

        return redirect(
            url_for("authority_login")
        )


    return render_template(
        "authority.html"
    )



# =====================================================
# AUTHORITY LOGIN
# =====================================================

@app.route(
    "/authority_login",
    methods=["GET", "POST"]
)
def authority_login():

    if request.method == "POST":

        email = request.form["email"]

        password = request.form["password"]


        conn = get_db()


        authority = conn.execute("""
            SELECT *

            FROM authorities

            WHERE email = ?

            AND password = ?
        """, (
            email,
            password
        )).fetchone()


        conn.close()


        if authority:

            session["authority_id"] = authority["id"]

            session["authority_name"] = authority["name"]

            session["authority_pincode"] = authority["pincode"]

            session["authority_department"] = authority["department"]


            return redirect(
                url_for("authority")
            )


        return "Invalid authority login."


    return render_template(
        "authority_login.html"
    )



# =====================================================
# AUTHORITY LOGOUT
# =====================================================

@app.route("/authority_logout")
def authority_logout():

    session.pop(
        "authority_id",
        None
    )

    session.pop(
        "authority_name",
        None
    )

    session.pop(
        "authority_pincode",
        None
    )

    session.pop(
        "authority_department",
        None
    )


    return redirect(
        url_for("authority_login")
    )



# =====================================================
# AUTHORITY COMPLAINTS
# =====================================================

@app.route("/api/authority")
def authority_api():

    if "authority_id" not in session:

        return {
            "error": "Unauthorized"
        }, 401


    pincode = request.args.get(
        "pincode"
    )


    if not pincode:

        pincode = session.get(
            "authority_pincode"
        )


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

    """, (
        pincode,
    )).fetchall()


    conn.close()


    result = []


    for complaint in complaints:

        result.append({

            "complaint_id":
                complaint["complaint_id"],

            "user_name":
                complaint["user_name"],

            "user_email":
                complaint["user_email"],

            "category":
                complaint["category"],

            "description":
                complaint["description"],

            "location":
                complaint["location"],

            "city":
                complaint["city"],

            "district":
                complaint["district"],

            "state":
                complaint["state"],

            "pincode":
                complaint["pincode"],

            "installation":
                complaint["installation"],

            "status":
                complaint["status"],

            "created_at":
                complaint["created_at"]

        })


    return {
        "pincode": pincode,
        "complaints": result
    }



# =====================================================
# UPDATE COMPLAINT STATUS
# =====================================================

@app.route(
    "/api/authority/update_status",
    methods=["POST"]
)
def update_status():

    if "authority_id" not in session:

        return {
            "error": "Unauthorized"
        }, 401


    data = request.get_json()


    complaint_id = data.get(
        "complaint_id"
    )


    status = data.get(
        "status"
    )


    allowed_status = [

        "Submitted",

        "In Progress",

        "Resolved"

    ]


    if status not in allowed_status:

        return {
            "error": "Invalid status"
        }, 400


    conn = get_db()


    conn.execute("""
        UPDATE complaints

        SET status = ?

        WHERE complaint_id = ?

        AND pincode = ?

    """, (

        status,

        complaint_id,

        session.get(
            "authority_pincode"
        )

    ))


    conn.commit()

    conn.close()


    return {
        "success": True
    }



# =====================================================
# START APPLICATION
# =====================================================

if __name__ == "__main__":

    create_database()

    app.run(
        debug=True,
        host="127.0.0.1",
        port=5000
    )