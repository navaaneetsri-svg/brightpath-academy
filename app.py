
import csv
import io
import os
from flask import redirect, session
from flask import Flask, make_response, render_template, request, jsonify
import sqlite3
import re

app = Flask(__name__)
DATABASE = os.path.join(app.root_path, "enquiries.db")

app.secret_key = "change-this-to-a-long-random-secret"
ADMIN_USERNAME = "admin"
ADMIN_PASSWORD = "BrightPath@123"


# Create the database and enquiries table
def init_db():
    connection = sqlite3.connect(DATABASE)

    connection.execute("""
        CREATE TABLE IF NOT EXISTS enquiries (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT NOT NULL,
            phone TEXT,
            course TEXT,
            message TEXT
        )
    """)

    connection.commit()
    connection.close()


init_db()


# Display the website
@app.route("/")
def home():
    return render_template("index.html")


# Receive and save enquiry form submissions
@app.route("/submit-enquiry", methods=["POST"])
def submit_enquiry():
    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    email = str(data.get("email", "")).strip()
    phone = str(data.get("phone", "")).strip()
    course = str(data.get("course", "")).strip()
    message = str(data.get("message", "")).strip()

    if not name or not email:
        return jsonify({
            "success": False,
            "message": "Please enter your name and email."
        }), 400

    if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", email):
        return jsonify({
            "success": False,
            "message": "Please enter a valid email address."
        }), 400

    connection = sqlite3.connect(DATABASE)

    connection.execute(
        """INSERT INTO enquiries (name, email, phone, course, message)
           VALUES (?, ?, ?, ?, ?)""",
        (name, email, phone, course, message)
    )

    connection.commit()
    connection.close()

    return jsonify({
        "success": True,
        "message": "Thank you! Your enquiry has been submitted."
    })


# Admin login
@app.route("/admin", methods=["GET", "POST"])
def admin():
    if request.method == "POST":
        username = request.form.get("username", "")
        password = request.form.get("password", "")

        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session["admin_logged_in"] = True
            return redirect("/dashboard")

        return render_template("admin.html", error="Invalid username or password")

    return render_template("admin.html")



# Dashboard with search and course filters
@app.route("/dashboard")
def dashboard():
    if not session.get("admin_logged_in"):
        return redirect("/admin")

    search = request.args.get("search", "").strip()
    selected_course = request.args.get("course", "").strip()

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    courses = connection.execute(
        "SELECT DISTINCT course FROM enquiries "
        "WHERE course IS NOT NULL AND course != '' ORDER BY course"
    ).fetchall()

    sql = "SELECT * FROM enquiries WHERE 1=1"
    params = []

    if search:
        sql += """
            AND (
                name LIKE ? OR email LIKE ?
                OR phone LIKE ? OR message LIKE ?
            )
        """
        term = f"%{search}%"
        params.extend([term, term, term, term])

    if selected_course:
        sql += " AND course = ?"
        params.append(selected_course)

    sql += " ORDER BY id DESC"

    enquiries = connection.execute(sql, params).fetchall()
    connection.close()

    return render_template(
        "dashboard.html",
        enquiries=enquiries,
        courses=courses,
        search=search,
        selected_course=selected_course
    )


# Export matching enquiries as a CSV file
@app.route("/export-csv")
def export_enquiries():
    if not session.get("admin_logged_in"):
        return redirect("/admin")

    search = request.args.get("search", "").strip()
    selected_course = request.args.get("course", "").strip()

    connection = sqlite3.connect(DATABASE)
    connection.row_factory = sqlite3.Row

    sql = "SELECT * FROM enquiries WHERE 1=1"
    params = []

    if search:
        sql += """
            AND (
                name LIKE ? OR email LIKE ?
                OR phone LIKE ? OR message LIKE ?
            )
        """
        term = f"%{search}%"
        params.extend([term, term, term, term])

    if selected_course:
        sql += " AND course = ?"
        params.append(selected_course)

    sql += " ORDER BY id DESC"

    enquiries = connection.execute(sql, params).fetchall()
    connection.close()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow(["ID", "Name", "Email", "Phone", "Course", "Message"])

    def safe_cell(value):
        value = "" if value is None else str(value)
        if value.lstrip().startswith(("=", "+", "-", "@")):
            return "'" + value
        return value

    for item in enquiries:
        writer.writerow([
            safe_cell(item["id"]),
            safe_cell(item["name"]),
            safe_cell(item["email"]),
            safe_cell(item["phone"]),
            safe_cell(item["course"]),
            safe_cell(item["message"])
        ])

    response = make_response(
        "\ufeff" + output.getvalue(),
    )
    response.headers["Content-Type"] = "text/csv; charset=utf-8"
    response.headers["Content-Disposition"] = (
        "attachment; filename=brightpath_enquiries.csv"
    )

    return response


# Admin logout
@app.route("/logout")
def logout():
    session.pop("admin_logged_in", None)
    return redirect("/admin")


init_db()

if __name__ == "__main__":
    app.run(debug=False)
