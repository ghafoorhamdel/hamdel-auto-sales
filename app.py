from flask import Flask, request, redirect, session
from werkzeug.utils import secure_filename
import sqlite3
import os
from io import BytesIO
from flask import send_file
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

app = Flask(__name__)
app.secret_key = "HamdelAutoSales2026"

UPLOAD_FOLDER = "static/uploads"
app.config["UPLOAD_FOLDER"] = UPLOAD_FOLDER

ADMIN_USER = "admin"
ADMIN_PASS = "Hamdel@2026"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def get_db():
    conn = sqlite3.connect("hamdel_auto.db")
    conn.row_factory = sqlite3.Row
    return conn

def create_database():
    conn = get_db()

    conn.execute("""
        CREATE TABLE IF NOT EXISTS cars (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            year TEXT NOT NULL,
            price TEXT NOT NULL,
            status TEXT NOT NULL,
            image TEXT,
            mileage TEXT,
            color TEXT,
            transmission TEXT,
            fuel_type TEXT,
            vin TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS customers (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            phone TEXT NOT NULL,
            email TEXT,
            address TEXT,
            interested_vehicle TEXT,
            status TEXT
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS sales (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            vehicle TEXT NOT NULL,
            sale_price REAL NOT NULL,
            sale_date TEXT NOT NULL,
            salesperson TEXT NOT NULL
        )
    """)

    conn.execute("""
        CREATE TABLE IF NOT EXISTS appointments (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            customer_name TEXT NOT NULL,
            phone TEXT NOT NULL,
            vehicle TEXT NOT NULL,
            appointment_date TEXT NOT NULL,
            appointment_time TEXT NOT NULL,
            status TEXT NOT NULL
        )
    """)

    conn.commit()
    conn.close()

create_database()

STYLE = """
<style>
body{margin:0;font-family:Arial,sans-serif;background:#f4f6f9;}
.nav{background:linear-gradient(90deg,#2563eb,#1e40af);color:white;padding:8px 40px;display:flex;justify-content:space-between;align-items:center;min-height:70px;}
.nav a{color:white;text-decoration:none;margin-left:20px;font-weight:bold;}
.container{padding:40px;}
.btn{background:#f97316;color:white;padding:11px 22px;border-radius:8px;text-decoration:none;display:inline-block;margin:6px;border:none;cursor:pointer;font-size:15px;}
.btn-blue{background:#2563eb;}
.btn-red{background:#dc2626;}
.stats{display:grid;grid-template-columns:repeat(auto-fit,minmax(220px,1fr));gap:20px;}
.stat{background:white;padding:25px;border-radius:15px;box-shadow:0 8px 20px rgba(0,0,0,.08);}
.login-page{min-height:100vh;display:flex;justify-content:center;align-items:center;background:linear-gradient(135deg,#020617,#1d4ed8);}
.login-box,.form-box{max-width:560px;background:white;border-radius:20px;padding:35px;box-shadow:0 20px 50px rgba(0,0,0,.3);}
.input{width:100%;padding:14px;margin:10px 0;border-radius:10px;border:1px solid #cbd5e1;box-sizing:border-box;}
.login-btn{width:100%;padding:14px;border:none;border-radius:10px;background:#2563eb;color:white;font-size:16px;cursor:pointer;}
.small{text-align:center;margin-top:10px;}
.error{color:red;text-align:center;font-weight:bold;}
.car-grid{display:grid;grid-template-columns:repeat(auto-fit,minmax(300px,1fr));gap:25px;}
.car-card{background:white;border-radius:15px;box-shadow:0 8px 20px rgba(0,0,0,.08);overflow:hidden;}
.car-card img{width:100%;height:210px;object-fit:cover;background:#e5e7eb;}
.car-info{padding:20px;}
.badge{background:#dcfce7;color:#166534;padding:6px 12px;border-radius:20px;font-size:13px;}
table{width:100%;border-collapse:collapse;background:white;border-radius:12px;overflow:hidden;}
th{background:linear-gradient(90deg,#2563eb,#1e40af);color:white;}
th,td{padding:14px;border:1px solid #ddd;text-align:left;}
.action-form{display:inline;}
</style>
"""

