import pyodbc, secrets
from flask import Flask, render_template_string, request, redirect, url_for, session, flash
from flask_mail import Mail, Message
from flask_login import LoginManager, login_user, login_required, logout_user, UserMixin, current_user
import random
app = Flask(__name__)
app.secret_key = "super_secret_key"
app.config.update({
    "MAIL_SERVER": "smtp.rediffmailpro.com",
    "MAIL_PORT": 587,
    "MAIL_USE_TLS": True,
    "MAIL_USERNAME": "bhartendu@milaayaembroideries.com",
    "MAIL_PASSWORD": "Amway@7387181",
    "MAIL_DEFAULT_SENDER": "bhartendu@milaayaembroideries.com",
    "MAIL_SUPPRESS_SEND": False,
    "TESTING": False
})
mail = Mail(app)

DB_CONNECTION_STRING = (
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=SIDDHARTHPC\\SQLEXPRESS;"
    "DATABASE=MilayaDB;"
    "UID=sa;"
    "PWD=Siddharth@123"
)

login_manager = LoginManager()
login_manager.init_app(app)

BASE_CSS = """
<style>
  body {
      font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
      margin: 0;
      background-color: #f5f7fa;
      color: #333;
  }
  h2, h3 {
      color: #222;
      text-align: center;
      margin-top: 20px;
  }
  nav {
      background-color: #222;
      padding: 12px 20px;
      box-shadow: 0 2px 4px rgba(0,0,0,0.1);
  }
  nav a {
      color: #fff;
      text-decoration: none;
      margin-right: 20px;
      font-weight: 500;
      transition: color 0.3s;
  }
  nav a:hover {
      color: #1abc9c;
  }
  hr {
      border: none;
      border-top: 1px solid #ddd;
      margin: 0;
  }
  form {
      max-width: 480px;
      margin: 30px auto;
      background: #fff;
      padding: 25px;
      border-radius: 8px;
      box-shadow: 0 2px 10px rgba(0,0,0,0.05);
  }
  form input, form select, form textarea, form button {
      width: 100%;
      padding: 10px;
      margin-top: 6px;
      margin-bottom: 12px;
      border: 1px solid #ccc;
      border-radius: 5px;
      font-size: 14px;
  }
  form button {
      background-color: #1abc9c;
      color: white;
      border: none;
      cursor: pointer;
      font-weight: 600;
  }
  form button:hover {
      background-color: #17a589;
  }
  table {
      width: 90%;
      border-collapse: collapse;
      margin: 20px auto;
      background: #fff;
      box-shadow: 0 2px 10px rgba(0,0,0,0.05);
  }
  th, td {
      padding: 10px 14px;
      border-bottom: 1px solid #e6e6e6;
      text-align: left;
  }
  th {
      background-color: #f4f4f4;
      color: #333;
      text-transform: uppercase;
      font-size: 13px;
  }
  a {
      color: #1abc9c;
      text-decoration: none;
  }
  a:hover {
      text-decoration: underline;
  }
  .flash {
      background-color: #ecf0f1;
      color: #444;
      margin: 15px auto;
      width: 50%;
      padding: 10px;
      border-left: 4px solid #1abc9c;
  }
</style>
"""


NAVBAR_HTML = BASE_CSS + """
<nav style="background-color:#222;padding:10px;">
  <a href="{{ url_for('index') }}" style="color:white;text-decoration:none;margin-right:15px;">Home</a>
  {% if current_user.is_authenticated %}
    <a href="{{ url_for('dashboard') }}" style="color:white;text-decoration:none;margin-right:15px;">Dashboard</a>
    <a href="{{ url_for('logout') }}" style="color:white;text-decoration:none;">Logout</a>
  {% else %}
    <a href="{{ url_for('login') }}" style="color:white;text-decoration:none;margin-right:15px;">Login</a>
    <a href="{{ url_for('register') }}" style="color:white;text-decoration:none;">Register</a>
  {% endif %}
</nav>
<hr>
"""
class User(UserMixin):
    def __init__(self, id, username, role, email):
        self.id = id
        self.username = username
        self.role = role
        self.email = email

@login_manager.user_loader
def load_user(user_id):
    with pyodbc.connect(DB_CONNECTION_STRING) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT id, username, role, email FROM Users WHERE id=?", user_id)
        row = cursor.fetchone()
        if row:
            return User(row[0], row[1], row[2], row[3])
        return None

