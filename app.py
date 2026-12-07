from flask import Flask, render_template, render_template_string, request, redirect, url_for, flash, session
from datetime import datetime
import os

app = Flask(__name__)
app.secret_key = os.environ.get("SECRET_KEY", "secondchance-demo-key")
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "demo123")

# TEMPORARY PRESENTATION MODE:
# Data is stored in memory because the old hosted MySQL database is unavailable.
# Changes may reset whenever Render restarts or redeploys this service.
items = [
    {"item_id": 1, "item_name": "Class 12 Chemistry Book", "category": "Books",
     "item_condition": "Good", "description": "Useful textbook for another student.",
     "donor_name": "Aarav", "status": "Available", "date_listed": datetime.now(),
     "location": "Delhi"},
    {"item_id": 2, "item_name": "School Backpack", "category": "School Supplies",
     "item_condition": "Very Good", "description": "Clean backpack with working zips.",
     "donor_name": "Priya", "status": "Available", "date_listed": datetime.now(),
     "location": "Delhi"},
    {"item_id": 3, "item_name": "Winter Jacket", "category": "Clothes",
     "item_condition": "Good", "description": "Warm jacket in usable condition.",
     "donor_name": "Rohan", "status": "Available", "date_listed": datetime.now(),
     "location": "Delhi"},
    {"item_id": 4, "item_name": "Study Table Lamp", "category": "Household",
     "item_condition": "Good", "description": "Working study lamp.",
     "donor_name": "Ananya", "status": "Available", "date_listed": datetime.now(),
     "location": "Delhi"},
]
requests_data = []
exchanges = []
next_item_id = 5
next_request_id = 1
next_exchange_id = 1

def find_item(item_id):
    return next((item for item in items if item["item_id"] == item_id), None)

@app.route("/")
def index():
    available = [item for item in items if item["status"] == "Available"]
    available.sort(key=lambda x: x["date_listed"], reverse=True)
    return render_template("index.html", items=available)

@app.route("/item/<int:item_id>")
def item_details(item_id):
    item = find_item(item_id)
    if item is None:
        flash("Item not found.")
        return redirect(url_for("index"))
    return render_template("item_details.html", item=item)

@app.route("/search")
def search_items():
    keyword = request.args.get("q", "").strip().lower()
    found = [
        item for item in items
        if item["status"] == "Available"
        and (keyword in item["item_name"].lower() or keyword in item["category"].lower())
    ]
    found.sort(key=lambda x: x["date_listed"], reverse=True)
    return render_template("index.html", items=found)

@app.route("/list-item", methods=["GET", "POST"])
def list_item():
    global next_item_id
    if request.method == "POST":
        name = request.form.get("item_name", "").strip()
        category = request.form.get("category", "").strip()
        condition = request.form.get("item_condition", "").strip()
        description = request.form.get("description", "").strip()
        donor = request.form.get("donor_name", "").strip()
        if not name or not donor:
            flash("Please enter the item name and your name.")
            return redirect(url_for("list_item"))
        items.append({
            "item_id": next_item_id, "item_name": name, "category": category,
            "item_condition": condition, "description": description,
            "donor_name": donor, "status": "Available",
            "date_listed": datetime.now(),
            "location": request.form.get("location", "").strip()
        })
        next_item_id += 1
        flash("Your item has been listed successfully!")
        return redirect(url_for("index"))
    return render_template("list_item.html")

@app.route("/request-item/<int:item_id>", methods=["POST"])
def request_item(item_id):
    global next_request_id
    requester = request.form.get("requester_name", "").strip()
    message = request.form.get("message", "").strip()
    if not requester:
        flash("Please enter your name to request an item.")
        return redirect(url_for("index"))
    item = find_item(item_id)
    if item and item["status"] == "Available":
        requests_data.append({
            "request_id": next_request_id, "item_id": item_id,
            "requester_name": requester, "message": message,
            "status": "Pending", "request_date": datetime.now()
        })
        next_request_id += 1
        flash("Your request has been submitted!")
    else:
        flash("This item is no longer available.")
    return redirect(url_for("index"))

@app.route("/requests")
def requests_page():
    requests_list = []
    for req in sorted(requests_data, key=lambda x: x["request_date"], reverse=True):
        item = find_item(req["item_id"])
        if item:
            requests_list.append({**req, "item_name": item["item_name"],
                                  "donor_name": item["donor_name"]})
    return render_template("requests.html", requests_list=requests_list)

@app.route("/cancel-request/<int:request_id>", methods=["POST"])
def cancel_request(request_id):
    req = next((r for r in requests_data if r["request_id"] == request_id), None)
    if req and req["status"] == "Pending":
        requests_data.remove(req)
        flash("Pending request cancelled successfully!")
    else:
        flash("This request cannot be cancelled.")
    return redirect(url_for("requests_page"))