def nav(title):
    return f"""
    <div class="nav">
        
<div style="display:flex;align-items:center;gap:15px;">
    <img src="/static/images/logo.png" style="height:120px;width:auto;object-fit:contain;margin-right:15px;">
    <h2 style="margin:0;font-size:28px;font-weight:700;color:white;white-space:nowrap;">{title}</h2>
</div>

        <div>
            <a href="/">Home</a>
            <a href="/dashboard">Dashboard</a>
            <a href="/cars">Inventory</a>
            <a href="/customers">Customers</a>
            <a href="/sales">Sales</a>
            <a href="/appointments">Appointments</a>
            <a href="/add-car">Add Vehicle</a>
            <a href="/logout">Logout</a>
        </div>
    </div>
    """

@app.route("/")
def home():
    return f"""
    {STYLE}
    <div class="nav">
        <h2>🚗 Hamdel Auto Sales</h2>
        <div><a href="/">Home</a><a href="/cars">Inventory</a><a href="/login">Admin Login</a></div>
    </div>
    <div class="container">
        <h1>Hamdel Auto Sales</h1>
        <p>Find your dream vehicle today.</p>
        <a class="btn" href="/cars">Browse Inventory</a>
        <a class="btn btn-blue" href="/login">Admin Login</a>
    </div>
    """

@app.route("/cars")
def cars_page():
    conn = get_db()
    cars = conn.execute("SELECT * FROM cars ORDER BY id DESC").fetchall()
    conn.close()

    cards = ""
    for car in cars:
        image = car["image"] if car["image"] else "https://via.placeholder.com/600x350?text=No+Car+Photo"
        actions = ""
        if "user" in session:
            actions = f"""
            <a class="btn btn-blue" href="/edit-car/{car['id']}">Edit</a>
            <form class="action-form" method="POST" action="/delete-car/{car['id']}" onsubmit="return confirm('Delete this vehicle?');">
                <button class="btn btn-red" type="submit">Delete</button>
            </form>
            """
        cards += f"""
        <div class="car-card">
            <img src="{image}">
            <div class="car-info">
                <h2>{car['name']}</h2>
                <p><b>Year:</b> {car['year']}</p>
                <p><b>Mileage:</b> {car['mileage'] or 'N/A'}</p>
                <p><b>Color:</b> {car['color'] or 'N/A'}</p>
                <p><b>Transmission:</b> {car['transmission'] or 'N/A'}</p>
                <p><b>Fuel:</b> {car['fuel_type'] or 'N/A'}</p>
                <p><b>VIN:</b> {car['vin'] or 'N/A'}</p>
                <p><b>Price:</b> {car['price']}</p>
                <p><span class="badge">{car['status']}</span></p>
                {actions}
            </div>
        </div>
        """

    return f"""
    {STYLE}
    {nav("🚗 Inventory")}
    <div class="container">
        <h1>Vehicle Inventory</h1>
        <a class="btn" href="/add-car">+ Add Vehicle</a>
        <div class="car-grid">{cards}</div>
    </div>
    """