def send_email(subject, recipient, body):
    msg = Message(subject, sender=app.config['MAIL_USERNAME'], recipients=[recipient])
    msg.body = body
    mail.send(msg)

# ===================== USER ROUTES ==========================
@app.route('/register', methods=['GET', 'POST'])
def register():
    if request.method == "POST":
        username = request.form['username']
        password = request.form['password']
        email = request.form['email']
        employee_id = request.form['employee_id']
        phone = request.form['phone']
        role = request.form['role']
        if role == 'admin':
            flash('Admin registration is not allowed via web portal.')
            return redirect(url_for('register'))
        with pyodbc.connect(DB_CONNECTION_STRING) as conn:
            cur = conn.cursor()
            cur.execute("SELECT * FROM Users WHERE username=?", username)
            if cur.fetchone():
                flash('Username already exists.')
                return redirect(url_for('register'))
            cur.execute("INSERT INTO Users (username, password, email, employee_id, phone, role) VALUES (?,?,?,?,?,?)",
                        username, password, email, employee_id, phone, role)
            conn.commit()
            flash('Registration successful. You may login now.')
            send_email("Welcome!", email, "You have been registered for Milaya IT Ticketing.")
            return redirect(url_for('login'))
    return render_template_string(NAVBAR_HTML + """
    <h3>Register</h3>
    <form method="post">
        Username: <input name="username"><br>
        Password: <input name="password" type="password"><br>
        Email: <input name="email"><br>
        Employee ID: <input name="employee_id"><br>
        Phone: <input name="phone"><br>
        Role:
        <select name="role">
            <option value="employee">Employee</option>
        </select><br>
        <button type="submit">Register</button>
    </form>
    """)
    
@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        pwd = request.form["password"]
        with pyodbc.connect(DB_CONNECTION_STRING) as conn:
            cur = conn.cursor()
            cur.execute("SELECT id, username, password, role, email FROM Users WHERE username=?", username)
            row = cur.fetchone()
            if row and row[2] == pwd:
                user = User(row[0], row[1], row[3], row[4])
                login_user(user)
                return redirect(url_for("dashboard"))
            else:
                flash("Invalid credentials.")
    return render_template_string(NAVBAR_HTML + """
    <h3>Login</h3>
    <form method="post">
        Username: <input name="username"><br>
        Password: <input name="password" type="password"><br>
        <button type="submit">Login</button>
    </form>
    """)

@app.route("/logout")
@login_required
def logout():
    logout_user()
    flash("Logged out.")
    return redirect(url_for("index"))

@app.route("/")
def index():
    return render_template_string(NAVBAR_HTML + """
    <h2>Milaya Garments Pvt. Ltd. Ticketing System</h2>
    {% if current_user.is_authenticated %}
        <p>Welcome {{ current_user.username }} ({{ current_user.role }})</p>
        <a href="{{ url_for('dashboard') }}">Dashboard</a><br>
        <a href="{{ url_for('logout') }}">Logout</a>
    {% else %}
        <a href="{{ url_for('login') }}">Login</a><br>
        <a href="{{ url_for('register') }}">Register</a>
    {% endif %}
    """)

# ================== ROLE DASHBOARDS ===================
@app.route("/dashboard")
@login_required
def dashboard():
    if current_user.role == "employee":
        return redirect(url_for("employee_dashboard"))
    elif current_user.role == "support":
        return redirect(url_for("support_dashboard"))
    elif current_user.role == "admin":
        return redirect(url_for("admin_dashboard"))
    else:
        return "Unknown role!"

# Employee Dashboard: show requests, incidents, feedback
@app.route("/employee/dashboard")
@login_required
def employee_dashboard():
    user_id = current_user.id
    with pyodbc.connect(DB_CONNECTION_STRING) as conn:
        cur = conn.cursor()
        cur.execute("""
            SELECT t.id, t.type, t.service_category, t.subject, t.status,
                   CASE WHEN f.id IS NULL THEN 'Pending' ELSE 'Submitted' END AS feedback_status
            FROM Tickets t
            LEFT JOIN Feedback f ON t.id = f.ticket_id
            WHERE t.created_by=? ORDER BY t.created_at DESC
        """, user_id)
        tickets = cur.fetchall()
    return render_template_string(NAVBAR_HTML + """
    <h3>Your Requests</h3>
    <table border=1>
      <tr><th>ID</th><th>Type</th><th>Service</th><th>Subject</th><th>Status</th><th>Feedback</th></tr>
      {% for t in tickets %}
      <tr>
        <td>{{ t[0] }}</td><td>{{ t[1] }}</td><td>{{ t[2] }}</td><td>{{ t[3] }}</td><td>{{ t[4] }}</td>
        <td>
          {% if t[4] == 'Closed' and t[5] == 'Pending' %}
              <a href="{{ url_for('feedback', ticket_id=t[0]) }}">Provide Feedback</a>
          {% elif t[4] == 'Closed' and t[5] == 'Submitted' %}
              Feedback Submitted
          {% else %}
              –
          {% endif %}
        </td>
      </tr>
      {% endfor %}
    </table>
    """, tickets=tickets)

