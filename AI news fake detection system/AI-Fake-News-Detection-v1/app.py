from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import joblib
import os
import re

from db import init_db, get_db


app = Flask(__name__)

app.secret_key = "fake-news-secret-key"


# ------------------------------------------------
# Initialize database
# ------------------------------------------------

init_db()


# ------------------------------------------------
# Load ML Model
# ------------------------------------------------

MODEL_PATH = "models/fake_news_model.pkl"

model = None

if os.path.exists(MODEL_PATH):
    model = joblib.load(MODEL_PATH)


# ------------------------------------------------
# Text cleaning
# ------------------------------------------------

def clean_text(text):

    text = str(text).lower()

    text = re.sub(r"http\S+|www\S+", "", text)

    text = re.sub(r"[^a-zA-Z\s]", "", text)

    text = re.sub(r"\s+", " ", text).strip()

    return text


# ------------------------------------------------
# Home Page
# ------------------------------------------------

@app.route("/")
def index():

    return render_template(
        "index.html"
    )


# ------------------------------------------------
# Register
# ------------------------------------------------

@app.route("/register", methods=["GET", "POST"])
def register():

    if request.method == "POST":

        name = request.form["name"]
        email = request.form["email"]
        password = request.form["password"]
        phone = request.form["phone"]

        conn = get_db()
        cursor = conn.cursor()

        try:

            cursor.execute("""
                INSERT INTO users
                (name, email, password, phone)
                VALUES (?, ?, ?, ?)
            """, (
                name,
                email,
                password,
                phone
            ))

            conn.commit()

            flash(
                "Registration successful! Please login.",
                "success"
            )

            return redirect(
                url_for("login")
            )

        except sqlite3.IntegrityError:

            flash(
                "Email already registered.",
                "danger"
            )

        finally:

            conn.close()

    return render_template(
        "register.html"
    )


# ------------------------------------------------
# User Login
# ------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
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

            return redirect(
                url_for("dashboard")
            )

        flash(
            "Invalid email or password.",
            "danger"
        )

    return render_template(
        "login.html"
    )


# ------------------------------------------------
# Logout
# ------------------------------------------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(
        url_for("index")
    )


# ------------------------------------------------
# Dashboard
# ------------------------------------------------

@app.route("/dashboard")
def dashboard():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    conn = get_db()

    predictions = conn.execute("""
        SELECT
            predictions.*,
            news_articles.title,
            news_articles.content
        FROM predictions
        JOIN news_articles
        ON predictions.article_id = news_articles.id
        WHERE predictions.user_id = ?
        ORDER BY predictions.id DESC
    """, (
        session["user_id"],
    )).fetchall()

    conn.close()

    return render_template(
        "dashboard.html",
        predictions=predictions
    )


# ------------------------------------------------
# News Article Form
# ------------------------------------------------

@app.route("/check-news", methods=["GET", "POST"])
def check_news():

    if "user_id" not in session:

        return redirect(
            url_for("login")
        )

    if request.method == "POST":

        title = request.form["title"]
        content = request.form["content"]

        if not title or not content:

            flash(
                "Please enter title and news content.",
                "danger"
            )

            return redirect(
                url_for("check_news")
            )

        # Check model
        if model is None:

            flash(
                "ML model not found. Run train_model.py first.",
                "danger"
            )

            return redirect(
                url_for("check_news")
            )

        # Clean text
        cleaned_content = clean_text(content)

        # Prediction
        prediction = model.predict(
            [cleaned_content]
        )[0]

        # Probability
        probabilities = model.predict_proba(
            [cleaned_content]
        )[0]
        print("--------------------------------")
        print("Original Text:", content)
        print("Cleaned Text:", cleaned_content)
        print("Prediction:", prediction)
        print("Classes:", model.classes_)
        print("Probabilities:", probabilities)
        print("--------------------------------")
        confidence = max(probabilities) * 100

        # Result
        if prediction == 1:

            result = "FAKE"

        else:

            result = "REAL"


        # Save article
        conn = get_db()

        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO news_articles
            (user_id, title, content)
            VALUES (?, ?, ?)
        """, (
            session["user_id"],
            title,
            content
        ))

        article_id = cursor.lastrowid


        # Save prediction
        cursor.execute("""
            INSERT INTO predictions
            (article_id, user_id, result, confidence)
            VALUES (?, ?, ?, ?)
        """, (
            article_id,
            session["user_id"],
            result,
            confidence
        ))

        conn.commit()

        conn.close()


        return render_template(
            "result.html",
            title=title,
            content=content,
            result=result,
            confidence=round(confidence, 2)
        )

    return render_template(
        "article_form.html"
    )


# ------------------------------------------------
# Admin Login
# ------------------------------------------------

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        username = request.form["username"]
        password = request.form["password"]

        # Demo admin credentials
        if username == "admin" and password == "admin123":

            session["admin"] = True

            return redirect(
                url_for("admin_dashboard")
            )

        flash(
            "Invalid admin credentials.",
            "danger"
        )

    return render_template(
        "admin_login.html"
    )


# ------------------------------------------------
# Admin Dashboard
# ------------------------------------------------

@app.route("/admin-dashboard")
def admin_dashboard():

    if not session.get("admin"):

        return redirect(
            url_for("admin_login")
        )

    conn = get_db()

    users = conn.execute("""
        SELECT *
        FROM users
        ORDER BY id DESC
    """).fetchall()


    predictions = conn.execute("""
        SELECT
            predictions.*,
            users.name,
            users.email,
            news_articles.title,
            news_articles.content
        FROM predictions

        JOIN users
        ON predictions.user_id = users.id

        JOIN news_articles
        ON predictions.article_id = news_articles.id

        ORDER BY predictions.id DESC
    """).fetchall()


    conn.close()


    return render_template(
        "admin_dashboard.html",
        users=users,
        predictions=predictions
    )


# ------------------------------------------------
# Admin Logout
# ------------------------------------------------

@app.route("/admin-logout")
def admin_logout():

    session.pop("admin", None)

    return redirect(
        url_for("admin_login")
    )


# ------------------------------------------------
# Run application
# ------------------------------------------------

if __name__ == "__main__":

    app.run(
        debug=True,
        port=5000
    )