@app.route("/add-car", methods=["GET", "POST"])
def add_car():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        image_path = ""
        image = request.files.get("image")

        if image and image.filename:
            filename = secure_filename(image.filename)
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            image.save(save_path)
            image_path = "/" + save_path

        conn = get_db()
        conn.execute("""
            INSERT INTO cars
            (name, year, price, status, image, mileage, color, transmission, fuel_type, vin)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            request.form["name"], request.form["year"], request.form["price"],
            request.form["status"], image_path, request.form["mileage"],
            request.form["color"], request.form["transmission"],
            request.form["fuel_type"], request.form["vin"]
        ))
        conn.commit()
        conn.close()
        return redirect("/cars")

    return f"""
    {STYLE}
    {nav("🚗 Add Vehicle")}
    <div class="container"><div class="form-box">
        <h2>Add New Vehicle</h2>
        <form method="POST" enctype="multipart/form-data">
            <input class="input" type="text" name="name" placeholder="Vehicle Name" required>
            <input class="input" type="text" name="year" placeholder="Year" required>
            <input class="input" type="text" name="price" placeholder="Price, example $28,000" required>
            <input class="input" type="text" name="mileage" placeholder="Mileage" required>
            <input class="input" type="text" name="color" placeholder="Color" required>
            <input class="input" type="text" name="transmission" placeholder="Transmission" required>
            <input class="input" type="text" name="fuel_type" placeholder="Fuel Type" required>
            <input class="input" type="text" name="vin" placeholder="VIN Number" required>
            <select class="input" name="status"><option>Available</option><option>Sold</option></select>
            <input class="input" type="file" name="image" accept="image/*">
            <button class="login-btn" type="submit">Save Vehicle</button>
        </form>
    </div></div>
    """

@app.route("/edit-car/<int:car_id>", methods=["GET", "POST"])
def edit_car(car_id):
    if "user" not in session:
        return redirect("/login")

    conn = get_db()
    car = conn.execute("SELECT * FROM cars WHERE id=?", (car_id,)).fetchone()

    if car is None:
        conn.close()
        return redirect("/cars")

    if request.method == "POST":
        image_path = car["image"]
        image = request.files.get("image")

        if image and image.filename:
            filename = secure_filename(image.filename)
            save_path = os.path.join(app.config["UPLOAD_FOLDER"], filename)
            image.save(save_path)
            image_path = "/" + save_path

        conn.execute("""
            UPDATE cars
            SET name=?, year=?, price=?, status=?, image=?,
                mileage=?, color=?, transmission=?, fuel_type=?, vin=?
            WHERE id=?
        """, (
            request.form["name"], request.form["year"], request.form["price"],
            request.form["status"], image_path, request.form["mileage"],
            request.form["color"], request.form["transmission"],
            request.form["fuel_type"], request.form["vin"], car_id
        ))
        conn.commit()
        conn.close()
        return redirect("/cars")

    conn.close()

    return f"""
    {STYLE}
    {nav("✏️ Edit Vehicle")}
    <div class="container"><div class="form-box">
        <h2>Edit Vehicle</h2>
        <form method="POST" enctype="multipart/form-data">
            <input class="input" type="text" name="name" value="{car['name']}" required>
            <input class="input" type="text" name="year" value="{car['year']}" required>
            <input class="input" type="text" name="price" value="{car['price']}" required>
            <input class="input" type="text" name="mileage" value="{car['mileage'] or ''}" required>
            <input class="input" type="text" name="color" value="{car['color'] or ''}" required>
            <input class="input" type="text" name="transmission" value="{car['transmission'] or ''}" required>
            <input class="input" type="text" name="fuel_type" value="{car['fuel_type'] or ''}" required>
            <input class="input" type="text" name="vin" value="{car['vin'] or ''}" required>
            <select class="input" name="status">
                <option value="Available" {"selected" if car["status"] == "Available" else ""}>Available</option>
                <option value="Sold" {"selected" if car["status"] == "Sold" else ""}>Sold</option>
            </select>
            <input class="input" type="file" name="image" accept="image/*">
            <button class="login-btn" type="submit">Update Vehicle</button>
        </form>
    </div></div>
    """

@app.route("/delete-car/<int:car_id>", methods=["POST"])
def delete_car(car_id):
    if "user" not in session:
        return redirect("/login")
    conn = get_db()
    conn.execute("DELETE FROM cars WHERE id=?", (car_id,))
    conn.commit()
    conn.close()
    return redirect("/cars")

@app.route("/customers")
def customers_page():
    if "user" not in session:
        return redirect("/login")

    search = request.args.get("search", "")
    conn = get_db()

    if search:
        customers = conn.execute("""
            SELECT * FROM customers
            WHERE name LIKE ? OR phone LIKE ? OR email LIKE ? OR interested_vehicle LIKE ?
            ORDER BY id DESC
        """, (f"%{search}%", f"%{search}%", f"%{search}%", f"%{search}%")).fetchall()
    else:
        customers = conn.execute("SELECT * FROM customers ORDER BY id DESC").fetchall()

    conn.close()

    rows = ""
    for customer in customers:
        rows += f"""
        <tr>
            <td>{customer['name']}</td>
            <td>{customer['phone']}</td>
            <td>{customer['email'] or 'N/A'}</td>
            <td>{customer['interested_vehicle'] or 'N/A'}</td>
            <td>{customer['status'] or 'N/A'}</td>
            <td>
                <a class="btn btn-blue" href="/edit-customer/{customer['id']}">Edit</a>
                <form class="action-form" method="POST" action="/delete-customer/{customer['id']}" onsubmit="return confirm('Delete this customer?');">
                    <button class="btn btn-red" type="submit">Delete</button>
                </form>
            </td>
        </tr>
        """

    return f"""
    {STYLE}
    {nav("👥 Customers")}
    <div class="container">
        <h1>Customer Management</h1>
        <form method="GET" action="/customers">
            <input class="input" type="text" name="search" placeholder="Search by name, phone, email, or vehicle" value="{search}">
            <button class="btn btn-blue" type="submit">Search</button>
            <a class="btn" href="/customers">Clear</a>
        </form>
        <br>
        <a class="btn" href="/add-customer">+ Add Customer</a>
        <table>
            <tr><th>Name</th><th>Phone</th><th>Email</th><th>Interested Vehicle</th><th>Status</th><th>Actions</th></tr>
            {rows}
        </table>
    </div>
    """

@app.route("/add-customer", methods=["GET", "POST"])
def add_customer():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        conn = get_db()
        conn.execute("""
            INSERT INTO customers
            (name, phone, email, address, interested_vehicle, status)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            request.form["name"], request.form["phone"], request.form["email"],
            request.form["address"], request.form["interested_vehicle"], request.form["status"]
        ))
        conn.commit()
        conn.close()
        return redirect("/customers")

    return f"""
    {STYLE}
    {nav("👥 Add Customer")}
    <div class="container"><div class="form-box">
        <h2>Add New Customer</h2>
        <form method="POST">
            <input class="input" type="text" name="name" placeholder="Customer Name" required>
            <input class="input" type="text" name="phone" placeholder="Phone Number" required>
            <input class="input" type="email" name="email" placeholder="Email Address">
            <input class="input" type="text" name="address" placeholder="Address">
            <input class="input" type="text" name="interested_vehicle" placeholder="Interested Vehicle">
            <select class="input" name="status">
                <option>Interested</option>
                <option>Test Drive Scheduled</option>
                <option>Purchased</option>
                <option>Not Interested</option>
            </select>
            <button class="login-btn" type="submit">Save Customer</button>
        </form>
    </div></div>
    """

