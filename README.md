# 🩸 Blood Donation Management System
### Professional Desktop Application — Python + CustomTkinter + MySQL

---

## 📁 Folder Structure

```
BloodDonationMS/
│
├── main.py                     ← Application entry point
├── requirements.txt
│
├── config/
│   └── settings.py             ← DB config, palette, app constants
│
├── database/
│   ├── schema.sql              ← Full MySQL schema (run this first)
│   └── db_connection.py        ← Connection pool + query helpers
│
├── models/
│   └── user_model.py           ← User dataclass / ORM row mapper
│
├── controllers/
│   └── auth_controller.py      ← Login / logout business logic
│
├── gui/
│   ├── login_page.py           ← Login screen (hero + form)
│   └── dashboard.py            ← Main app shell (sidebar + topbar)
│
├── utils/
│   ├── session.py              ← Active user session tracker
│   ├── validators.py           ← Input validation helpers
│   └── security.py             ← bcrypt hashing / verification
│
├── modules/                    ← Feature modules (next steps)
├── reports/output/             ← Generated PDFs / Excel
├── assets/                     ← Icons, images
└── logs/app.log                ← Runtime log file
```

---

## ⚙️ Setup Instructions

### Step 1 — Install Python
Download Python 3.11+ from https://python.org  
Make sure to check **"Add Python to PATH"** during install.

---

### Step 2 — Install dependencies

Open terminal in the project folder and run:

```bash
pip install -r requirements.txt
```

---

### Step 3 — Setup MySQL

1. Install **MySQL Community Server** from https://dev.mysql.com/downloads/
2. Start the MySQL service
3. Open MySQL Workbench or MySQL Shell

---

### Step 4 — Import the Database

In MySQL Shell or Workbench, run:

```sql
SOURCE /full/path/to/BloodDonationMS/database/schema.sql;
```

Or from terminal:

```bash
mysql -u root -p < database/schema.sql
```

This creates the `blood_donation_db` database, all tables, triggers, and seeds the default users.

---

### Step 5 — Configure Database Password

Open `config/settings.py` and update:

```python
DB_CONFIG = {
    "host":     "localhost",
    "user":     "root",
    "password": "YOUR_MYSQL_PASSWORD_HERE",   # ← change this
    "database": "blood_donation_db",
}
```

---

### Step 6 — Run the Application

```bash
python main.py
```

---

## 🔑 Default Login Credentials

| Role  | Username | Password   |
|-------|----------|------------|
| Admin | `admin`  | `Admin@123` |
| Staff | `staff1` | `Admin@123` |

> **Note:** Change passwords after first login in production.

---

## 🛠 Open in VS Code

```bash
cd BloodDonationMS
code .
```

Set your Python interpreter:  
`Ctrl+Shift+P` → "Python: Select Interpreter" → choose Python 3.11+

Run `main.py` with the green ▶ button or `F5`.

---

## 📦 Libraries Used

| Library | Purpose |
|---------|---------|
| `customtkinter` | Modern GUI widgets |
| `mysql-connector-python` | MySQL database driver |
| `bcrypt` | Password hashing |
| `reportlab` | PDF report generation |
| `matplotlib` | Charts and analytics |
| `openpyxl` | Excel report export |
| `Pillow` | Image handling |

---

## 🔐 Security Features

- **bcrypt** password hashing (cost factor 12)
- **Brute-force protection** — account locks after 5 failed attempts
- **Role-based access** — Admin vs Staff permissions
- **Session management** — auto-timeout after 60 minutes of inactivity
- **Activity logging** — all logins/logouts written to `activity_logs` table

---

## 🗄 Database Tables

| Table | Purpose |
|-------|---------|
| `users` | Authentication & roles |
| `donors` | Donor profiles |
| `donations` | Donation history |
| `blood_inventory` | Available stock per blood group |
| `blood_requests` | Hospital requests |
| `hospitals` | Hospital registry |
| `appointments` | Scheduled appointments |
| `notifications` | System alerts |
| `activity_logs` | Audit trail |



## 📸 Screenshots

![Login](screenshots/login.png)

![Dashboard](screenshots/dashboard.png)

![Donors](screenshots/donors.png)

![Inventory](screenshots/inventory.png)

![Requests](screenshots/requests.png)

![Hospitals](screenshots/hospitals.png)

![Appointments](screenshots/appointments.png)
