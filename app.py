import streamlit as st
import csv
from io import StringIO, BytesIO
from openpyxl import load_workbook
from hospital import Hospital, local_now


def form_heading(label):
    """Display a larger, easy-to-read heading above a form control."""
    st.markdown(f"#### {label}")


def render_table(rows, columns=None, detail_columns=None, key_prefix="table"):
    """Render a readable table with native Streamlit columns; avoids pandas."""
    if not rows:
        st.info("No records to display.")
        return

    visible_columns = columns or list(rows[0].keys())
    visible_columns = [column for column in visible_columns if any(column in row for row in rows)]
    if not visible_columns:
        st.info("No columns available.")
        return

    header_cols = st.columns(len(visible_columns), gap="small")
    for col, heading in zip(header_cols, visible_columns):
        col.markdown(f"**{heading}**")

    st.divider()
    for row_index, row in enumerate(rows):
        cells = st.columns(len(visible_columns), gap="small")
        for col, heading in zip(cells, visible_columns):
            value = row.get(heading, "—")
            if value is None or value == "":
                value = "—"
            col.write(str(value))

        if detail_columns:
            with st.expander("View complete record", expanded=False):
                detail_items = detail_columns if isinstance(detail_columns, list) else list(row.keys())
                detail_cols = st.columns(2, gap="medium")
                for item_index, field in enumerate(detail_items):
                    if field in row:
                        with detail_cols[item_index % 2]:
                            st.caption(field)
                            st.write("—" if row[field] in (None, "") else str(row[field]))
        if row_index < len(rows) - 1:
            st.divider()


st.set_page_config(
    page_title="Hospital Emergency Management",
    page_icon="🏥",
    layout="wide",
    initial_sidebar_state="expanded",
)




if "hospital" not in st.session_state:
    st.session_state.hospital = Hospital()
hospital = st.session_state.hospital

st.title("🏥 Hospital Emergency Patient Management System")
st.caption("Real-time patient registration, priority management and doctor allocation")

now_display = local_now()
st.subheader("Current Local Date & Time")
clock_date_col, clock_time_col, clock_zone_col = st.columns(3)
clock_date_col.metric("Date", now_display.strftime("%A, %d %B %Y"))
clock_time_col.metric("Local Time", now_display.strftime("%I:%M:%S %p"))
clock_zone_col.metric("Time Zone", now_display.tzname() or "System local time")

if st.button("↻ Refresh dashboard and time", key="refresh_clock"):
    st.rerun()


# Prominent data controls remain visible even when the sidebar is collapsed.
with st.container(border=True):
    st.subheader("Data Management")
    st.caption("Back up your database before clearing. This action permanently clears patient, doctor, treatment-history and priority-history tables.")
    backup_col, clear_col = st.columns([1, 1])
    with backup_col:
        st.download_button(
            "⬇ Download Database Backup",
            data=hospital.database_backup(),
            file_name="hospital_backup.db",
            mime="application/x-sqlite3",
            use_container_width=True,
        )
    with clear_col:
        clear_confirm = st.checkbox(
            "I understand this permanently deletes all patients, doctors and history",
            key="main_confirm_clear_all",
        )
        if st.button(
            "Clear All Tables & Hospital Data", type="primary",
            disabled=not clear_confirm, use_container_width=True,
            key="main_clear_all_button",
        ):
            hospital.clear_all()
            st.success("All hospital records have been cleared.")
            st.rerun()

st.sidebar.title("Hospital Controls")
now_display = local_now()
st.sidebar.markdown("**LOCAL DATE & TIME**")
st.sidebar.write(now_display.strftime("%A, %d %B %Y"))
st.sidebar.metric("Local Time", now_display.strftime("%I:%M:%S %p"))
st.sidebar.caption(now_display.tzname() or "System local time")
if st.sidebar.button("↻ Refresh Time & Dashboard", use_container_width=True):
    st.rerun()
if st.sidebar.button("⚙ Automatically Assign Waiting Patients", use_container_width=True):
    try:
        hospital.assign_patients()
        st.success("Automatic allocation completed.")
        st.rerun()
    except Exception as exc:
        st.error(f"Allocation failed: {exc}")