@app.route("/edit-customer/<int:customer_id>", methods=["GET", "POST"])
def edit_customer(customer_id):
    if "user" not in session:
        return redirect("/login")

    conn = get_db()
    customer = conn.execute("SELECT * FROM customers WHERE id=?", (customer_id,)).fetchone()

    if customer is None:
        conn.close()
        return redirect("/customers")

    if request.method == "POST":
        conn.execute("""
            UPDATE customers
            SET name=?, phone=?, email=?, address=?, interested_vehicle=?, status=?
            WHERE id=?
        """, (
            request.form["name"], request.form["phone"], request.form["email"],
            request.form["address"], request.form["interested_vehicle"],
            request.form["status"], customer_id
        ))
        conn.commit()
        conn.close()
        return redirect("/customers")

    conn.close()

    return f"""
    {STYLE}
    {nav("✏️ Edit Customer")}
    <div class="container"><div class="form-box">
        <h2>Edit Customer</h2>
        <form method="POST">
            <input class="input" type="text" name="name" value="{customer['name']}" required>
            <input class="input" type="text" name="phone" value="{customer['phone']}" required>
            <input class="input" type="email" name="email" value="{customer['email'] or ''}">
            <input class="input" type="text" name="address" value="{customer['address'] or ''}">
            <input class="input" type="text" name="interested_vehicle" value="{customer['interested_vehicle'] or ''}">
            <select class="input" name="status">
                <option value="Interested" {"selected" if customer["status"] == "Interested" else ""}>Interested</option>
                <option value="Test Drive Scheduled" {"selected" if customer["status"] == "Test Drive Scheduled" else ""}>Test Drive Scheduled</option>
                <option value="Purchased" {"selected" if customer["status"] == "Purchased" else ""}>Purchased</option>
                <option value="Not Interested" {"selected" if customer["status"] == "Not Interested" else ""}>Not Interested</option>
            </select>
            <button class="login-btn" type="submit">Update Customer</button>
        </form>
    </div></div>
    """