@app.route("/employee/new_ticket", methods=["GET", "POST"])
@login_required
def new_ticket():
    if request.method == "POST":
        service_category = request.form["service_category"]
        subject = request.form["subject"]
        description = request.form["description"]
        ticket_type = request.form["ticket_type"]
        priority = request.form.get("priority", "Normal")
        sr_number = secrets.token_hex(6).upper()

        with pyodbc.connect(DB_CONNECTION_STRING) as conn:
            cur = conn.cursor()

            # Dynamically assign to available support member
            cur.execute("""
                    SELECT 
                        u.id,
                        u.username,
                        u.email,
                        COUNT(t.id) AS open_tickets
                    FROM Users u
                    LEFT JOIN Tickets t
                        ON u.id = t.assigned_to
                        AND t.status = 'Open'
                    WHERE u.role = 'support'
                    GROUP BY u.id, u.username, u.email
                """)
            support_data = cur.fetchall()

# Check if there are support team members
            if not support_data:
                flash("No available support team member found.")
                return redirect(url_for("employee_dashboard"))

# Step 1: find all with zero open tickets

            zero_open = [s for s in support_data if s[3] == 0]

            if zero_open:
    # randomly assign to support member with zero open tickets
                assigned = random.choice(zero_open)
            else:
    # Step 2: find min open ticket count (least busy user)
                min_open = min([s[3] for s in support_data])
                least_busy = [s for s in support_data if s[3] == min_open]
                assigned = random.choice(least_busy)


            assigned_to, support_name, support_email, open_count = assigned
            print(f"Assigned to: {support_name} (Open tickets: {open_count})")

            # Insert new ticket with assigned_to field
            cur.execute("""
                INSERT INTO Tickets 
                (sr_number, type, service_category, subject, description, priority, status, created_by, assigned_to)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, sr_number, ticket_type, service_category, subject, description, 
                priority, "Open", current_user.id, assigned_to)
            conn.commit()

            # Send confirmation & assignment emails
            try:
                send_email("Ticket Raised", current_user.email, f"Your ticket #{sr_number} has been logged successfully.")
                send_email("New Ticket Assigned", support_email, 
                           f"Dear {support_name},\nYou have been assigned new Ticket #{sr_number}\nSubject: {subject}")
            except Exception as e:
                print("Email Error:", e)

            flash(f"Ticket #{sr_number} created and assigned to {support_name}")
            return redirect(url_for("employee_dashboard"))

    return render_template_string(NAVBAR_HTML + """
    <h3>New Request</h3>
    <form method="post">
        Type: <select name="ticket_type">
            <option>Service Request</option>
            <option>Incident Request</option>
        </select><br>
        Category:
        <select name="service_category">
            <option>IT Accessories</option><option>Network Issue</option>
            <option>Subscription Renewal</option><option>Email Issues</option>
            <option>ERP System</option><option>Others</option>
        </select><br>
        Subject: <input name="subject"><br>
        Description: <textarea name="description"></textarea><br>
        Priority:
        <select name="priority">
            <option>Low</option><option>Normal</option><option>High</option>
        </select><br>
        <button type="submit">Submit</button>
    </form>
    """)
@app.route("/support/dashboard", methods=["GET", "POST"])
@login_required
def support_dashboard():
    user_id = current_user.id

    with pyodbc.connect(DB_CONNECTION_STRING) as conn:
        cur = conn.cursor()

        # Resolve ticket action
        if request.method == "POST":
            ticket_id = request.form["ticket_id"]

            # Update status safely
            cur.execute("""
                UPDATE Tickets 
                SET status='Closed', closed_at=GETDATE() 
                WHERE id=? AND assigned_to=?
            """, ticket_id, user_id)
            conn.commit()

            # Fetch ticket and employee email safely
            cur.execute("""
                SELECT t.sr_number, u.email 
                FROM Tickets t 
                JOIN Users u ON t.created_by=u.id 
                WHERE t.id=? 
            """, ticket_id)
            row = cur.fetchone()

            # Prevent the "NoneType is not iterable" error
            if row:
                sr_number, emp_email = row
                try:
                    send_email("Ticket Resolved", emp_email, f"Your ticket #{sr_number} has been resolved successfully.")
                    send_email(
                        "Feedback Request",
                        current_user.email,
                        f"Please fill out the feedback form for ticket #{sr_number} (resolved)."
                    )
                except Exception as e:
                    print("Email sending failed:", e)
                flash(f"Ticket #{sr_number} resolved and notification sent.")
            else:
                flash("Error: Ticket not found or already closed.")

        # Always fetch assigned tickets even if no POST
        cur.execute("""
            SELECT id, sr_number, subject, priority, status 
            FROM Tickets 
            WHERE assigned_to=? 
            ORDER BY created_at DESC
        """, user_id)
        tickets = cur.fetchall() or []  # ensure iterable

    return render_template_string("""
    <h3>Assigned Tickets</h3>
    <form method="post">
        <table border=1>
            <tr><th>ID</th><th>SR</th><th>Subject</th><th>Priority</th><th>Status</th><th>Action</th></tr>
            {% for t in tickets %}
            <tr>
                <td>{{ t[0] }}</td><td>{{ t[1] }}</td><td>{{ t[2] }}</td>
                <td>{{ t[3] }}</td><td>{{ t[4] }}</td>
                <td>
                    {% if t[4] != 'Closed' %}
                        <button name="ticket_id" value="{{ t[0] }}">Resolve</button>
                    {% else %}
                        Done
                    {% endif %}
                </td>
            </tr>
            {% endfor %}
        </table>
    </form>
    """, tickets=tickets)



@app.route("/admin/dashboard", methods=["GET", "POST"])
@login_required
def admin_dashboard():
    if current_user.role != "admin":
        return "Unauthorized access!"

    with pyodbc.connect(DB_CONNECTION_STRING) as conn:
        cur = conn.cursor()
        # Ticket KPIs & List
        cur.execute("SELECT COUNT(*) FROM Tickets WHERE status='Open'")
        open_tickets = cur.fetchone()
        cur.execute("SELECT COUNT(*) FROM Tickets WHERE status='Closed'")
        closed_tickets = cur.fetchone()
        cur.execute("SELECT * FROM Tickets")
        all_tickets = cur.fetchall()
        
        # --- Support team CRUD logic ---
        if request.method == "POST":
            action = request.form.get("action")
            username = request.form.get("username")
            email = request.form.get("email")
            phone = request.form.get("phone")
            employee_id = request.form.get("employee_id")
            password = request.form.get("password")
            user_id = request.form.get("user_id")  # For update/delete
            if action == "add":
                cur.execute("INSERT INTO Users (username, password, email, employee_id, phone, role) VALUES (?, ?, ?, ?, ?, ?)",
                            username, password, email, employee_id, phone, "support")
                conn.commit()
                flash("Support team member added.")
            elif action == "update":
                cur.execute("UPDATE Users SET username=?, email=?, phone=?, employee_id=?, password=? WHERE id=? AND role='support'",
                            username, email, phone, employee_id, password, user_id)
                conn.commit()
                flash("Support team member updated.")
            elif action == "delete":
                cur.execute("DELETE FROM Users WHERE id=? AND role='support'", user_id)
                conn.commit()
                flash("Support team member deleted.")

        # Read support team for display
        cur.execute("SELECT id, username, email, employee_id, phone FROM Users WHERE role='support'")
        supports = cur.fetchall()

    # Render ALL features in single dashboard
    return render_template_string("""
    <h3>Admin Dashboard</h3>
    <p>Open Tickets: {{ open_tickets }}<br>Closed Tickets: {{ closed_tickets }}</p>
    <a href="{{ url_for('report') }}">Download Full Report</a>
    
    <h4>All Tickets:</h4>
    <table border=1>
        <tr>
            <th>ID</th><th>SR</th><th>Type</th>
            <th>Category</th><th>Subject</th><th>Status</th>
        </tr>
        {% for row in all_tickets %}
        <tr>
            <td>{{ row[0] }}</td><td>{{ row[1] }}</td><td>{{ row[2] }}</td>
            <td>{{ row[3] }}</td><td>{{ row[4] }}</td><td>{{ row[7] }}</td>
        </tr>
        {% endfor %}
    </table>

    <hr>
    <h3>Support Team Management</h3>
    <!-- Add support member -->
    <form method="post">
        <input type="hidden" name="action" value="add">
        Username: <input name="username" required>
        Password: <input name="password" required>
        Email: <input name="email" required>
        Employee ID: <input name="employee_id" required>
        Phone: <input name="phone" required>
        <button type="submit">Add Support Member</button>
    </form>

    <h4>Existing Support Team Members</h4>
    <table border=1>
        <tr><th>ID</th><th>Username</th><th>Email</th><th>Employee ID</th><th>Phone</th><th>Update</th><th>Delete</th></tr>
        {% for s in supports %}
        <form method="post">
        <tr>
            <td>{{ s[0] }}</td>
            <td><input name="username" value="{{ s[1] }}"></td>
            <td><input name="email" value="{{ s[2] }}"></td>
            <td><input name="employee_id" value="{{ s[3] }}"></td>
            <td><input name="phone" value="{{ s[4] }}"></td>
            <td>
                <input type="hidden" name="action" value="update">
                <input type="hidden" name="user_id" value="{{ s[0] }}">
                Password: <input name="password" placeholder="New or existing" required>
                <button type="submit">Update</button>
            </td>
            <td>
                <input type="hidden" name="action" value="delete">
                <input type="hidden" name="user_id" value="{{ s[0] }}">
                <button type="submit" onclick="return confirm('Are you sure?')">Delete</button>
            </td>
        </tr>
        </form>
        {% endfor %}
    </table>
    """, open_tickets=open_tickets, closed_tickets=closed_tickets, all_tickets=all_tickets, supports=supports)

@app.route("/admin/report")
@login_required
def report():
    # Output ticket report as CSV
    import csv, io
    output = io.StringIO()
    writer = csv.writer(output)
    with pyodbc.connect(DB_CONNECTION_STRING) as conn:
        cur = conn.cursor()
        cur.execute("SELECT * FROM Tickets")
        writer.writerow([desc[0] for desc in cur.description])
        for row in cur.fetchall():
            writer.writerow(row)
    return output.getvalue(), 200, {'Content-Type': 'text/csv'}

# Feedback form (after ticket closure)
@app.route("/feedback/<int:ticket_id>", methods=["GET", "POST"])
@login_required
def feedback(ticket_id):
    if request.method == "POST":
        service_speed = int(request.form["service_speed"])
        service_quality = int(request.form["service_quality"])
        issue_resolved = int(request.form["issue_resolved"])
        support_professionalism = int(request.form["support_professionalism"])
        comment = request.form.get("comment", "")

        with pyodbc.connect(DB_CONNECTION_STRING) as conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO Feedback 
                (ticket_id, user_id, service_speed, service_quality, issue_resolved, support_professionalism, comment)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, ticket_id, current_user.id, service_speed, service_quality, issue_resolved, support_professionalism, comment)
            conn.commit()

        flash("Thank you for your feedback! It has been recorded successfully.")
        return redirect(url_for("dashboard"))

    # Render feedback form
    return render_template_string(NAVBAR_HTML + """
    <h3>Ticket Feedback</h3>
    <p>Please rate the following aspects (1 = Poor, 5 = Excellent)</p>
    <form method="post">
        <label>Service Speed:</label>
        <select name="service_speed" required>
            <option value="1">1</option><option value="2">2</option>
            <option value="3">3</option><option value="4">4</option>
            <option value="5">5</option>
        </select><br><br>

        <label>Service Quality:</label>
        <select name="service_quality" required>
            <option value="1">1</option><option value="2">2</option>
            <option value="3">3</option><option value="4">4</option>
            <option value="5">5</option>
        </select><br><br>

        <label>Did your issue get resolved?</label>
        <select name="issue_resolved" required>
            <option value="1">1</option><option value="2">2</option>
            <option value="3">3</option><option value="4">4</option>
            <option value="5">5</option>
        </select><br><br>

        <label>How was the support team member’s professionalism?</label>
        <select name="support_professionalism" required>
            <option value="1">1</option><option value="2">2</option>
            <option value="3">3</option><option value="4">4</option>
            <option value="5">5</option>
        </select><br><br>

        <label>Additional feedback:</label><br>
        <textarea name="comment" rows="5" cols="40" placeholder="Your thoughts or suggestions..." required></textarea><br><br>

        <button type="submit">Submit Feedback</button>
    </form>
    """)

if __name__ == "__main__":
    app.run(debug=True, host="0.0.0.0")
