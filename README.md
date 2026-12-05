# UniFix

UniFix is a university IT support portal for Cebu Institute of Technology – University (CIT-U). Its Project Development 2 core feature is the support-ticket workflow: University Personnel submit and track IT issues, and IT Support Administrators review reports, record fixes, and return resolved tickets to their original reporters.

## Core feature: support tickets

- Personnel can create a ticket, view its history, edit or delete it while it is pending, and see messages from IT.
- IT Support Administrators can review the full queue, change status, and send a report to the original staff member. Fixed issues can be marked **Solve / Done**.
- The submitted category, equipment, subject, description, attachment, and priority are read-only to administrators. The staff member sees the status and admin report on **My tickets**.
- The admin ticket form does not include a technician-assignment control.
- System Administrators can review and manage the ticket queue.
- Ticket records and their updates are stored in PostgreSQL. Each ticket is linked to its reporter; optional assignment and update-author relationships link to user accounts.
- Ticket pages require login. Ticket attachments are served through an access-controlled view.

## Standard account features

The project also includes registration, login/logout, role-based dashboards, and self-service profile viewing and editing. Public registration creates a University Personnel account. Authorized staff assign elevated roles through Django Admin.

## Requirements

- Python 3.10 or later
- PostgreSQL 14 or later (Supabase PostgreSQL is also supported)
- Visual Studio Code or another Python editor
- Internet access to install Python dependencies

## Local setup

1. Clone this repository and open its folder in a terminal.
2. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .venv\Scripts\Activate.ps1
   ```

3. Install the dependencies:

   ```powershell
   python -m pip install --upgrade pip
   pip install -r requirements.txt
   ```

4. Create a PostgreSQL database and user, or provision a Supabase PostgreSQL database. For a local PostgreSQL installation, a typical setup is:

   ```sql
   CREATE USER unifix_user WITH PASSWORD 'change-this-password';
   CREATE DATABASE unifix_db OWNER unifix_user;
   ```

5. Copy `.env.example` to `.env` and enter the database connection values and a random Django secret key. Keep `.env` private; it is excluded by `.gitignore`. Use `DB_SSLMODE=prefer` for a local PostgreSQL server and `DB_SSLMODE=require` for Supabase or another server requiring TLS.

   ```env
   DJANGO_SECRET_KEY=replace-with-a-long-random-secret
   DJANGO_DEBUG=True
   DJANGO_ALLOWED_HOSTS=127.0.0.1,localhost
   DB_NAME=unifix_db
   DB_USER=unifix_user
   DB_PASSWORD=change-this-password
   DB_HOST=127.0.0.1
   DB_PORT=5432
   DB_SSLMODE=prefer
   ```

6. Create the tables and first administrator account:

   ```powershell
   python manage.py migrate
   python manage.py createsuperuser
   ```

7. Start the development server:

   ```powershell
   python manage.py runserver
   ```

   Open `http://127.0.0.1:8000/`. Registration is at `/accounts/register/`; Django Admin is at `/admin/`.

## Ticket workflow

1. Register and sign in as University Personnel.
2. Choose **Submit a ticket**, enter the issue details, and optionally attach an image up to 5 MB.
3. View the ticket and its update history from **My tickets**. While the ticket is pending, its reporter can edit or delete it.
4. The ticket appears in the IT Support Administrator's queue for review.
5. The administrator writes a report describing the fix and selects **Solve / Done**.
6. The reporter sees the resolved status, fix details, and update history in **My tickets**.

To create operational test accounts, register personnel accounts through the UI. A System Administrator can assign **IT Support Administrator** and **IT Technician** roles in Django Admin. Do not use public registration to assign privileged roles.

## Routes

| Route | Purpose | Access |
|---|---|---|
| `/accounts/register/` | Create an account | Public |
| `/accounts/login/` | Sign in | Public |
| `/accounts/logout/` | End the session | Signed-in users, POST only |
| `/accounts/dashboard/` | Open the dashboard for the user's role | Signed-in users |
| `/accounts/profile/` | View own profile | Signed-in users |
| `/accounts/profile/edit/` | Edit own profile | Signed-in users |
| `/tickets/` | List own tickets or the support queue | Signed-in users, role-scoped |
| `/tickets/new/` | Submit a support ticket | University Personnel |
| `/tickets/<id>/` | View a ticket, status, resolution, and updates | Reporter, IT Support Administrator, or System Administrator; existing assigned technicians retain access to their tickets |

## Data and security notes

- Django models and migrations persist users, tickets, and ticket updates in PostgreSQL.
- Forms validate required ticket details, description length, image format, and image size. Resolving a ticket requires resolution notes.
- Role checks and owner/assignee querysets limit ticket access. Ticket deletion uses POST and CSRF protection.
- Passwords use Django's authentication hashing and configured password validators.
- `requirements.txt` lists the Django, PostgreSQL driver, environment, and image dependencies.

## Project scope

The support-ticket feature is the Project Development 2 vertical slice. Equipment borrowing, equipment inventory, maintenance history, notifications, and analytics remain future features.
