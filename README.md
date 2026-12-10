# Hospital Emergency Patient Management System

A Streamlit-based prototype for managing emergency patient registration,
triage priority, doctor allocation, treatment progress, discharge
records, and operational history.

> **Important:** This project is a demonstration/prototype, not a
> clinically validated hospital information system. Do not enter real
> patient-identifiable or confidential health information. The current
> version stores data in a local SQLite database. Streamlit Community
> Cloud does not provide durable storage for files written to the app's
> local filesystem, so records may be lost after an app restart,
> rebuild, or redeployment. Use sample/dummy data only until persistent,
> secured database storage and appropriate privacy, access-control,
> audit, backup, and compliance safeguards are implemented.

## Live application

After deployment, add the public Streamlit app URL here:

`https://hospital-emergency-management-system-coqhqbws3zu5eabwkb6ozu.streamlit.app/`

## Source repository

[GitHub
repository](https://github.com/abhijitdutta00/hospital-emergency-management-system)

## Features

### Patient registration and records

-   Register patients with an ID, name, age, severity level, required
    specialization, and estimated treatment duration.
-   Record the patient's actual local arrival timestamp at registration.
-   Keep the patient registration form collapsed by default.
-   View the complete patient register in a separate expandable section.
-   Support repeat registration workflows and bulk patient import from
    CSV or Excel files.
-   Search and filter patient records in the master history view.

### Triage and waiting queue

-   Assign a calculated priority using severity, elapsed waiting time,
    and an age adjustment for patients younger than five or older than
    65.
-   Recalculate waiting-patient priority when the queue is rebuilt.
-   Record priority changes in a priority history.
-   Allow severity changes while a patient is waiting.
-   Order the waiting queue by calculated priority, with arrival time
    used to break ties.

**Priority calculation implemented in the current code:**

`Priority = (10 × severity) + (2 × floor(waiting minutes / 5)) + age bonus`

The age bonus is 5 for patients younger than 5 or older than 65;
otherwise it is 0. This is an application rule for this prototype, not a
validated clinical triage scale.

### Doctor management and allocation

-   Register doctors with a doctor ID, name, and specialization.
-   View the complete doctor register in a separate expandable section.
-   Track doctor availability and the patient currently assigned to each
    doctor.
-   Support manual assignment when the doctor's specialization matches
    the patient's required specialization and the doctor is available.
-   Support automatic assignment of waiting patients to available
    doctors with matching specializations.

### Treatment and discharge tracking

-   Capture the actual treatment-start timestamp when a doctor is
    assigned.
-   Calculate an expected finish time from the configured treatment
    duration.
-   Do not automatically discharge a patient when the expected finish
    time passes.
-   Record actual finish and discharge timestamps only when the patient
    is explicitly discharged.
-   Release the assigned doctor after discharge and attempt to allocate
    waiting patients.

### Dashboard, history, and data management

-   Display the current local date and time, patient counts, queue
    information, and operational statistics.
-   Provide a master patient-and-doctor history view, with
    patient/doctor search and status filtering.
-   Retain chronological treatment history and priority history.
-   Export a SQLite database backup from the application.
-   Remove individual records and clear all records with confirmation
    controls.

## Technology stack

-   **Python** --- application logic
-   **Streamlit** --- web interface
-   **SQLite** --- local persistence
-   **OpenPyXL** --- Excel workbook import/export support
-   **Python standard library** --- CSV handling, date/time, queues,
    serialization, and database access

The current `requirements.txt` contains:

``` text
streamlit
openpyxl
```

The interface intentionally uses native Streamlit components and avoids
Pandas, `st.dataframe`, and `st.table` because the original Windows
development environment had a native Pandas DLL loading restriction.

## Project structure

``` text
hospital-emergency-management-system/
├── app.py             # Streamlit user interface and workflows
├── hospital.py        # Patient, doctor, queue, history, and SQLite logic
├── requirements.txt   # Python package dependencies
├── .gitignore         # Excludes local environment, database, and secrets
└── README.md          # Project documentation
```

At runtime, the application creates or uses:

``` text
hospital_data.db
```

This database is intentionally excluded from Git. Do not commit database
files, patient records, secrets, virtual environments, or local backup
files to a public repository.

## Run locally on Windows

### 1. Install Python

Install a supported Python version. The deployment was configured to use
Python 3.12. A matching local Python installation is recommended for
consistency.

### 2. Clone the repository

Open PowerShell:

``` powershell
git clone https://github.com/abhijitdutta00/hospital-emergency-management-system.git
cd hospital-emergency-management-system
```

### 3. Create and activate a virtual environment

``` powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation in the current terminal session, run:

``` powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass
.\venv\Scripts\Activate.ps1
```

### 4. Install dependencies

``` powershell
python -m pip install -r requirements.txt
```

### 5. Start the application

``` powershell
python -m streamlit run app.py
```

Streamlit will print a local URL, normally:

`http://localhost:8501`

To stop the server, press `Ctrl+C` in the terminal.

## Deploy on Streamlit Community Cloud

1.  Push the project to GitHub.
2.  Sign in to [Streamlit Community Cloud](https://share.streamlit.io/)
    using GitHub.
3.  Choose **Create app**.
4.  Select this repository:
    `abhijitdutta00/hospital-emergency-management-system`.
5.  Select the `main` branch.
6.  Set **Main file path** to `app.py` (not `streamlit_app.py`).
7.  Choose Python 3.12 in Advanced settings, if available.
8.  Leave Secrets empty unless the application later requires configured
    credentials.
9.  Click **Deploy**.

The deployed app URL will be shown by Streamlit after a successful
deployment. Add that URL to the Live application section above.

### Cloud database limitation

The application currently writes `hospital_data.db` to the app's local
filesystem. That is suitable for local development, but it is not a
durable database architecture for Streamlit Community Cloud. Do not rely
on this local SQLite file for production records or long-term storage.
Before any real-world use, migrate persistence to a managed database
with authentication, authorization, encrypted transport/storage,
backups, audit logging, and a documented recovery process.

## Update the deployed application

After editing the code locally, run these commands from the project
folder:

``` powershell
git status
git add app.py hospital.py requirements.txt README.md .gitignore
git commit -m "Describe the update"
git push origin main
```

Streamlit Community Cloud watches the connected GitHub repository and
normally rebuilds/redeploys when new commits are pushed to the
configured branch.

If a file was not changed, Git simply ignores it during the commit.
Review `git status` before committing.

## Data and security notes

-   `.gitignore` excludes `venv/`, `__pycache__/`, Python bytecode,
    `.env`, Streamlit secrets, and `*.db` files.
-   The SQLite database and downloaded backups may contain sensitive
    records. Store them securely and never upload them to a public
    repository.
-   A public GitHub repository makes committed source code visible to
    everyone. Never put passwords, access tokens, API keys, patient
    data, or other secrets in source files or commits.
-   If a secret is accidentally committed, deleting it in a later commit
    does not remove it from Git history; rotate/revoke the exposed
    secret.
-   The current prototype does not provide a complete hospital-grade
    authentication, authorization, audit, or compliance framework.

## Current limitations and future improvements

Potential next steps before production use:

-   Replace local SQLite persistence on Streamlit Community Cloud with a
    managed persistent database.
-   Add user authentication, role-based access, and session management.
-   Add a proper audit trail for changes to patient, doctor, treatment,
    and discharge records.
-   Add automated, tested database backups and restore procedures.
-   Validate triage and priority rules with qualified clinical
    stakeholders before any clinical use.
-   Add automated tests for registration, priority updates, allocation,
    discharge, persistence, and data import.
-   Add deployment monitoring and error handling.

## Development and publication workflow

The project was developed locally in Visual Studio Code on Windows, with
the source maintained in Git and published to GitHub. The Git workflow
used was:

1.  Install Git for Windows and make it available in PowerShell.
2.  Configure the Git commit name and email.
3.  Initialise the local repository with `git init`.
4.  Add `.gitignore` to keep local databases and environment files out
    of source control.
5.  Stage the application source and dependency file.
6.  Create the first commit.
7.  Connect the local repository to the GitHub remote.
8.  Push the `main` branch to GitHub.
9.  Connect Streamlit Community Cloud to the GitHub repository and
    configure `app.py` as the entry point.

Git identity is commit metadata; it is not the GitHub account password.
GitHub authentication is handled separately through the
browser/credential manager.

## License

No license has been added yet. Unless a license is added to this
repository, others do not automatically receive permission to reuse,
modify, or distribute the code.
