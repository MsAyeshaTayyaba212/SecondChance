from flask import Flask, render_template, request, redirect, url_for, flash, session
import mysql.connector
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "secondchance-demo-key")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")


# DATABASE CONNECTION
def get_db():
    return mysql.connector.connect(
        host=os.environ["DB_HOST"],
        user=os.environ["DB_USER"],
        password=os.environ["DB_PASSWORD"],
        database=os.environ.get("DB_NAME", "test"),
        port=int(os.environ.get("DB_PORT", "4000")),
        ssl_ca="/etc/ssl/certs/ca-certificates.crt",
        ssl_verify_cert=True,
        ssl_verify_identity=True
    )


# DATABASE INITIALIZATION
def init_db():
    db = get_db()
    cursor = db.cursor()

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS items (
            item_id INT AUTO_INCREMENT PRIMARY KEY,
            item_name VARCHAR(100) NOT NULL,
            category VARCHAR(50) NOT NULL,
            item_condition VARCHAR(30) NOT NULL,
            description VARCHAR(500),
            donor_name VARCHAR(100) NOT NULL,
            status VARCHAR(20) DEFAULT 'Available',
            date_listed TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS requests (
            request_id INT AUTO_INCREMENT PRIMARY KEY,
            item_id INT NOT NULL,
            requester_name VARCHAR(100) NOT NULL,
            message VARCHAR(300),
            status VARCHAR(20) DEFAULT 'Pending',
            request_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (item_id) REFERENCES items(item_id)
        )
    """)

    cursor.execute("""
        CREATE TABLE IF NOT EXISTS exchanges (
            exchange_id INT AUTO_INCREMENT PRIMARY KEY,
            item_id INT NOT NULL,
            donor_name VARCHAR(100) NOT NULL,
            receiver_name VARCHAR(100) NOT NULL,
            exchange_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (item_id) REFERENCES items(item_id)
        )
    """)

    cursor.execute("SELECT COUNT(*) FROM items")

    if cursor.fetchone()[0] == 0:
        cursor.executemany("""
            INSERT INTO items
            (item_name, category, item_condition, description, donor_name)
            VALUES (%s, %s, %s, %s, %s)
        """, [
            ("Class 12 Chemistry Book", "Books", "Good",
             "Useful textbook for another student.", "Aarav"),
            ("School Backpack", "School Supplies", "Very Good",
             "Clean backpack with working zips.", "Priya"),
            ("Winter Jacket", "Clothes", "Good",
             "Warm jacket in usable condition.", "Rohan"),
            ("Study Table Lamp", "Household", "Good",
             "Working study lamp.", "Ananya")
        ])

    db.commit()
    cursor.close()
    db.close()


init_db()


# ITEM DETAILS
@app.route("/item/<int:item_id>")
def item_details(item_id):
    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM items WHERE item_id = %s",
        (item_id,)
    )

    item = cursor.fetchone()

    cursor.close()
    db.close()

    if item is None:
        flash("Item not found.")
        return redirect(url_for("index"))

    return render_template("item_details.html", item=item)


# HOME PAGE
@app.route("/")
def index():
    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM items WHERE status = 'Available' ORDER BY date_listed DESC"
    )

    items = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("index.html", items=items)


# SEARCH ITEMS
@app.route("/search")
def search_items():
    keyword = request.args.get("q", "").strip()

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        """SELECT * FROM items
        WHERE status = 'Available'
        AND (item_name LIKE %s OR category LIKE %s)
        ORDER BY date_listed DESC""",
        (f"%{keyword}%", f"%{keyword}%")
    )

    items = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("index.html", items=items)


# LIST ITEM
@app.route("/list-item", methods=["GET", "POST"])
def list_item():
    if request.method == "POST":
        name = request.form["item_name"].strip()
        category = request.form["category"]
        condition = request.form["item_condition"]
        description = request.form["description"].strip()
        donor = request.form["donor_name"].strip()

        if not name or not donor:
            flash("Please enter the item name and your name.")
            return redirect(url_for("list_item"))

        db = get_db()
        cursor = db.cursor()

        cursor.execute(
            """INSERT INTO items
            (item_name, category, item_condition, description, donor_name)
            VALUES (%s, %s, %s, %s, %s)""",
            (name, category, condition, description, donor)
        )

        db.commit()
        cursor.close()
        db.close()

        flash("Your item has been listed successfully!")
        return redirect(url_for("index"))

    return render_template("list_item.html")


# REQUEST ITEM
@app.route("/request-item/<int:item_id>", methods=["POST"])
def request_item(item_id):
    requester = request.form["requester_name"].strip()
    message = request.form.get("message", "").strip()

    if not requester:
        flash("Please enter your name to request an item.")
        return redirect(url_for("index"))

    db = get_db()
    cursor = db.cursor()

    cursor.execute(
        "SELECT item_id FROM items WHERE item_id=%s AND status='Available'",
        (item_id,)
    )

    item = cursor.fetchone()

    if item:
        cursor.execute(
            """INSERT INTO requests (item_id, requester_name, message)
            VALUES (%s, %s, %s)""",
            (item_id, requester, message)
        )

        db.commit()
        flash("Your request has been submitted!")

    else:
        flash("This item is no longer available.")

    cursor.close()
    db.close()

    return redirect(url_for("index"))


# REQUESTS PAGE
@app.route("/requests")
def requests_page():
    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        """SELECT r.request_id, r.requester_name, r.message, r.status,
        r.request_date, i.item_name, i.donor_name, i.item_id
        FROM requests r
        JOIN items i ON r.item_id = i.item_id
        ORDER BY r.request_date DESC"""
    )

    requests_list = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("requests.html", requests_list=requests_list)


# CANCEL REQUEST
@app.route("/cancel-request/<int:request_id>", methods=["POST"])
def cancel_request(request_id):
    db = get_db()
    cursor = db.cursor()

    try:
        cursor.execute(
            "DELETE FROM requests WHERE request_id = %s AND status = 'Pending'",
            (request_id,)
        )

        if cursor.rowcount == 1:
            db.commit()
            flash("Pending request cancelled successfully!")

        else:
            db.rollback()
            flash("This request cannot be cancelled.")

    except mysql.connector.Error:
        db.rollback()
        flash("Unable to cancel the request. Please try again.")

    finally:
        cursor.close()
        db.close()

    return redirect(url_for("requests_page"))


# COMPLETE EXCHANGE
@app.route("/complete-exchange/<int:request_id>", methods=["POST"])
def complete_exchange(request_id):
    db = get_db()
    cursor = db.cursor(dictionary=True)

    try:
        db.start_transaction()

        cursor.execute(
            """SELECT r.item_id, r.requester_name, r.status,
            i.donor_name, i.status AS item_status
            FROM requests r
            JOIN items i ON r.item_id = i.item_id
            WHERE r.request_id = %s FOR UPDATE""",
            (request_id,)
        )

        record = cursor.fetchone()

        if record and record["status"] == "Pending" and record["item_status"] == "Available":

            cursor.execute(
                """INSERT INTO exchanges
                (item_id, donor_name, receiver_name)
                VALUES (%s, %s, %s)""",
                (record["item_id"], record["donor_name"], record["requester_name"])
            )

            cursor.execute(
                "UPDATE items SET status='Exchanged' WHERE item_id=%s",
                (record["item_id"],)
            )

            cursor.execute(
                "UPDATE requests SET status='Completed' WHERE request_id=%s",
                (request_id,)
            )

            db.commit()
            flash("Exchange completed successfully!")

        else:
            db.rollback()
            flash("This request cannot be completed.")

    except mysql.connector.Error:
        db.rollback()
        flash("Database error. Please check the database and try again.")

    finally:
        cursor.close()
        db.close()

    return redirect(url_for("requests_page"))


# IMPACT PAGE
@app.route("/impact")
def impact():
    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute("SELECT COUNT(*) AS total FROM items")
    total_items = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM items WHERE status='Available'")
    available_items = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM requests")
    total_requests = cursor.fetchone()["total"]

    cursor.execute("SELECT COUNT(*) AS total FROM exchanges")
    reused_items = cursor.fetchone()["total"]

    cursor.close()
    db.close()

    return render_template(
        "impact.html",
        total_items=total_items,
        available_items=available_items,
        total_requests=total_requests,
        reused_items=reused_items
    )


# ADMIN LOGIN
@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        password = request.form.get("password", "")

        if ADMIN_PASSWORD and password == ADMIN_PASSWORD:
            session["is_admin"] = True
            flash("Admin login successful!")
            return redirect(url_for("manage_items"))

        flash("Incorrect password or admin password not configured.")

    return render_template("admin_login.html")


# MANAGE ITEMS
@app.route("/manage-items")
def manage_items():
    if not session.get("is_admin"):
        flash("Please log in as admin first.")
        return redirect(url_for("admin_login"))

    db = get_db()
    cursor = db.cursor(dictionary=True)

    cursor.execute(
        "SELECT * FROM items ORDER BY date_listed DESC"
    )

    items = cursor.fetchall()

    cursor.close()
    db.close()

    return render_template("manage_items.html", items=items)


# EDIT ITEM
@app.route("/edit-item/<int:item_id>", methods=["GET", "POST"])
def edit_item(item_id):
    if not session.get("is_admin"):
        flash("Please log in as admin first.")
        return redirect(url_for("admin_login"))

    db = get_db()
    cursor = db.cursor(dictionary=True)

    if request.method == "POST":
        name = request.form.get("item_name", "").strip()
        category = request.form.get("category", "").strip()
        condition = request.form.get("item_condition", "").strip()
        description = request.form.get("description", "").strip()

        if not name or not category or not condition:
            flash("Name, category and condition are required.")

            cursor.execute(
                "SELECT * FROM items WHERE item_id = %s",
                (item_id,)
            )

            item = cursor.fetchone()

            cursor.close()
            db.close()

            if item is None:
                flash("Item not found.")
                return redirect(url_for("manage_items"))

            return render_template("edit_item.html", item=item)

        cursor.execute(
            """UPDATE items
            SET item_name=%s, category=%s,
                item_condition=%s, description=%s
            WHERE item_id=%s""",
            (name, category, condition, description, item_id)
        )

        db.commit()
        cursor.close()
        db.close()

        flash("Item updated successfully!")
        return redirect(url_for("manage_items"))

    cursor.execute(
        "SELECT * FROM items WHERE item_id = %s",
        (item_id,)
    )

    item = cursor.fetchone()

    cursor.close()
    db.close()

    if item is None:
        flash("Item not found.")
        return redirect(url_for("manage_items"))

    return render_template("edit_item.html", item=item)


# DELETE ITEM
@app.route("/delete-item/<int:item_id>", methods=["POST"])
def delete_item(item_id):
    if not session.get("is_admin"):
        flash("Please log in as admin first.")
        return redirect(url_for("admin_login"))

    db = get_db()
    cursor = db.cursor()

    try:
        cursor.execute(
            "DELETE FROM items WHERE item_id = %s",
            (item_id,)
        )

        if cursor.rowcount == 1:
            db.commit()
            flash("Item deleted successfully!")

        else:
            db.rollback()
            flash("Item not found.")

    except mysql.connector.Error:
        db.rollback()
        flash("This item may have existing requests or exchanges.")

    finally:
        cursor.close()
        db.close()

    return redirect(url_for("manage_items"))


# ADMIN LOGOUT
@app.route("/admin-logout")
def admin_logout():
    session.pop("is_admin", None)
    flash("You have logged out.")
    return redirect(url_for("index"))


if __name__ == "__main__":
    app.run(debug=True)