@app.route("/delete-customer/<int:customer_id>", methods=["POST"])
def delete_customer(customer_id):
    if "user" not in session:
        return redirect("/login")
    conn = get_db()
    conn.execute("DELETE FROM customers WHERE id=?", (customer_id,))
    conn.commit()
    conn.close()
    return redirect("/customers")

@app.route("/sales")
def sales_page():
    if "user" not in session:
        return redirect("/login")

    conn = get_db()
    sales = conn.execute("SELECT * FROM sales ORDER BY id DESC").fetchall()
    conn.close()

    rows = ""
    for sale in sales:
        rows += f"""
        <tr>
            <td>{sale['customer_name']}</td>
            <td>{sale['vehicle']}</td>
            <td>${sale['sale_price']:,.2f}</td>
            <td>{sale['sale_date']}</td>
            <td>{sale['salesperson']}</td>
            <td>
                <a class="btn btn-blue" href="/invoice/{sale['id']}">Invoice</a>
                <a class="btn btn-blue" href="/edit-sale/{sale['id']}">Edit</a>
                <form class="action-form" method="POST" action="/delete-sale/{sale['id']}" onsubmit="return confirm('Delete this sale?');">
                    <button class="btn btn-red" type="submit">Delete</button>
                </form>
            </td>
        </tr>
        """

    return f"""
    {STYLE}
    {nav("💰 Sales")}
    <div class="container">
        <h1>Sales Management</h1>
        <a class="btn" href="/add-sale">+ Add Sale</a>
        <table>
            <tr><th>Customer</th><th>Vehicle</th><th>Sale Price</th><th>Date</th><th>Salesperson</th><th>Actions</th></tr>
            {rows}
        </table>
    </div>
    """

@app.route("/add-sale", methods=["GET", "POST"])
def add_sale():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        conn = get_db()
        conn.execute("""
            INSERT INTO sales
            (customer_name, vehicle, sale_price, sale_date, salesperson)
            VALUES (?, ?, ?, ?, ?)
        """, (
            request.form["customer_name"], request.form["vehicle"],
            float(request.form["sale_price"]), request.form["sale_date"],
            request.form["salesperson"]
        ))
        conn.execute("UPDATE cars SET status='Sold' WHERE name=?", (request.form["vehicle"],))
        conn.commit()
        conn.close()
        return redirect("/sales")

    return f"""
    {STYLE}
    {nav("💰 Add Sale")}
    <div class="container"><div class="form-box">
        <h2>Add New Sale</h2>
        <form method="POST">
            <input class="input" type="text" name="customer_name" placeholder="Customer Name" required>
            <input class="input" type="text" name="vehicle" placeholder="Vehicle Sold" required>
            <input class="input" type="number" step="0.01" name="sale_price" placeholder="Sale Price" required>
            <input class="input" type="date" name="sale_date" required>
            <input class="input" type="text" name="salesperson" placeholder="Salesperson" value="Abdul Hamdel" required>
            <button class="login-btn" type="submit">Save Sale</button>
        </form>
    </div></div>
    """