@app.route("/complete-exchange/<int:request_id>", methods=["POST"])
def complete_exchange(request_id):
    global next_exchange_id
    req = next((r for r in requests_data if r["request_id"] == request_id), None)
    item = find_item(req["item_id"]) if req else None
    if req and item and req["status"] == "Pending" and item["status"] == "Available":
        exchanges.append({
            "exchange_id": next_exchange_id, "item_id": item["item_id"],
            "donor_name": item["donor_name"], "receiver_name": req["requester_name"],
            "exchange_date": datetime.now()
        })
        next_exchange_id += 1
        item["status"] = "Exchanged"
        req["status"] = "Completed"
        flash("Exchange completed successfully!")
    else:
        flash("This request cannot be completed.")
    return redirect(url_for("requests_page"))

@app.route("/impact")
def impact():
    return render_template(
        "impact.html",
        total_items=len(items),
        available_items=sum(1 for i in items if i["status"] == "Available"),
        total_requests=len(requests_data),
        reused_items=len(exchanges)
    )

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():
    if request.method == "POST":
        password = request.form.get("password", "")
        if password == ADMIN_PASSWORD:
            session["is_admin"] = True
            flash("Admin login successful!")
            return redirect(url_for("manage_items"))
        flash("Incorrect password.")
    return render_template("admin_login.html")

@app.route("/manage-items")
def manage_items():
    if not session.get("is_admin"):
        flash("Please log in as admin first.")
        return redirect(url_for("admin_login"))
    return render_template("manage_items.html", items=sorted(items, key=lambda x: x["date_listed"], reverse=True))

@app.route("/edit-item/<int:item_id>", methods=["GET", "POST"])
def edit_item(item_id):
    if not session.get("is_admin"):
        flash("Please log in as admin first.")
        return redirect(url_for("admin_login"))
    item = find_item(item_id)
    if item is None:
        flash("Item not found.")
        return redirect(url_for("manage_items"))
    if request.method == "POST":
        name = request.form.get("item_name", "").strip()
        category = request.form.get("category", "").strip()
        condition = request.form.get("item_condition", "").strip()
        description = request.form.get("description", "").strip()
        if not name or not category or not condition:
            flash("Name, category and condition are required.")
        else:
            item.update(item_name=name, category=category, item_condition=condition, description=description)
            flash("Item updated successfully!")
            return redirect(url_for("manage_items"))
    return render_template("edit_item.html", item=item)

@app.route("/delete-item/<int:item_id>", methods=["POST"])
def delete_item(item_id):
    if not session.get("is_admin"):
        flash("Please log in as admin first.")
        return redirect(url_for("admin_login"))
    item = find_item(item_id)
    if not item:
        flash("Item not found.")
    elif any(r["item_id"] == item_id for r in requests_data) or any(e["item_id"] == item_id for e in exchanges):
        flash("This item has existing requests or exchanges.")
    else:
        items.remove(item)
        flash("Item deleted successfully!")
    return redirect(url_for("manage_items"))

@app.route("/table-structure")
def table_structure():
    if not session.get("is_admin"):
        flash("Please log in as admin first.")
        return redirect(url_for("admin_login"))
    columns = [
        {"Field": "item_id", "Type": "int", "Null": "NO", "Key": "PRI", "Default": None, "Extra": "auto_increment"},
        {"Field": "item_name", "Type": "varchar(100)", "Null": "NO", "Key": "", "Default": None, "Extra": ""},
        {"Field": "category", "Type": "varchar(50)", "Null": "NO", "Key": "", "Default": None, "Extra": ""},
        {"Field": "item_condition", "Type": "varchar(30)", "Null": "NO", "Key": "", "Default": None, "Extra": ""},
        {"Field": "description", "Type": "varchar(500)", "Null": "YES", "Key": "", "Default": None, "Extra": ""},
        {"Field": "donor_name", "Type": "varchar(100)", "Null": "NO", "Key": "", "Default": None, "Extra": ""},
        {"Field": "status", "Type": "varchar(20)", "Null": "YES", "Key": "", "Default": "Available", "Extra": ""},
        {"Field": "date_listed", "Type": "timestamp", "Null": "YES", "Key": "", "Default": "CURRENT_TIMESTAMP", "Extra": ""},
        {"Field": "location", "Type": "varchar(100)", "Null": "YES", "Key": "", "Default": None, "Extra": ""},
    ]
    return render_template_string("""
{% extends "base.html" %}
{% block content %}
<h1>Structure of the items table</h1>
<div class="card" style="overflow-x:auto;">
<table style="width:100%; border-collapse:collapse; font-size:14px;">
<tr><th align="left">Field</th><th align="left">Type</th><th align="left">Null</th><th align="left">Key</th><th align="left">Default</th><th align="left">Extra</th></tr>
{% for c in columns %}
<tr><td>{{ c["Field"] }}</td><td>{{ c["Type"] }}</td><td>{{ c["Null"] }}</td><td>{{ c["Key"] }}</td><td>{{ c["Default"] }}</td><td>{{ c["Extra"] }}</td></tr>
{% endfor %}
</table></div>
{% endblock %}
""", columns=columns)

@app.route("/admin-logout")
def admin_logout():
    session.pop("is_admin", None)
    flash("You have logged out.")
    return redirect(url_for("index"))

if __name__ == "__main__":
    app.run(debug=True)
