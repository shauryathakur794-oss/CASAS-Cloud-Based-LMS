
from flask import Flask, render_template, request, redirect, session, flash
from db import get_db_connection
from werkzeug.security import check_password_hash, generate_password_hash
from s3_config import upload_file, generate_download_url
from werkzeug.utils import secure_filename
import os
import uuid

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "casas-lms-secret-key")


@app.route("/")
def home():
    return redirect("/login")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form["email"]
        password = request.form["password"]

        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM users WHERE email = %s",
            (email,)
        )
        user = cursor.fetchone()

        cursor.close()
        db.close()

        if user and check_password_hash(user["password_hash"], password):
            session["user_id"] = user["id"]
            session["name"] = user["name"]
            session["role"] = user["role"]
            return redirect("/dashboard")

        return render_template(
            "login.html",
            error="Invalid email or password"
        )

    return render_template("login.html")


@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        if len(password) < 8:
            return render_template(
                "register.html",
                error="Password must contain at least 8 characters."
            )

        password_hash = generate_password_hash(password)

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )
        existing_user = cursor.fetchone()

        if existing_user:
            cursor.close()
            db.close()
            return render_template(
                "register.html",
                error="Email already registered!"
            )

        cursor.execute(
            """
            INSERT INTO users (name, email, password_hash, role)
            VALUES (%s, %s, %s, %s)
            """,
            (name, email, password_hash, "student")
        )

        db.commit()
        cursor.close()
        db.close()

        return render_template(
            "register.html",
            success="Registration successful! You can now login."
        )

    return render_template("register.html")


@app.route("/dashboard")
def dashboard():
    if "user_id" not in session:
        return redirect("/login")

    courses = []
    enrolled_courses = []

    if session["role"] == "student":
        db = get_db_connection()
        cursor = db.cursor(dictionary=True)

        cursor.execute(
            "SELECT * FROM courses ORDER BY id"
        )
        courses = cursor.fetchall()

        cursor.execute(
            """
            SELECT courses.id, courses.course_name,
                   courses.description, enrollments.enrolled_at
            FROM enrollments
            JOIN courses ON enrollments.course_id = courses.id
            WHERE enrollments.student_id = %s
            ORDER BY enrollments.enrolled_at DESC
            """,
            (session["user_id"],)
        )
        enrolled_courses = cursor.fetchall()

        cursor.close()
        db.close()

    return render_template(
        "dashboard.html",
        name=session["name"],
        role=session["role"],
        courses=courses,
        enrolled_courses=enrolled_courses
    )


@app.route("/admin/student-performance")
def student_performance():
    if "user_id" not in session:
        return redirect("/login")

    if session.get("role") != "admin":
        return redirect("/dashboard")

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute("""
        SELECT
            users.name AS student_name,
            users.email,
            courses.course_name,
            assignments.title AS assignment_title,
            submissions.submitted_at,
            marks.score,
            marks.feedback
        FROM users
        JOIN enrollments
            ON users.id = enrollments.student_id
        JOIN courses
            ON enrollments.course_id = courses.id
        LEFT JOIN assignments
            ON courses.id = assignments.course_id
        LEFT JOIN submissions
            ON assignments.id = submissions.assignment_id
            AND users.id = submissions.student_id
        LEFT JOIN marks
            ON submissions.id = marks.submission_id
        WHERE users.role = 'student'
        ORDER BY users.name, courses.course_name,
                 assignments.title
    """)

    performance = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "student_performance.html",
        performance=performance,
        name=session["name"]
    )

@app.route("/enroll/<int:course_id>", methods=["POST"])
def enroll(course_id):
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "student":
        return "Access Denied", 403

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    try:
        cursor.execute(
            "SELECT id FROM courses WHERE id = %s",
            (course_id,)
        )
        course = cursor.fetchone()

        if not course:
            flash("Course not found.")
            return redirect("/dashboard")

        cursor.execute(
            """
            SELECT id FROM enrollments
            WHERE student_id = %s AND course_id = %s
            """,
            (session["user_id"], course_id)
        )
        existing = cursor.fetchone()

        if existing:
            flash("You are already enrolled in this course.")
        else:
            cursor.execute(
                """
                INSERT INTO enrollments (student_id, course_id)
                VALUES (%s, %s)
                """,
                (session["user_id"], course_id)
            )
            db.commit()
            flash("Successfully enrolled in the course!")

    except Exception:
        db.rollback()
        raise

    finally:
        cursor.close()
        db.close()

    return redirect("/dashboard")