@app.route("/edit-sale/<int:sale_id>", methods=["GET", "POST"])
def edit_sale(sale_id):
    if "user" not in session:
        return redirect("/login")

    conn = get_db()
    sale = conn.execute("SELECT * FROM sales WHERE id=?", (sale_id,)).fetchone()

    if sale is None:
        conn.close()
        return redirect("/sales")

    if request.method == "POST":
        conn.execute("""
            UPDATE sales
            SET customer_name=?, vehicle=?, sale_price=?, sale_date=?, salesperson=?
            WHERE id=?
        """, (
            request.form["customer_name"], request.form["vehicle"],
            float(request.form["sale_price"]), request.form["sale_date"],
            request.form["salesperson"], sale_id
        ))
        conn.commit()
        conn.close()
        return redirect("/sales")

    conn.close()

    return f"""
    {STYLE}
    {nav("✏️ Edit Sale")}
    <div class="container"><div class="form-box">
        <h2>Edit Sale</h2>
        <form method="POST">
            <input class="input" type="text" name="customer_name" value="{sale['customer_name']}" required>
            <input class="input" type="text" name="vehicle" value="{sale['vehicle']}" required>
            <input class="input" type="number" step="0.01" name="sale_price" value="{sale['sale_price']}" required>
            <input class="input" type="date" name="sale_date" value="{sale['sale_date']}" required>
            <input class="input" type="text" name="salesperson" value="{sale['salesperson']}" required>
            <button class="login-btn" type="submit">Update Sale</button>
        </form>
    </div></div>
    """

@app.route("/delete-sale/<int:sale_id>", methods=["POST"])
def delete_sale(sale_id):
    if "user" not in session:
        return redirect("/login")
    conn = get_db()
    conn.execute("DELETE FROM sales WHERE id=?", (sale_id,))
    conn.commit()
    conn.close()
    return redirect("/sales")

@app.route("/appointments")
def appointments_page():
    if "user" not in session:
        return redirect("/login")

    conn = get_db()
    appointments = conn.execute("SELECT * FROM appointments ORDER BY id DESC").fetchall()
    conn.close()

    rows = ""
    for appt in appointments:
        rows += f"""
        <tr>
            <td>{appt['customer_name']}</td>
            <td>{appt['phone']}</td>
            <td>{appt['vehicle']}</td>
            <td>{appt['appointment_date']}</td>
            <td>{appt['appointment_time']}</td>
            <td>{appt['status']}</td>
            <td>
                <a class="btn btn-blue" href="/edit-appointment/{appt['id']}">Edit</a>
                <form class="action-form" method="POST" action="/delete-appointment/{appt['id']}" onsubmit="return confirm('Delete this appointment?');">
                    <button class="btn btn-red" type="submit">Delete</button>
                </form>
            </td>
        </tr>
        """

    return f"""
    {STYLE}
    {nav("📅 Appointments")}
    <div class="container">
        <h1>Test Drive Appointments</h1>
        <a class="btn" href="/add-appointment">+ Add Appointment</a>
        <table>
            <tr><th>Customer</th><th>Phone</th><th>Vehicle</th><th>Date</th><th>Time</th><th>Status</th><th>Actions</th></tr>
            {rows}
        </table>
    </div>
    """