with st.sidebar.expander("Data management & backup", expanded=True):
    st.caption("Download a backup before removing records.")
    st.download_button(
        "⬇ Download database backup",
        data=hospital.database_backup(),
        file_name="hospital_backup.db",
        mime="application/x-sqlite3",
        use_container_width=True,
    )
    st.markdown("**Remove individual records**")
    if hospital.patients:
        patient_to_remove = st.selectbox(
            "Select patient",
            list(hospital.patients),
            format_func=lambda pid: f"{getattr(hospital.patients[pid], 'patient_name', 'Not provided')} · {pid} · {hospital.patients[pid].status}",
            key="remove_patient_select",
        )
        confirm_patient_remove = st.checkbox("I understand this permanently deletes the selected patient and linked history", key="confirm_patient_remove")
        if st.button("Delete selected patient", disabled=not confirm_patient_remove, use_container_width=True):
            try:
                hospital.remove_patient(patient_to_remove)
                st.success("Patient and linked records removed.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    else:
        st.caption("No patient records to remove.")

    if hospital.doctors:
        doctor_to_remove = st.selectbox(
            "Select doctor",
            list(hospital.doctors),
            format_func=lambda did: f"{hospital.doctors[did].name} · {did} · {hospital.doctors[did].specialization}",
            key="remove_doctor_select",
        )
        confirm_doctor_remove = st.checkbox("Confirm doctor removal", key="confirm_doctor_remove")
        if st.button("Delete selected doctor", disabled=not confirm_doctor_remove, use_container_width=True):
            try:
                hospital.remove_doctor(doctor_to_remove)
                st.success("Doctor removed.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    else:
        st.caption("No doctor records to remove.")


with st.sidebar.expander("Load Sample Data"):
    if st.button("Load Sample Hospital Data"):
        if hospital.patients or hospital.doctors:
            st.warning("Reset demo data before loading sample data.")
        else:
            doctors = [
                ("D01", "Dr. Sharma", "Cardiology"),
                ("D02", "Dr. Roy", "Neurology"),
                ("D03", "Dr. Das", "Orthopedics"),
                ("D04", "Dr. Sen", "General Medicine"),
            ]
            patients = [
                ("P101", "Ananya Sen", 72, 5, "Cardiology", 15),
                ("P102", "Rahul Das", 35, 3, "Neurology", 10),
                ("P103", "Mira Roy", 4, 4, "Orthopedics", 20),
                ("P104", "Arjun Ghosh", 45, 2, "General Medicine", 10),
                ("P105", "Sonia Dutta", 68, 4, "Cardiology", 15),
                ("P106", "Kabir Sen", 25, 5, "Neurology", 20),
                ("P107", "Ishita Paul", 50, 3, "General Medicine", 10),
                ("P108", "Rohan Roy", 30, 2, "Orthopedics", 15),
            ]
            for d in doctors:
                hospital.add_doctor(*d)
            for p in patients:
                patient_id, patient_name, age, severity, specialization, duration = p
                hospital.add_patient(patient_id, age, severity, specialization, duration, patient_name)
            st.success("Sample data loaded with actual registration timestamps.")
            st.rerun()

st.sidebar.caption("Records are stored locally in hospital_data.db and remain after restarting Streamlit.")

st.divider()
st.subheader("Bulk Patient Registration (Excel / CSV)")
st.caption("Required columns: patient_id, age, severity, specialization, treatment_duration. Add patient_name to include names. Each imported patient receives an actual arrival timestamp at import time.")
upload = st.file_uploader("Upload patient records", type=["csv", "xlsx"], key="bulk_patient_upload")
if upload is not None:
    if st.button("Import Patients", key="import_patients_button"):
        try:
            if upload.name.lower().endswith(".csv"):
                rows = list(csv.DictReader(StringIO(upload.getvalue().decode("utf-8-sig"))))
            else:
                workbook = load_workbook(BytesIO(upload.getvalue()), read_only=True, data_only=True)
                sheet = workbook.active
                values = sheet.iter_rows(values_only=True)
                headers = [str(v).strip().lower() if v is not None else "" for v in next(values)]
                rows = [dict(zip(headers, row)) for row in values if any(v is not None for v in row)]
            aliases = {
                "patient_id": ["patient_id", "patient id", "id"],
                "patient_name": ["patient_name", "patient name", "name", "full_name", "full name"],
                "age": ["age"],
                "severity": ["severity", "severity_level", "severity level"],
                "specialization": ["specialization", "specialisation", "required specialization", "required specialisation"],
                "treatment_duration": ["treatment_duration", "treatment duration", "duration_minutes"],
            }
            imported, errors = 0, []
            for line_no, row in enumerate(rows, start=2):
                normalized = {str(k).strip().lower(): v for k, v in row.items()}
                record = {}
                for field, choices in aliases.items():
                    found = next((normalized.get(choice) for choice in choices if choice in normalized), None)
                    record[field] = found
                try:
                    required_fields = ["patient_id", "age", "severity", "specialization", "treatment_duration"]
                    if any(record[k] is None or str(record[k]).strip() == "" for k in required_fields):
                        raise ValueError("one or more required fields are missing")
                    hospital.add_patient(
                        str(record["patient_id"]).strip(),
                        int(record["age"]), int(record["severity"]),
                        str(record["specialization"]).strip(), int(record["treatment_duration"]),
                        str(record.get("patient_name") or "Not provided").strip(),
                    )
                    imported += 1
                except Exception as row_error:
                    errors.append(f"Row {line_no}: {row_error}")
            hospital.assign_patients()
            st.success(f"Imported {imported} patient record(s).")
            if errors:
                st.warning(f"{len(errors)} row(s) were skipped. First 10 issues: " + " | ".join(errors[:10]))
            st.rerun()
        except Exception as exc:
            st.error(f"Import failed: {exc}")

with st.expander("Download bulk import template"):
    st.code("patient_id,patient_name,age,severity,specialization,treatment_duration\nP1001,Aarav Sen,42,4,Cardiology,20\nP1002,Diya Roy,29,2,Neurology,15", language="csv")

stats = hospital.get_statistics()
st.subheader("Hospital Overview")
a, b, c, d = st.columns(4)
a.metric("Total Patients", stats["Total Patients"])
b.metric("Waiting", stats["Waiting"])
c.metric("In Treatment", stats["In Treatment"])
d.metric("Discharged", stats["Discharged"])

specializations = ["Cardiology", "Neurology", "Orthopedics", "General Medicine", "Dermatology", "Pediatrics"]

st.divider()
st.subheader("Patient Management")
if "patient_form_version" not in st.session_state:
    st.session_state.patient_form_version = 0
if "patient_flash" in st.session_state:
    st.success(st.session_state.pop("patient_flash"))
with st.expander("➕ Register New Patient", expanded=False):
    form_version = st.session_state.patient_form_version
    with st.form(f"patient_form_{form_version}"):
        c1, c2 = st.columns(2, gap="large")
        with c1:
            form_heading("Patient ID")
            patient_id = st.text_input(
                "Patient ID", key=f"patient_id_{form_version}",
                placeholder="e.g. P1001", label_visibility="collapsed"
            )
            form_heading("Patient Full Name")
            patient_name = st.text_input(
                "Patient Full Name", key=f"patient_name_{form_version}",
                placeholder="e.g. Aarav Sen", label_visibility="collapsed"
            )
            form_heading("Age")
            age = st.number_input(
                "Age", min_value=0, max_value=120, value=30,
                key=f"patient_age_{form_version}", label_visibility="collapsed"
            )
        with c2:
            form_heading("Severity Level (1 = lowest, 5 = highest)")
            severity = st.selectbox(
                "Severity Level", [1, 2, 3, 4, 5], index=2,
                key=f"patient_severity_{form_version}", label_visibility="collapsed"
            )
            form_heading("Required Specialization")
            specialization = st.selectbox(
                "Required Specialization", specializations,
                key=f"patient_specialization_{form_version}", label_visibility="collapsed"
            )
            form_heading("Estimated Treatment Duration (minutes)")
            duration = st.selectbox(
                "Estimated Treatment Duration", [5, 10, 15, 20, 25, 30, 45, 60],
                key=f"patient_duration_{form_version}", label_visibility="collapsed"
            )
        register = st.form_submit_button("➕ Save Patient & Add Another", use_container_width=True)
        if register:
            try:
                if not patient_name.strip():
                    raise ValueError("Please enter the patient's full name.")
                hospital.add_patient(patient_id, int(age), int(severity), specialization, int(duration), patient_name.strip())
                hospital.assign_patients()
                st.session_state.patient_form_version += 1
                st.session_state.patient_flash = f"{patient_name.strip()} ({patient_id.strip()}) registered successfully. The form is ready for the next patient."
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    st.caption("Save one patient at a time. After saving, a fresh blank form appears automatically so you can continue adding patients without reopening the section.")

with st.expander("▾ View Complete Patient Register", expanded=False):
    patient_register_rows = hospital.get_patient_data()
    patient_register_rows.sort(key=lambda row: row["Arrival Date & Time"], reverse=True)
    st.caption(f"Registered patients: {len(patient_register_rows)}")
    render_table(
        patient_register_rows,
        columns=["Patient ID", "Patient Name", "Age", "Severity", "Priority", "Status", "Doctor"],
        detail_columns=[
            "Patient ID", "Patient Name", "Age", "Severity", "Priority",
            "Specialization", "Arrival Date & Time", "Waiting Time (min)",
            "Treatment Start", "Expected Finish", "Discharge Date & Time",
            "Status", "Doctor", "Doctor Name", "Doctor Specialization",
        ],
        key_prefix="patient_register",
    )


st.subheader("Doctor Management")
if "doctor_form_version" not in st.session_state:
    st.session_state.doctor_form_version = 0
if "doctor_flash" in st.session_state:
    st.success(st.session_state.pop("doctor_flash"))
with st.expander("➕ Register New Doctor", expanded=False):
    form_version = st.session_state.doctor_form_version
    with st.form(f"doctor_form_{form_version}"):
        c1, c2 = st.columns(2, gap="large")
        with c1:
            form_heading("Doctor ID")
            doctor_id = st.text_input(
                "Doctor ID", key=f"doctor_id_{form_version}",
                placeholder="e.g. D1001", label_visibility="collapsed"
            )
        with c2:
            form_heading("Doctor Name")
            doctor_name = st.text_input(
                "Doctor Name", key=f"doctor_name_{form_version}",
                placeholder="e.g. Dr. Das", label_visibility="collapsed"
            )
            form_heading("Doctor Specialization")
            doctor_specialization = st.selectbox(
                "Doctor Specialization", specializations,
                key=f"doctor_specialization_{form_version}", label_visibility="collapsed"
            )
        add_doctor = st.form_submit_button("➕ Save Doctor & Add Another", use_container_width=True)
        if add_doctor:
            try:
                hospital.add_doctor(doctor_id, doctor_name, doctor_specialization)
                hospital.assign_patients()
                st.session_state.doctor_form_version += 1
                st.session_state.doctor_flash = f"Doctor {doctor_name.strip()} registered successfully. The form is ready for the next doctor."
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
    st.caption("After saving a doctor, a fresh blank form appears automatically for the next doctor.")

with st.expander("▾ View Complete Doctor Register", expanded=False):
    doctor_register_rows = hospital.get_doctor_data()
    st.caption(f"Registered doctors: {len(doctor_register_rows)}")
    render_table(
        doctor_register_rows,
        columns=["Doctor ID", "Doctor Name", "Specialization", "Availability", "Current Patient"],
        detail_columns=["Doctor ID", "Doctor Name", "Specialization", "Availability", "Current Patient"],
        key_prefix="doctor_register",
    )


st.divider()
st.subheader("Dynamic Severity Management")
waiting_ids = [pid for pid, p in hospital.patients.items() if p.status == "Waiting"]
if waiting_ids:
    with st.form("severity_form"):
        patient_labels = {pid: f"{getattr(hospital.patients[pid], 'patient_name', 'Not provided')} — {pid}" for pid in waiting_ids}
        form_heading("Select waiting patient")
        chosen_patient = st.selectbox(
            "Select waiting patient", waiting_ids,
            format_func=lambda pid: patient_labels[pid], label_visibility="collapsed"
        )
        form_heading("New severity level")
        updated_severity = st.selectbox(
            "New severity level", [1, 2, 3, 4, 5], label_visibility="collapsed"
        )
        update = st.form_submit_button("Update Severity and Recalculate Priority", use_container_width=True)
        if update:
            try:
                hospital.change_severity(chosen_patient, int(updated_severity))
                hospital.assign_patients()
                st.success("Severity updated, priority recalculated and automatic allocation attempted.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
else:
    st.info("No waiting patients. Patients already in treatment cannot have their triage severity edited here.")

st.subheader("Manual Doctor Assignment")
waiting_ids = [pid for pid, p in hospital.patients.items() if p.status == "Waiting"]
available_doctors = [d for d in hospital.doctors.values() if d.available]
if waiting_ids and available_doctors:
    with st.form("manual_assignment_form"):
        form_heading("Waiting patient")
        selected_patient = st.selectbox(
            "Waiting patient", waiting_ids, key="manual_patient",
            format_func=lambda pid: f"{getattr(hospital.patients[pid], 'patient_name', 'Not provided')} — {pid}",
            label_visibility="collapsed"
        )
        patient_specialization = hospital.patients[selected_patient].specialization
        matching_doctors = [
            d for d in available_doctors if d.specialization == patient_specialization
        ]
        if matching_doctors:
            doctor_options = {f"{d.name} ({d.doctor_id}) — {d.specialization}": d.doctor_id for d in matching_doctors}
            form_heading("Available matching doctor")
            selected_doctor_label = st.selectbox(
                "Available matching doctor", list(doctor_options), label_visibility="collapsed"
            )
            assign_manual = st.form_submit_button("Assign Selected Doctor", use_container_width=True)
            if assign_manual:
                try:
                    hospital.assign_to_doctor(selected_patient, doctor_options[selected_doctor_label])
                    st.success("Doctor assigned and treatment start time recorded.")
                    st.rerun()
                except ValueError as exc:
                    st.error(str(exc))
        else:
            st.warning(f"No available doctor currently matches {patient_specialization}. Register a matching doctor or wait until one becomes available.")
else:
    if not waiting_ids:
        st.info("There are no waiting patients to assign.")
    elif not available_doctors:
        st.info("There are no available doctors.")

st.subheader("Patients Currently in Treatment")
active = [p for p in hospital.patients.values() if p.status == "In Treatment"]
if active:
    for patient in active:
        col1, col2 = st.columns([5, 1])
        col1.write(
            f"**{getattr(patient, 'patient_name', 'Not provided')} ({patient.patient_id})** | {patient.specialization} | "
            f"Doctor: {patient.doctor_id} | Started: {hospital.format_time(patient.treatment_start)} | "
            f"Expected finish: {hospital.format_time(patient.expected_finish)}"
        )
        if col2.button("Discharge", key=f"discharge_{patient.patient_id}"):
            try:
                hospital.discharge_patient(patient.patient_id)
                st.success("Discharge date and time recorded.")
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))
else:
    st.info("No patients are currently in treatment.")

st.divider()
st.subheader("Emergency Waiting Queue")
waiting_rows = [row for row in hospital.get_patient_data() if row["Status"] == "Waiting"]
waiting_rows.sort(key=lambda row: (-row["Priority"], row["Arrival Date & Time"], row["Patient ID"]))
render_table(
    waiting_rows,
    columns=["Patient ID", "Patient Name", "Severity", "Priority", "Specialization", "Arrival Date & Time", "Waiting Time (min)"],
    detail_columns=["Patient ID", "Patient Name", "Age", "Severity", "Priority", "Specialization", "Arrival Date & Time", "Waiting Time (min)", "Status", "Doctor", "Treatment Start", "Expected Finish", "Discharge Date & Time"],
    key_prefix="waiting",
)

st.subheader("Doctor Availability")
render_table(
    hospital.get_doctor_data(),
    columns=["Doctor ID", "Doctor Name", "Specialization", "Availability", "Current Patient"],
    detail_columns=["Doctor ID", "Doctor Name", "Specialization", "Availability", "Current Patient"],
    key_prefix="doctors",
)

st.subheader("Complete Patient Records — Actual Date and Time")
with st.expander("Clear all tables and hospital records", expanded=False):
    st.warning("This permanently deletes all patients, doctors, treatment history and priority history. Download a database backup first.")
    clear_tables_confirm = st.checkbox(
        "I confirm that I want to permanently clear all hospital tables",
        key="records_confirm_clear_all",
    )
    if st.button(
        "Clear All Tables & Hospital Data",
        type="primary",
        disabled=not clear_tables_confirm,
        key="records_clear_all_button",
        use_container_width=True,
    ):
        hospital.clear_all()
        st.success("All hospital tables and records have been cleared.")
        st.rerun()

all_rows = hospital.get_patient_data()
search_term = st.text_input("Search by patient name, ID or specialization", key="patient_search").strip().lower()
status_filter = st.selectbox("Filter by status", ["All", "Waiting", "In Treatment", "Discharged"], key="patient_status_filter")
filtered_rows = [r for r in all_rows if (not search_term or search_term in str(r["Patient ID"]).lower() or search_term in str(r["Patient Name"]).lower() or search_term in str(r["Specialization"]).lower()) and (status_filter == "All" or r["Status"] == status_filter)]
page_size = st.selectbox("Rows per page", [25, 50, 100], index=0)
page_count = max(1, (len(filtered_rows) + page_size - 1) // page_size)
page_number = st.number_input("Page", min_value=1, max_value=page_count, value=1, step=1)
start_index = (page_number - 1) * page_size
st.caption(f"Showing {min(start_index + 1, len(filtered_rows))}–{min(start_index + page_size, len(filtered_rows))} of {len(filtered_rows)} matching patients")
render_table(
    filtered_rows[start_index:start_index + page_size],
    columns=["Patient ID", "Patient Name", "Age", "Severity", "Status", "Doctor"],
    detail_columns=["Patient ID", "Patient Name", "Age", "Severity", "Priority", "Specialization", "Arrival Date & Time", "Waiting Time (min)", "Treatment Start", "Expected Finish", "Discharge Date & Time", "Status", "Doctor"],
    key_prefix="patient_records",
)

st.subheader("Master Patient & Doctor History")
st.caption("One consolidated view linking each patient with their assigned doctor, treatment timestamps and current status. Patients not yet assigned remain visible.")
master_rows = []
for patient_row in all_rows:
    patient_id = patient_row.get("Patient ID")
    linked_history = next(
        (record for record in reversed(hospital.treatment_history)
         if record.get("Patient ID") == patient_id),
        {},
    )
    master_rows.append({
        "Patient ID": patient_id,
        "Patient Name": patient_row.get("Patient Name", "Not provided"),
        "Patient Status": patient_row.get("Status", "-"),
        "Severity": patient_row.get("Severity", "-"),
        "Required Specialization": patient_row.get("Specialization", "-"),
        "Doctor ID": linked_history.get("Doctor ID", patient_row.get("Doctor", "-")),
        "Doctor Name": linked_history.get("Doctor Name", linked_history.get("Doctor", patient_row.get("Doctor Name", "-"))),
        "Doctor Specialization": linked_history.get("Doctor Specialization", patient_row.get("Doctor Specialization", "-")),
        "Arrival Date & Time": patient_row.get("Arrival Date & Time", "-"),
        "Treatment Start": linked_history.get("Treatment Start", patient_row.get("Treatment Start", "-")),
        "Expected Finish": linked_history.get("Expected Finish", patient_row.get("Expected Finish", "-")),
        "Actual Finish": linked_history.get("Actual Finish", "-"),
        "Discharge Date & Time": linked_history.get("Discharge Time", patient_row.get("Discharge Date & Time", "-")),
        "Waiting Time (min)": patient_row.get("Waiting Time (min)", "-"),
    })

master_search = st.text_input(
    "Search master history by patient or doctor",
    key="master_history_search",
    placeholder="Enter patient name, patient ID, doctor name or doctor ID",
).strip().lower()
master_status = st.selectbox(
    "Filter master history by patient status",
    ["All", "Waiting", "In Treatment", "Discharged"],
    key="master_history_status",
)
master_filtered = [
    row for row in master_rows
    if (master_status == "All" or row["Patient Status"] == master_status)
    and (
        not master_search
        or any(master_search in str(row.get(field, "")).lower()
               for field in ["Patient ID", "Patient Name", "Doctor ID", "Doctor Name"])
    )
]
st.caption(f"{len(master_filtered)} patient-linked history record(s)")
render_table(
    master_filtered,
    columns=[
        "Patient ID", "Patient Name", "Patient Status", "Doctor ID",
        "Doctor Name", "Doctor Specialization", "Treatment Start",
        "Actual Finish", "Discharge Date & Time",
    ],
    detail_columns=[
        "Patient ID", "Patient Name", "Patient Status", "Severity",
        "Required Specialization", "Doctor ID", "Doctor Name",
        "Doctor Specialization", "Arrival Date & Time", "Treatment Start",
        "Expected Finish", "Actual Finish", "Discharge Date & Time",
        "Waiting Time (min)",
    ],
    key_prefix="master_history",
)

st.subheader("Chronological Treatment and Discharge History")
treatment_rows = []
for record in hospital.treatment_history:
    item = dict(record)
    patient_record = hospital.patients.get(item.get("Patient ID"))
    item.setdefault(
        "Patient Name",
        getattr(patient_record, "patient_name", "Name not recorded") if patient_record else "Name not recorded",
    )
    doctor_record = hospital.doctors.get(item.get("Doctor ID"))
    item.setdefault("Doctor Name", item.get("Doctor") or (doctor_record.name if doctor_record else "Name not recorded"))
    item.setdefault("Doctor Specialization", doctor_record.specialization if doctor_record else item.get("Specialization", "Not recorded"))
    treatment_rows.append(item)
render_table(
    treatment_rows,
    columns=["Patient ID", "Patient Name", "Doctor ID", "Doctor Name", "Doctor Specialization", "Treatment Start", "Actual Finish", "Discharge Time"],
    detail_columns=["Patient ID", "Patient Name", "Doctor ID", "Doctor Name", "Doctor Specialization", "Specialization", "Arrival Time", "Treatment Start", "Expected Finish", "Actual Finish", "Discharge Time", "Waiting Time (min)", "Priority"],
    key_prefix="treatment_history",
)

st.subheader("Priority Change History")
render_table(
    hospital.priority_history,
    columns=["Event Time", "Patient ID", "Old Priority", "New Priority", "Reason"],
    detail_columns=["Event Time", "Patient ID", "Old Priority", "New Priority", "Reason"],
    key_prefix="priority_history",
)

st.divider()
st.subheader("Waiting Time & Treatment Analysis")
st.caption("Waiting time is measured from patient arrival until treatment begins. For patients still waiting, the counter runs up to the current time.")
x, y, z, w = st.columns(4)
x.metric("Average Waiting Time · All Patients", f"{stats['Average Waiting Time']} min")
y.metric("Longest Waiting Time · All Patients", f"{stats['Maximum Waiting Time']} min")
z.metric("Average Treatment Duration", f"{stats['Average Treatment Duration']} min")
w.metric("Not Yet Discharged", stats["Not Yet Discharged"])
st.caption("Treatment duration for active cases is measured from treatment start until now; completed cases use actual treatment start and finish times.")

st.subheader("Export Hospital Reports")
if hospital.patients or hospital.doctors:
    try:
        st.download_button(
            "📥 Download Hospital Report (Excel)",
            data=hospital.export_to_excel(),
            file_name="Hospital_Management_Report.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )
    except Exception as exc:
        st.error(f"Excel export failed: {exc}")
else:
    st.info("Register patients or load sample data to generate reports.")

st.caption("Prototype for demonstration/testing only. Not validated for real clinical use.")