@app.route("/manage_teachers")
def manage_teachers():
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "admin":
        return "Access Denied", 403

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT id, name, email, created_at
        FROM users
        WHERE role = 'teacher'
        ORDER BY id DESC
        """
    )
    teachers = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "manage_teachers.html",
        teachers=teachers
    )


@app.route("/add_teacher", methods=["GET", "POST"])
def add_teacher():
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "admin":
        return "Access Denied", 403

    if request.method == "POST":
        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]

        password_hash = generate_password_hash(password)

        db = get_db_connection()
        cursor = db.cursor()

        cursor.execute(
            "SELECT id FROM users WHERE email = %s",
            (email,)
        )
        existing_teacher = cursor.fetchone()

        if existing_teacher:
            cursor.close()
            db.close()
            return render_template(
                "add_teacher.html",
                error="Email already registered!"
            )

        cursor.execute(
            """
            INSERT INTO users (name, email, password_hash, role)
            VALUES (%s, %s, %s, %s)
            """,
            (name, email, password_hash, "teacher")
        )

        db.commit()
        cursor.close()
        db.close()

        return render_template(
            "add_teacher.html",
            success="Teacher account created successfully!"
        )

    return render_template("add_teacher.html")


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


@app.route("/health")
def health():
    return "CASAS LMS Server Healthy"


@app.route("/assignments/create", methods=["GET", "POST"])
def create_assignment():
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "teacher":
        return "Access Denied", 403

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":
        title = request.form.get("title", "").strip()
        description = request.form.get("description", "").strip()
        course_id = request.form.get("course_id")
        due_date = request.form.get("due_date") or None

        if not title or not course_id:
            cursor.close()
            db.close()
            return "Title and course are required.", 400

        if due_date:
            due_date = due_date.replace("T", " ")

        try:
            cursor.execute(
                """
                INSERT INTO assignments
                (course_id, teacher_id, title, description, due_date)
                VALUES (%s, %s, %s, %s, %s)
                """,
                (
                    int(course_id),
                    session["user_id"],
                    title,
                    description,
                    due_date
                )
            )
            db.commit()
            flash("Assignment created successfully!")
            return redirect("/assignments")
        except Exception:
            db.rollback()
            raise
        finally:
            cursor.close()
            db.close()

    cursor.execute("SELECT * FROM courses ORDER BY id")
    courses = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "create_assignment.html",
        courses=courses
    )


@app.route("/assignments")
def teacher_assignments():
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "teacher":
        return "Access Denied", 403

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT assignments.*, courses.course_name
        FROM assignments
        JOIN courses ON assignments.course_id = courses.id
        WHERE assignments.teacher_id = %s
        ORDER BY assignments.created_at DESC
        """,
        (session["user_id"],)
    )

    assignments = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "teacher_assignments.html",
        assignments=assignments
    )


@app.route("/submissions")
def view_submissions():
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "teacher":
        return "Access Denied", 403

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT submissions.id AS submission_id,
               submissions.submission_text,
               submissions.file_url,
               submissions.submitted_at,
               assignments.title,
               courses.course_name,
               users.name AS student_name,
               marks.score,
               marks.feedback
        FROM submissions
        JOIN assignments
            ON submissions.assignment_id = assignments.id
        JOIN courses
            ON assignments.course_id = courses.id
        JOIN users
            ON submissions.student_id = users.id
        LEFT JOIN marks
            ON submissions.id = marks.submission_id
        WHERE assignments.teacher_id = %s
        ORDER BY submissions.submitted_at DESC
        """,
        (session["user_id"],)
    )

    submissions = cursor.fetchall()

    cursor.close()
    db.close()

    for submission in submissions:
        submission["download_url"] = None

        if submission["file_url"]:
            try:
                object_name = submission["file_url"].split("/", 3)[3]
                submission["download_url"] = generate_download_url(object_name)
            except Exception:
                app.logger.exception("Could not generate S3 download link")

    return render_template(
        "submissions.html",
        submissions=submissions
    )


@app.route("/submissions/<int:submission_id>/grade", methods=["POST"])
def grade_submission(submission_id):
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "teacher":
        return "Access Denied", 403

    try:
        score = float(request.form.get("score", ""))
    except ValueError:
        return "Enter a valid mark.", 400

    if score < 0 or score > 100:
        return "Marks must be between 0 and 100.", 400

    feedback = request.form.get("feedback", "").strip()

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT submissions.id
            FROM submissions
            JOIN assignments
                ON submissions.assignment_id = assignments.id
            WHERE submissions.id = %s
              AND assignments.teacher_id = %s
            """,
            (submission_id, session["user_id"])
        )

        submission = cursor.fetchone()

        if not submission:
            return "Submission not found or access denied.", 404

        cursor.execute(
            """
            INSERT INTO marks
            (submission_id, teacher_id, score, feedback)
            VALUES (%s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                teacher_id = VALUES(teacher_id),
                score = VALUES(score),
                feedback = VALUES(feedback),
                graded_at = CURRENT_TIMESTAMP
            """,
            (submission_id, session["user_id"], score, feedback)
        )

        db.commit()
        flash("Marks saved successfully!")

    except Exception:
        db.rollback()
        raise

    finally:
        cursor.close()
        db.close()

    return redirect("/submissions")

