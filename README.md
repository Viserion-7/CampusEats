# CampusEats | IIM Raipur

A campus food ordering and management information system developed using Django. CampusEats connects students, restaurant managers, and campus administrators through a unified platform for food ordering, restaurant operations, payment tracking, inventory management, and management reporting.

## Project Overview

CampusEats is designed to digitise the campus food ordering process at IIM Raipur. It provides students with a convenient way to explore campus outlets and place orders, while enabling restaurant managers to manage operations and campus administrators to monitor overall performance.

The system also incorporates a **Management Information System (MIS)** and **Decision Support System (DSS)** to support operational monitoring and data-driven decision-making.

## Technology Stack

| Component | Technology |
|---|---|
| Backend | Python, Django |
| Frontend | HTML, CSS, JavaScript |
| UI Rendering | Django Templates |
| Database | SQLite |
| Authentication | Django Authentication |
| Development Environment | Local deployment |

## User Roles

### 1. Student
- Register and log in.
- Explore campus restaurants.
- Browse menus and manage cart.
- Place food orders.
- Choose available payment methods, including Add to Debt.
- Track order status and pickup tokens.
- View outstanding debt and repayment history.

### 2. Restaurant Manager
- Access outlet-specific dashboard.
- Manage menu availability.
- View and process incoming orders.
- Update order status.
- Verify payments and pickup tokens.
- Monitor inventory.
- View student debts for their outlet.
- Record cash and UPI repayments.

### 3. Campus Administrator
- Access the campus-wide management dashboard.
- Monitor overall operational performance.
- View restaurant-wise performance.
- Analyse sales and demand patterns.
- Access management reports.
- Monitor outstanding student debt across outlets.

## Implemented Modules

### Customer Ordering
- Restaurant listings and menu browsing.
- Shopping cart and checkout.
- Order creation and tracking.
- Pickup token generation.
- Payment method selection.

### Restaurant Operations
- Restaurant-specific manager access.
- Order queue and status management.
- Menu availability management.
- Payment verification.
- Pickup token verification.
- Inventory tracking and stock restoration for rejected orders.

### Student Debt Management
- Add eligible orders to student debt.
- Maintain restaurant-wise outstanding balances.
- Record partial and full repayments.
- Support cash and UPI counter repayments.
- Maintain debt, repayment, and reversal transaction history.
- Provide student and manager debt views.

### Management Information System (MIS)
- Campus-level dashboard and KPIs.
- Restaurant performance comparisons.
- Sales analytics.
- Order monitoring.
- Peak-hour demand analysis.
- Management reports.

### Decision Support System (DSS)
- Demand pattern analysis.
- Outlet-level performance comparison.
- Operational insights to support campus management decisions.

## Campus Outlets

The system is configured with five campus restaurant outlets:

1. B1 Café
2. Amul
3. Nescafé
4. Café Coffee Day
5. Pizza Box

## Project Structure

The project follows a modular Django application structure.

| Application | Responsibility |
|---|---|
| `accounts` | User authentication, roles and access management |
| `restaurants` | Restaurant information and manager association |
| `menu` | Menu categories and food items |
| `orders` | Cart, order creation and order processing |
| `payments` | Payment records and verification |
| `inventory` | Restaurant inventory management |
| `debts` | Student debt and repayment ledger |

The project also includes Django templates for the frontend, static assets for styling, and project-level configuration.

## Installation and Setup

### Prerequisites
- Python installed
- Git
- Windows PowerShell or Command Prompt

### 1. Clone the repository

```bash
git clone https://github.com/Viserion-7/CampusEats
cd CampusEats
```

### 2. Create a virtual environment

```bash
python -m venv .venv
```

### 3. Activate the environment

**PowerShell**

```powershell
.venv\Scripts\Activate.ps1
```

**Command Prompt (CMD)**

```cmd
.venv\Scripts\activate.bat
```

### 4. Install dependencies

```bash
pip install -r requirements.txt
```

### 5. Apply database migrations

```bash
python manage.py migrate
```

### 6. Set up restaurant managers

A custom Django management command is provided to configure restaurant manager accounts.

```bash
python manage.py setup_managers
```

### 7. Add or manage sample data

Use the Django shell to add or update application data:

```bash
python