from flask import Flask, render_template, request, redirect, session, send_file
import sqlite3
import pandas as pd   # ✅ ADD HERE

app = Flask(__name__)
app.secret_key = "secret123"

# 🔹 Create database
def init_db():
    conn = sqlite3.connect("loan.db")
    cursor = conn.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            income INTEGER,
            credit INTEGER,
            age INTEGER,
            loan INTEGER,
            result TEXT
        )
    """)

    conn.commit()
    conn.close()

init_db()

# 🔹 Home page
@app.route("/", methods=["GET", "POST"])
def home():
    result = ""
    name = ""
    status = ""

    if request.method == "POST":
        name = request.form["name"]
        income = int(request.form["income"])
        credit = int(request.form["credit"])
        age = int(request.form["age"])
        loan = int(request.form["loan"])

        if income <= 0 or credit <= 0 or age <= 0:
            result = "Invalid Input"
            status = "red"
        elif income < 30000:
            result = "Not Eligible (Low Income)"
            status = "red"
        elif credit < 650:
            result = "Not Eligible (Low Credit Score)"
            status = "red"
        elif age < 21:
            result = "Not Eligible (Age must be 21+)"
            status = "red"
        elif loan > income * 5:
            result = "Not Eligible (Loan too high)"
            status = "red"
        else:
            result = "Eligible"
            status = "green"

        # 🔥 Save to database
        conn = sqlite3.connect("loan.db")
        cursor = conn.cursor()

        cursor.execute("""
            INSERT INTO users (name, income, credit, age, loan, result)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (name, income, credit, age, loan, result))

        conn.commit()
        conn.close()

    return render_template("index.html", result=result, name=name, status=status)

# 🔹 Login page
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if username == "admin" and password == "1234":
            session["admin"] = True
            return redirect("/history")
        else:
            return "Wrong Credentials ❌"

    return render_template("login.html")

# 🔹 History page (Search + Filter + Sort)
@app.route("/history", methods=["GET", "POST"])
def history():
    if not session.get("admin"):
        return redirect("/login")

    conn = sqlite3.connect("loan.db")
    cursor = conn.cursor()

    search = ""
    filter_value = ""

    query = "SELECT * FROM users WHERE 1=1"
    params = []

    if request.method == "POST":
        search = request.form.get("search", "")
        filter_value = request.form.get("filter", "")
        sort = request.form.get("sort")

        if search:
            query += " AND name LIKE ?"
            params.append('%' + search + '%')

        if filter_value:
            query += " AND result LIKE ?"
            params.append('%' + filter_value + '%')

        if sort == "income":
            query += " ORDER BY income DESC"

    cursor.execute(query, params)
    data = cursor.fetchall()
    conn.close()

    return render_template("history.html", data=data, search=search)

# 🔹 Logout
@app.route("/logout")
def logout():
    session.pop("admin", None)
    return redirect("/")

# 🔹 Delete record
@app.route("/delete/<int:id>")
def delete(id):
    if not session.get("admin"):
        return redirect("/login")

    conn = sqlite3.connect("loan.db")
    cursor = conn.cursor()
    cursor.execute("DELETE FROM users WHERE id=?", (id,))
    conn.commit()
    conn.close()

    return redirect("/history")
@app.route("/export")
def export():
    if not session.get("admin"):
        return redirect("/login")

    conn = sqlite3.connect("loan.db")

    df = pd.read_sql_query("SELECT * FROM users", conn)

    conn.close()

    file_name = "loan_data.csv"
    df.to_csv(file_name, index=False)

    return send_file(file_name, as_attachment=True)

# 🔹 Run app
if __name__ == "__main__":
    app.run(debug=True)