@app.route("/student/assignments")
def student_assignments():
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "student":
        return "Access Denied", 403

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        """
        SELECT
            assignments.id AS assignment_id,
            assignments.title,
            assignments.description,
            assignments.due_date,
            courses.course_name,
            submissions.id AS submission_id,
            submissions.submission_text,
            submissions.submitted_at,
            marks.score,
            marks.feedback
        FROM enrollments
        JOIN assignments
            ON enrollments.course_id = assignments.course_id
        JOIN courses
            ON assignments.course_id = courses.id
        LEFT JOIN submissions
            ON assignments.id = submissions.assignment_id
            AND submissions.student_id = enrollments.student_id
        LEFT JOIN marks
            ON submissions.id = marks.submission_id
        WHERE enrollments.student_id = %s
        ORDER BY assignments.created_at DESC
        """,
        (session["user_id"],)
    )

    assignments = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template(
        "student_assignments.html",
        assignments=assignments
    )



@app.route("/assignments/<int:assignment_id>/submit", methods=["POST"])


def submit_assignment(assignment_id):
    if "user_id" not in session:
        return redirect("/login")

    if session["role"] != "student":
        return "Access Denied", 403

    submission_text = request.form.get("submission_text", "").strip()
    uploaded_file = request.files.get("assignment_file")

    has_file = uploaded_file and uploaded_file.filename

    if not submission_text and not has_file:
        flash("Please enter an answer or upload a file.")
        return redirect("/student/assignments")

    db = get_db_connection()
    cursor = db.cursor(dictionary=True)

    try:
        cursor.execute(
            """
            SELECT assignments.id
            FROM assignments
            JOIN enrollments
                ON assignments.course_id = enrollments.course_id
            WHERE assignments.id = %s
              AND enrollments.student_id = %s
            """,
            (assignment_id, session["user_id"])
        )

        assignment = cursor.fetchone()

        if not assignment:
            return "Assignment not found or you are not enrolled.", 404

        file_url = None

        if has_file:
            filename = secure_filename(uploaded_file.filename)
            allowed = {
                "pdf", "doc", "docx", "txt",
                "ppt", "pptx", "zip", "xls", "xlsx"
            }

            extension = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""

            if extension not in allowed:
                flash("File type not allowed.")
                return redirect("/student/assignments")

            object_name = (
                f"submissions/{session['user_id']}/"
                f"{assignment_id}/{uuid.uuid4().hex}_{filename}"
            )

            upload_file(uploaded_file, object_name)
            file_url = f"s3://casas-lms-files-895770859046/{object_name}"

        cursor.execute(
            """
            SELECT id FROM submissions
            WHERE assignment_id = %s AND student_id = %s
            ORDER BY id DESC LIMIT 1
            """,
            (assignment_id, session["user_id"])
        )

        existing = cursor.fetchone()

        if existing:
            cursor.execute(
                """
                UPDATE submissions
                SET submission_text = %s,
                    file_url = COALESCE(%s, file_url),
                    submitted_at = CURRENT_TIMESTAMP
                WHERE id = %s
                """,
                (submission_text, file_url, existing["id"])
            )
        else:
            cursor.execute(
                """
                INSERT INTO submissions
                (assignment_id, student_id, submission_text, file_url)
                VALUES (%s, %s, %s, %s)
                """,
                (
                    assignment_id,
                    session["user_id"],
                    submission_text,
                    file_url
                )
            )

        db.commit()
        flash("Assignment submitted successfully!")

    except Exception:
        db.rollback()
        raise

    finally:
        cursor.close()
        db.close()

    return redirect("/student/assignments")



    if __name__ == "__main__":
        app.run(host="127.0.0.1", port=5000, debug=False)