@app.route("/add-appointment", methods=["GET", "POST"])
def add_appointment():
    if "user" not in session:
        return redirect("/login")

    if request.method == "POST":
        conn = get_db()
        conn.execute("""
            INSERT INTO appointments
            (customer_name, phone, vehicle, appointment_date, appointment_time, status)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            request.form["customer_name"], request.form["phone"], request.form["vehicle"],
            request.form["appointment_date"], request.form["appointment_time"], request.form["status"]
        ))
        conn.commit()
        conn.close()
        return redirect("/appointments")

    return f"""
    {STYLE}
    {nav("📅 Add Appointment")}
    <div class="container"><div class="form-box">
        <h2>Add Test Drive Appointment</h2>
        <form method="POST">
            <input class="input" type="text" name="customer_name" placeholder="Customer Name" required>
            <input class="input" type="text" name="phone" placeholder="Phone Number" required>
            <input class="input" type="text" name="vehicle" placeholder="Vehicle, example BMW X5" required>
            <input class="input" type="date" name="appointment_date" required>
            <input class="input" type="time" name="appointment_time" required>
            <select class="input" name="status">
                <option>Scheduled</option>
                <option>Completed</option>
                <option>Cancelled</option>
                <option>Rescheduled</option>
            </select>
            <button class="login-btn" type="submit">Save Appointment</button>
        </form>
    </div></div>
    """

@app.route("/edit-appointment/<int:appointment_id>", methods=["GET", "POST"])
def edit_appointment(appointment_id):
    if "user" not in session:
        return redirect("/login")

    conn = get_db()
    appt = conn.execute("SELECT * FROM appointments WHERE id=?", (appointment_id,)).fetchone()

    if appt is None:
        conn.close()
        return redirect("/appointments")

    if request.method == "POST":
        conn.execute("""
            UPDATE appointments
            SET customer_name=?, phone=?, vehicle=?, appointment_date=?, appointment_time=?, status=?
            WHERE id=?
        """, (
            request.form["customer_name"], request.form["phone"], request.form["vehicle"],
            request.form["appointment_date"], request.form["appointment_time"],
            request.form["status"], appointment_id
        ))
        conn.commit()
        conn.close()
        return redirect("/appointments")

    conn.close()

    return f"""
    {STYLE}
    {nav("✏️ Edit Appointment")}
    <div class="container"><div class="form-box">
        <h2>Edit Appointment</h2>
        <form method="POST">
            <input class="input" type="text" name="customer_name" value="{appt['customer_name']}" required>
            <input class="input" type="text" name="phone" value="{appt['phone']}" required>
            <input class="input" type="text" name="vehicle" value="{appt['vehicle']}" required>
            <input class="input" type="date" name="appointment_date" value="{appt['appointment_date']}" required>
            <input class="input" type="time" name="appointment_time" value="{appt['appointment_time']}" required>
            <select class="input" name="status">
                <option value="Scheduled" {"selected" if appt["status"] == "Scheduled" else ""}>Scheduled</option>
                <option value="Completed" {"selected" if appt["status"] == "Completed" else ""}>Completed</option>
                <option value="Cancelled" {"selected" if appt["status"] == "Cancelled" else ""}>Cancelled</option>
                <option value="Rescheduled" {"selected" if appt["status"] == "Rescheduled" else ""}>Rescheduled</option>
            </select>
            <button class="login-btn" type="submit">Update Appointment</button>
        </form>
    </div></div>
    """

@app.route("/delete-appointment/<int:appointment_id>", methods=["POST"])
def delete_appointment(appointment_id):
    if "user" not in session:
        return redirect("/login")
    conn = get_db()
    conn.execute("DELETE FROM appointments WHERE id=?", (appointment_id,))
    conn.commit()
    conn.close()
    return redirect("/appointments")


@app.route("/invoice/<int:sale_id>")
def invoice(sale_id):
    if "user" not in session:
        return redirect("/login")

    conn = get_db()
    sale = conn.execute("SELECT * FROM sales WHERE id=?", (sale_id,)).fetchone()
    conn.close()

    if sale is None:
        return redirect("/sales")

    buffer = BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    width, height = letter

    pdf.setFont("Helvetica-Bold", 22)
    pdf.drawString(50, height - 60, "Hamdel Auto Sales")

    pdf.setFont("Helvetica", 12)
    pdf.drawString(50, height - 85, "Professional Vehicle Sales Invoice")
    pdf.drawString(50, height - 105, "Owner: Abdul Hamdel")

    pdf.line(50, height - 125, 550, height - 125)

    pdf.setFont("Helvetica-Bold", 16)
    pdf.drawString(50, height - 160, f"Invoice #{sale['id']}")

    pdf.setFont("Helvetica", 12)
    pdf.drawString(50, height - 200, f"Customer Name: {sale['customer_name']}")
    pdf.drawString(50, height - 225, f"Vehicle Sold: {sale['vehicle']}")
    pdf.drawString(50, height - 250, f"Sale Price: ${sale['sale_price']:,.2f}")
    pdf.drawString(50, height - 275, f"Sale Date: {sale['sale_date']}")
    pdf.drawString(50, height - 300, f"Salesperson: {sale['salesperson']}")

    pdf.line(50, height - 330, 550, height - 330)

    pdf.setFont("Helvetica-Bold", 14)
    pdf.drawString(50, height - 365, "Thank you for choosing Hamdel Auto Sales!")

    pdf.setFont("Helvetica", 10)
    pdf.drawString(50, 60, "This invoice was generated by Hamdel Auto Sales Management System.")

    pdf.save()
    buffer.seek(0)

    return send_file(
        buffer,
        as_attachment=True,
        download_name=f"invoice_{sale['id']}.pdf",
        mimetype="application/pdf"
    )


@app.route("/login", methods=["GET","POST"])
def login():
    error = ""
    if request.method == "POST":
        if request.form["username"] == ADMIN_USER and request.form["password"] == ADMIN_PASS:
            session["user"] = ADMIN_USER
            return redirect("/dashboard")
        error = "Invalid username or password"

    return f"""
    {STYLE}
    <div class="login-page"><div class="login-box">
        <h2>🚘 Admin Login</h2>
        <p class="error">{error}</p>
        <form method="POST">
            <input class="input" type="text" name="username" placeholder="Username" required>
            <input class="input" type="password" name="password" placeholder="Password" required>
            <button class="login-btn" type="submit">Sign In</button>
        </form>
        <p class="small"><a href="/forgot-password">Forgot Password?</a></p>
        <p class="small"><a href="/">Back to Home</a></p>
    </div></div>
    """

@app.route("/forgot-password")
def forgot_password():
    return f"""
    {STYLE}
    <div class="login-page"><div class="login-box">
        <h2>🔐 Password Recovery</h2>
        <p>Please contact Hamdel Auto Sales Administration to reset your password.</p>
        <p class="small"><a href="/login">Back to Login</a></p>
    </div></div>
    """

@app.route("/dashboard")
def dashboard():
    if "user" not in session:
        return redirect("/login")

    conn = get_db()
    total = conn.execute("SELECT COUNT(*) FROM cars").fetchone()[0]
    available = conn.execute("SELECT COUNT(*) FROM cars WHERE status='Available'").fetchone()[0]
    sold = conn.execute("SELECT COUNT(*) FROM cars WHERE status='Sold'").fetchone()[0]
    customers = conn.execute("SELECT COUNT(*) FROM customers").fetchone()[0]
    sales_count = conn.execute("SELECT COUNT(*) FROM sales").fetchone()[0]
    revenue = conn.execute("SELECT COALESCE(SUM(sale_price), 0) FROM sales").fetchone()[0]
    appointments = conn.execute("SELECT COUNT(*) FROM appointments").fetchone()[0]
    conn.close()

    return f"""
    {STYLE}
    {nav("🚗 Hamdel Auto Sales Dashboard")}
    <div class="container">
        <h1>Welcome Abdul Hamdel</h1>
        <div class="stats">
            <div class="stat"><h2>{total}</h2><p>Total Vehicles</p></div>
            <div class="stat"><h2>{available}</h2><p>Available Vehicles</p></div>
            <div class="stat"><h2>{sold}</h2><p>Sold Vehicles</p></div>
            <div class="stat"><h2>{customers}</h2><p>Total Customers</p></div>
            <div class="stat"><h2>{sales_count}</h2><p>Total Sales</p></div>
            <div class="stat"><h2>${revenue:,.2f}</h2><p>Total Revenue</p></div>
            <div class="stat"><h2>{appointments}</h2><p>Appointments</p></div>
        </div>
        <br>
        <a class="btn" href="/add-car">+ Add Vehicle</a>
        <a class="btn btn-blue" href="/customers">Manage Customers</a>
        <a class="btn btn-blue" href="/sales">Manage Sales</a>
        <a class="btn btn-blue" href="/appointments">Manage Appointments</a>
    </div>
    """

@app.route("/logout")
def logout():
    session.clear()
    return redirect("/")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080, debug=True)
