
from flask import Flask, render_template, request, redirect, session, flash
from werkzeug.security import generate_password_hash, check_password_hash
import sqlite3

app = Flask(__name__)
app.secret_key = "dormitory_secret_key_2026"

DATABASE = "dormitory.db"


# DATABASE CONNECTION
def get_db():
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


# DATABASE INITIALIZATION
def init_db():
    db = get_db()

    db.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            fullname TEXT NOT NULL,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'student'
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS rooms (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            room_number TEXT NOT NULL,
            capacity INTEGER NOT NULL,
            occupied INTEGER DEFAULT 0
        )
    """)

    db.execute("""
        CREATE TABLE IF NOT EXISTS applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            room_id INTEGER NOT NULL,
            status TEXT DEFAULT 'Pending',
            FOREIGN KEY(user_id) REFERENCES users(id),
            FOREIGN KEY(room_id) REFERENCES rooms(id)
        )
    """)

    count = db.execute(
        "SELECT COUNT(*) FROM rooms"
    ).fetchone()[0]

    if count == 0:
        rooms = [
            ("101", 4, 0),
            ("102", 4, 0),
            ("103", 3, 0),
            ("201", 4, 0),
            ("202", 3, 0),
            ("203", 2, 0)
        ]

        db.executemany(
            "INSERT INTO rooms (room_number, capacity, occupied) VALUES (?, ?, ?)",
            rooms
        )

    db.commit()
    db.close()


# HOME PAGE
@app.route("/")
def index():
    if session.get("role") == "admin":
        return redirect("/admin")

    if session.get("role") == "student":
        return redirect("/student-dashboard")

    return render_template("index.html")


# REGISTER
@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        fullname = request.form.get("fullname", "").strip()
        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        if not fullname or not username or not password:
            flash("Barcha maydonlarni to'ldiring!")
            return redirect("/register")

        db = get_db()

        try:
            hashed_password = generate_password_hash(password)

            db.execute("""
                INSERT INTO users (fullname, username, password)
                VALUES (?, ?, ?)
            """, (fullname, username, hashed_password))

            db.commit()

            flash("Ro'yxatdan muvaffaqiyatli o'tdingiz!")
            return redirect("/login")

        except sqlite3.IntegrityError:
            flash("Bu username allaqachon mavjud!")
            return redirect("/register")

        finally:
            db.close()

    return render_template("register.html")


# LOGIN
@app.route("/login", methods=["GET", "POST"])
def login():

    if request.method == "POST":

        username = request.form.get("username", "").strip()
        password = request.form.get("password", "")

        db = get_db()

        user = db.execute(
            "SELECT * FROM users WHERE username = ?",
            (username,)
        ).fetchone()

        db.close()

        if user and check_password_hash(user["password"], password):

            session["user_id"] = user["id"]
            session["fullname"] = user["fullname"]
            session["role"] = user["role"]

            if user["role"] == "admin":
                return redirect("/admin")

            return redirect("/student-dashboard")

        flash("Login yoki parol noto'g'ri!")

    return render_template("login.html")


# LOGOUT
@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")


# ROOMS PAGE
@app.route("/rooms")
def rooms():

    db = get_db()

    all_rooms = db.execute(
        "SELECT * FROM rooms ORDER BY room_number"
    ).fetchall()

    db.close()

    return render_template("rooms.html", rooms=all_rooms)


# APPLY FOR ROOM
@app.route("/apply/<int:room_id>", methods=["POST"])
def apply(room_id):

    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "student":
        flash("Faqat talabalar ariza yuborishi mumkin!")
        return redirect("/rooms")

    db = get_db()

    room = db.execute(
        "SELECT * FROM rooms WHERE id = ?",
        (room_id,)
    ).fetchone()

    if room is None or room["occupied"] >= room["capacity"]:
        db.close()
        flash("Bu xonada bo'sh joy yo'q!")
        return redirect("/rooms")

    existing = db.execute("""
        SELECT id FROM applications
        WHERE user_id = ?
        AND status IN ('Pending', 'Approved')
    """, (session["user_id"],)).fetchone()

    if existing:
        db.close()
        flash("Sizda faol ariza mavjud!")
        return redirect("/rooms")

    db.execute("""
        INSERT INTO applications (user_id, room_id)
        VALUES (?, ?)
    """, (session["user_id"], room_id))

    db.commit()
    db.close()

    flash("Arizangiz yuborildi!")

    return redirect("/my-applications")


# MY APPLICATIONS
@app.route("/my-applications")
def my_applications():

    if "user_id" not in session:
        return redirect("/login")

    db = get_db()

    applications = db.execute("""
        SELECT
            applications.id,
            rooms.room_number,
            applications.status
        FROM applications
        JOIN rooms ON applications.room_id = rooms.id
        WHERE applications.user_id = ?
        ORDER BY applications.id DESC
    """, (session["user_id"],)).fetchall()

    db.close()

    return render_template(
        "my_applications.html",
        applications=applications
    )


# STUDENT DASHBOARD
@app.route("/student-dashboard")
def student_dashboard():

    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "student":
        return redirect("/admin")

    db = get_db()

    student = db.execute("""
        SELECT id, fullname, username
        FROM users
        WHERE id = ?
    """, (session["user_id"],)).fetchone()

    applications = db.execute("""
        SELECT
            applications.id,
            applications.status,
            rooms.room_number
        FROM applications
        JOIN rooms ON applications.room_id = rooms.id
        WHERE applications.user_id = ?
        ORDER BY applications.id DESC
    """, (session["user_id"],)).fetchall()

    approved_room = db.execute("""
        SELECT rooms.room_number
        FROM applications
        JOIN rooms ON applications.room_id = rooms.id
        WHERE applications.user_id = ?
        AND applications.status = 'Approved'
        ORDER BY applications.id DESC
        LIMIT 1
    """, (session["user_id"],)).fetchone()

    total_applications = len(applications)

    approved_count = sum(
        1 for application in applications
        if application["status"] == "Approved"
    )

    pending_count = sum(
        1 for application in applications
        if application["status"] == "Pending"
    )

    rejected_count = sum(
        1 for application in applications
        if application["status"] == "Rejected"
    )

    db.close()

    return render_template(
        "student_dashboard.html",
        student=student,
        applications=applications,
        approved_room=approved_room,
        total_applications=total_applications,
        approved_count=approved_count,
        pending_count=pending_count,
        rejected_count=rejected_count
    )


# ADMIN DASHBOARD
@app.route("/admin")
def admin():

    if session.get("role") != "admin":
        flash("Bu sahifa faqat administrator uchun!")
        return redirect("/")

    db = get_db()

    applications = db.execute("""
        SELECT
            applications.id,
            users.fullname,
            rooms.room_number,
            applications.status
        FROM applications
        JOIN users ON applications.user_id = users.id
        JOIN rooms ON applications.room_id = rooms.id
        ORDER BY applications.id DESC
    """).fetchall()

    total_students = db.execute("""
        SELECT COUNT(*) FROM users
        WHERE role = 'student'
    """).fetchone()[0]

    total_rooms = db.execute(
        "SELECT COUNT(*) FROM rooms"
    ).fetchone()[0]

    free_places = db.execute("""
        SELECT COALESCE(SUM(capacity - occupied), 0)
        FROM rooms
    """).fetchone()[0]

    total_applications = db.execute(
        "SELECT COUNT(*) FROM applications"
    ).fetchone()[0]

    approved_applications = db.execute("""
        SELECT COUNT(*) FROM applications
        WHERE status = 'Approved'
    """).fetchone()[0]

    pending_applications = db.execute("""
        SELECT COUNT(*) FROM applications
        WHERE status = 'Pending'
    """).fetchone()[0]

    db.close()

    return render_template(
        "admin.html",
        applications=applications,
        total_students=total_students,
        total_rooms=total_rooms,
        free_places=free_places,
        total_applications=total_applications,
        approved_applications=approved_applications,
        pending_applications=pending_applications
    )


# ADMIN STUDENTS
@app.route("/admin/students")
def admin_students():

    if session.get("role") != "admin":
        return redirect("/")

    search = request.args.get("search", "").strip()

    db = get_db()

    students = db.execute("""
        SELECT id, fullname, username
        FROM users
        WHERE role = 'student'
        AND (fullname LIKE ? OR username LIKE ?)
        ORDER BY id DESC
    """, (f"%{search}%", f"%{search}%")).fetchall()

    db.close()

    return render_template(
        "admin_students.html",
        students=students,
        search=search
    )


# STUDENT PROFILE EDIT
@app.route("/admin/students/<int:user_id>", methods=["GET", "POST"])
def student_detail(user_id):

    if session.get("role") != "admin":
        return redirect("/")

    db = get_db()

    student = db.execute("""
        SELECT id, fullname, username
        FROM users
        WHERE id = ? AND role = 'student'
    """, (user_id,)).fetchone()

    if student is None:
        db.close()
        flash("Talaba topilmadi!")
        return redirect("/admin/students")

    if request.method == "POST":

        fullname = request.form.get("fullname", "").strip()
        username = request.form.get("username", "").strip()

        if not fullname or not username:
            db.close()
            flash("Barcha maydonlarni to'ldiring!")
            return redirect(f"/admin/students/{user_id}")

        try:
            db.execute("""
                UPDATE users
                SET fullname = ?, username = ?
                WHERE id = ? AND role = 'student'
            """, (fullname, username, user_id))

            db.commit()
            flash("Talaba ma'lumotlari yangilandi!")

        except sqlite3.IntegrityError:
            flash("Bu username boshqa foydalanuvchida mavjud!")

        db.close()

        return redirect(f"/admin/students/{user_id}")

    db.close()

    return render_template(
        "admin_student_detail.html",
        student=student
    )


# DELETE STUDENT
@app.route("/admin/students/delete/<int:user_id>", methods=["POST"])
def delete_student(user_id):

    if session.get("role") != "admin":
        return redirect("/")

    db = get_db()

    student = db.execute("""
        SELECT id FROM users
        WHERE id = ? AND role = 'student'
    """, (user_id,)).fetchone()

    if student:

        applications = db.execute("""
            SELECT room_id
            FROM applications
            WHERE user_id = ? AND status = 'Approved'
        """, (user_id,)).fetchall()

        for application in applications:
            db.execute("""
                UPDATE rooms
                SET occupied = MAX(occupied - 1, 0)
                WHERE id = ?
            """, (application["room_id"],))

        db.execute(
            "DELETE FROM applications WHERE user_id = ?",
            (user_id,)
        )

        db.execute(
            "DELETE FROM users WHERE id = ? AND role = 'student'",
            (user_id,)
        )

        db.commit()

        flash("Talaba muvaffaqiyatli o'chirildi!")

    else:
        flash("Talaba topilmadi!")

    db.close()

    return redirect("/admin/students")


# ADMIN ROOMS
@app.route("/admin/rooms", methods=["GET", "POST"])
def admin_rooms():

    if session.get("role") != "admin":
        return redirect("/")

    db = get_db()

    if request.method == "POST":

        room_number = request.form.get("room_number", "").strip()
        capacity = request.form.get("capacity", "").strip()

        if not room_number or not capacity:
            flash("Barcha maydonlarni to'ldiring!")

        else:
            try:
                capacity = int(capacity)

                if capacity <= 0:
                    flash("Xona sig'imi 0 dan katta bo'lishi kerak!")

                else:
                    exists = db.execute("""
                        SELECT id FROM rooms
                        WHERE room_number = ?
                    """, (room_number,)).fetchone()

                    if exists:
                        flash("Bu xona raqami mavjud!")

                    else:
                        db.execute("""
                            INSERT INTO rooms
                            (room_number, capacity, occupied)
                            VALUES (?, ?, 0)
                        """, (room_number, capacity))

                        db.commit()
                        flash("Yangi xona qo'shildi!")

            except ValueError:
                flash("Xona sig'imi butun son bo'lishi kerak!")

    rooms = db.execute("""
        SELECT * FROM rooms
        ORDER BY room_number
    """).fetchall()

    db.close()

    return render_template(
        "admin_rooms.html",
        rooms=rooms
    )


# UPDATE ROOM
@app.route("/admin/rooms/update/<int:room_id>", methods=["POST"])
def update_room(room_id):

    if session.get("role") != "admin":
        return redirect("/")

    room_number = request.form.get("room_number", "").strip()
    capacity = request.form.get("capacity", "").strip()

    db = get_db()

    room = db.execute(
        "SELECT * FROM rooms WHERE id = ?",
        (room_id,)
    ).fetchone()

    if room is None:
        db.close()
        flash("Xona topilmadi!")
        return redirect("/admin/rooms")

    try:
        capacity = int(capacity)

        if not room_number or capacity <= 0:
            flash("Ma'lumotlarni to'g'ri kiriting!")

        elif capacity < room["occupied"]:
            flash("Sig'im band joylar sonidan kam bo'lishi mumkin emas!")

        else:
            exists = db.execute("""
                SELECT id FROM rooms
                WHERE room_number = ? AND id != ?
            """, (room_number, room_id)).fetchone()

            if exists:
                flash("Bu xona raqami boshqa xonada mavjud!")

            else:
                db.execute("""
                    UPDATE rooms
                    SET room_number = ?, capacity = ?
                    WHERE id = ?
                """, (room_number, capacity, room_id))

                db.commit()
                flash("Xona ma'lumotlari yangilandi!")

    except ValueError:
        flash("Sig'imni butun son bilan kiriting!")

    db.close()

    return redirect("/admin/rooms")


# DELETE ROOM
@app.route("/admin/rooms/delete/<int:room_id>", methods=["POST"])
def delete_room(room_id):

    if session.get("role") != "admin":
        return redirect("/")

    db = get_db()

    room = db.execute(
        "SELECT * FROM rooms WHERE id = ?",
        (room_id,)
    ).fetchone()

    if room is None:
        flash("Xona topilmadi!")

    else:
        applications = db.execute("""
            SELECT id FROM applications
            WHERE room_id = ?
        """, (room_id,)).fetchone()

        if room["occupied"] > 0 or applications:
            flash("Bu xonani o'chirib bo'lmaydi: unga arizalar bog'langan!")

        else:
            db.execute(
                "DELETE FROM rooms WHERE id = ?",
                (room_id,)
            )

            db.commit()
            flash("Xona muvaffaqiyatli o'chirildi!")

    db.close()

    return redirect("/admin/rooms")


# APPROVE OR REJECT APPLICATION
@app.route("/admin/update/<int:application_id>/<status>", methods=["POST"])
def update_application(application_id, status):

    if session.get("role") != "admin":
        return redirect("/")

    if status not in ["Approved", "Rejected"]:
        return redirect("/admin")

    db = get_db()

    application = db.execute(
        "SELECT * FROM applications WHERE id = ?",
        (application_id,)
    ).fetchone()

    if application and application["status"] == "Pending":

        if status == "Approved":

            room = db.execute(
                "SELECT * FROM rooms WHERE id = ?",
                (application["room_id"],)
            ).fetchone()

            if room and room["occupied"] < room["capacity"]:

                db.execute("""
                    UPDATE rooms
                    SET occupied = occupied + 1
                    WHERE id = ?
                """, (application["room_id"],))

                db.execute("""
                    UPDATE applications
                    SET status = ?
                    WHERE id = ?
                """, (status, application_id))

            else:
                flash("Xonada bo'sh joy qolmagan!")

        else:
            db.execute("""
                UPDATE applications
                SET status = ?
                WHERE id = ?
            """, (status, application_id))

    db.commit()
    db.close()

    return redirect("/admin")

@app.route("/student-profile", methods=["GET", "POST"])
def student_profile():
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "student":
        return redirect("/admin")

    db = get_db()

    if request.method == "POST":
        fullname = request.form.get("fullname", "").strip()
        username = request.form.get("username", "").strip()

        if not fullname or not username:
            flash("Barcha maydonlarni to'ldiring!")
        else:
            existing = db.execute(
                "SELECT id FROM users WHERE username = ? AND id != ?",
                (username, session["user_id"])
            ).fetchone()

            if existing:
                flash("Bu username boshqa foydalanuvchida mavjud!")
            else:
                db.execute(
                    "UPDATE users SET fullname = ?, username = ? WHERE id = ?",
                    (fullname, username, session["user_id"])
                )
                db.commit()

                session["fullname"] = fullname
                flash("Profil muvaffaqiyatli yangilandi!")
                db.close()
                return redirect("/student-dashboard")

    student = db.execute(
        "SELECT id, fullname, username FROM users WHERE id = ?",
        (session["user_id"],)
    ).fetchone()

    db.close()

    return render_template("student_profile.html", student=student)

@app.route("/change-password", methods=["GET", "POST"])
def change_password():
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "student":
        return redirect("/admin")

    if request.method == "POST":
        old_password = request.form.get("old_password", "")
        new_password = request.form.get("new_password", "")
        confirm_password = request.form.get("confirm_password", "")

        db = get_db()

        user = db.execute(
            "SELECT password FROM users WHERE id = ?",
            (session["user_id"],)
        ).fetchone()

        if not user or not check_password_hash(user["password"], old_password):
            flash("Eski parol noto'g'ri!")
        elif len(new_password) < 8:
            flash("Yangi parol kamida 8 ta belgidan iborat bo'lishi kerak!")
        elif new_password != confirm_password:
            flash("Yangi parollar bir xil emas!")
        else:
            hashed_password = generate_password_hash(new_password)

            db.execute(
                "UPDATE users SET password = ? WHERE id = ?",
                (hashed_password, session["user_id"])
            )
            db.commit()

            db.close()
            flash("Parolingiz muvaffaqiyatli o'zgartirildi!")
            return redirect("/student-dashboard")

        db.close()

    return render_template("change_password.html")



# RUN APPLICATION
if __name__ == "__main__":
    init_db()
    app.run(debug=True)
