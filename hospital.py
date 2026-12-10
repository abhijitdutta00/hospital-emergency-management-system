from collections import deque
import heapq
from dataclasses import dataclass
from datetime import datetime, timedelta
from io import BytesIO
import sqlite3
import pickle
from pathlib import Path

from openpyxl import Workbook


def local_now():
    """Current local date/time from the computer running the app."""
    return datetime.now().astimezone()


@dataclass
class Patient:
    patient_id: str
    arrival_time: datetime
    age: int
    severity: int
    specialization: str
    treatment_duration: int
    patient_name: str = "Not provided"
    status: str = "Waiting"
    priority: int = 0
    treatment_start: datetime | None = None
    expected_finish: datetime | None = None
    treatment_finish: datetime | None = None
    discharge_time: datetime | None = None
    waiting_time: int | None = None
    doctor_id: str | None = None


@dataclass
class Doctor:
    doctor_id: str
    name: str
    specialization: str
    current_patient: str | None = None
    available: bool = True


class Hospital:
    def __init__(self, db_path="hospital_data.db"):
        self.db_path = str(Path(db_path))
        self.patients = {}
        self.doctors = {}
        self.waiting_queue = deque()
        self.priority_queue = []
        self.treatment_history = []
        self.priority_history = []
        self._initialize_database()
        self._load_state()

    def _initialize_database(self):
        with sqlite3.connect(self.db_path) as connection:
            connection.execute("CREATE TABLE IF NOT EXISTS hospital_state (id INTEGER PRIMARY KEY CHECK(id=1), payload BLOB NOT NULL)")

    def _persist(self):
        state = {
            "patients": self.patients,
            "doctors": self.doctors,
            "waiting_queue": self.waiting_queue,
            "priority_queue": self.priority_queue,
            "treatment_history": self.treatment_history,
            "priority_history": self.priority_history,
        }
        payload = pickle.dumps(state, protocol=pickle.HIGHEST_PROTOCOL)
        with sqlite3.connect(self.db_path) as connection:
            connection.execute(
                "INSERT INTO hospital_state(id, payload) VALUES(1, ?) "
                "ON CONFLICT(id) DO UPDATE SET payload=excluded.payload", (payload,)
            )

    def _load_state(self):
        with sqlite3.connect(self.db_path) as connection:
            row = connection.execute("SELECT payload FROM hospital_state WHERE id=1").fetchone()
        if row:
            state = pickle.loads(row[0])
            self.patients = state.get("patients", {})
            self.doctors = state.get("doctors", {})
            self.waiting_queue = state.get("waiting_queue", deque())
            self.priority_queue = state.get("priority_queue", [])
            self.treatment_history = state.get("treatment_history", [])
            self.priority_history = state.get("priority_history", [])

    def clear_all(self):
        self.patients.clear()
        self.doctors.clear()
        self.waiting_queue.clear()
        self.priority_queue.clear()
        self.treatment_history.clear()
        self.priority_history.clear()
        self._persist()

    @property
    def current_time(self):
        # Compatibility with the old sidebar display; this is real local time.
        return local_now()

    @staticmethod
    def format_time(value):
        if value is None:
            return "-"
        if isinstance(value, datetime):
            return value.astimezone().strftime("%d-%m-%Y %I:%M:%S %p")
        return str(value)

    def add_patient(self, patient_id, age, severity, specialization, treatment_duration, patient_name="Not provided"):
        patient_id = str(patient_id).strip()
        patient_name = str(patient_name).strip() or "Not provided"
        specialization = str(specialization).strip()
        if not patient_id:
            raise ValueError("Patient ID cannot be empty.")
        if patient_id in self.patients:
            raise ValueError("Patient ID already exists.")
        if not isinstance(age, int) or not 0 <= age <= 120:
            raise ValueError("Age must be between 0 and 120.")
        if not isinstance(severity, int) or not 1 <= severity <= 5:
            raise ValueError("Severity must be between 1 and 5.")
        if not specialization:
            raise ValueError("Specialization cannot be empty.")
        if not isinstance(treatment_duration, int) or treatment_duration <= 0:
            raise ValueError("Treatment duration must be positive.")

        arrival = local_now()
        patient = Patient(
            patient_id=patient_id,
            arrival_time=arrival,
            age=age,
            severity=severity,
            specialization=specialization,
            treatment_duration=treatment_duration,
            patient_name=patient_name,
        )
        patient.priority = self.calculate_priority(patient)
        self.patients[patient_id] = patient
        self.waiting_queue.append(patient_id)
        self.priority_history.append({
            "Event Time": self.format_time(arrival),
            "Patient ID": patient_id,
            "Old Priority": "-",
            "New Priority": patient.priority,
            "Reason": "Patient registered",
        })
        self._persist()

    def add_doctor(self, doctor_id, name, specialization):
        doctor_id = str(doctor_id).strip()
        name = str(name).strip()
        specialization = str(specialization).strip()
        if not doctor_id or not name or not specialization:
            raise ValueError("Doctor ID, name and specialization are required.")
        if doctor_id in self.doctors:
            raise ValueError("Doctor ID already exists.")
        self.doctors[doctor_id] = Doctor(doctor_id, name, specialization)
        self._persist()

    def calculate_priority(self, patient):
        elapsed_minutes = max(
            0, int((local_now() - patient.arrival_time).total_seconds() // 60)
        )
        age_bonus = 5 if patient.age > 65 or patient.age < 5 else 0
        return 10 * patient.severity + 2 * (elapsed_minutes // 5) + age_bonus

    def rebuild_priority_queue(self):
        old_priorities = {}
        self.priority_queue = []
        for patient_id in list(self.waiting_queue):
            patient = self.patients.get(patient_id)
            if patient is None or patient.status != "Waiting":
                continue
            old = patient.priority
            new = self.calculate_priority(patient)
            if new != old:
                self.priority_history.append({
                    "Event Time": self.format_time(local_now()),
                    "Patient ID": patient_id,
                    "Old Priority": old,
                    "New Priority": new,
                    "Reason": "Elapsed waiting-time update",
                })
            patient.priority = new
            heapq.heappush(
                self.priority_queue,
                (-new, patient.arrival_time.timestamp(), patient_id),
            )
        self.waiting_queue = deque(item[2] for item in sorted(self.priority_queue))
        self._persist()

    def change_severity(self, patient_id, new_severity):
        if patient_id not in self.patients:
            raise ValueError("Patient not found.")
        if not 1 <= int(new_severity) <= 5:
            raise ValueError("Severity must be between 1 and 5.")
        patient = self.patients[patient_id]
        if patient.status != "Waiting":
            raise ValueError("Severity can only be changed while the patient is waiting.")
        old_severity = patient.severity
        old_priority = patient.priority
        patient.severity = int(new_severity)
        patient.priority = self.calculate_priority(patient)
        self.priority_history.append({
            "Event Time": self.format_time(local_now()),
            "Patient ID": patient_id,
            "Old Priority": old_priority,
            "New Priority": patient.priority,
            "Reason": f"Severity changed from {old_severity} to {new_severity}",
        })
        self.rebuild_priority_queue()
        self._persist()

    def _start_treatment(self, patient, doctor):
        started = local_now()
        patient.status = "In Treatment"
        patient.doctor_id = doctor.doctor_id
        patient.treatment_start = started
        patient.expected_finish = started + timedelta(minutes=patient.treatment_duration)
        patient.waiting_time = max(
            0, int((started - patient.arrival_time).total_seconds() // 60)
        )
        doctor.available = False
        doctor.current_patient = patient.patient_id
        self.treatment_history.append({
            "Patient ID": patient.patient_id,
            "Patient Name": getattr(patient, "patient_name", "Not provided"),
            "Doctor ID": doctor.doctor_id,
            "Doctor": doctor.name,
            "Doctor Name": doctor.name,
            "Doctor Specialization": doctor.specialization,
            "Specialization": patient.specialization,
            "Arrival Time": self.format_time(patient.arrival_time),
            "Treatment Start": self.format_time(started),
            "Expected Finish": self.format_time(patient.expected_finish),
            "Actual Finish": "In progress",
            "Discharge Time": "Not discharged",
            "Waiting Time (min)": patient.waiting_time,
            "Priority": patient.priority,
        })

    def assign_to_doctor(self, patient_id, doctor_id):
        if patient_id not in self.patients:
            raise ValueError("Patient not found.")
        if doctor_id not in self.doctors:
            raise ValueError("Doctor not found.")
        patient = self.patients[patient_id]
        doctor = self.doctors[doctor_id]
        if patient.status != "Waiting":
            raise ValueError("Only waiting patients can be assigned.")
        if not doctor.available:
            raise ValueError("This doctor is currently busy.")
        if doctor.specialization != patient.specialization:
            raise ValueError("Doctor specialization does not match the patient's requirement.")
        self.rebuild_priority_queue()
        self._start_treatment(patient, doctor)
        self.rebuild_priority_queue()
        self._persist()

    def assign_patients(self):
        """Automatically allocate waiting patients by priority and specialization."""
        self.rebuild_priority_queue()
        unmatched = []
        while self.priority_queue:
            item = heapq.heappop(self.priority_queue)
            patient = self.patients[item[2]]
            doctor = next(
                (d for d in self.doctors.values()
                 if d.available and d.specialization == patient.specialization),
                None,
            )
            if doctor is None:
                unmatched.append(item)
                continue
            self._start_treatment(patient, doctor)

        self.priority_queue = unmatched
        heapq.heapify(self.priority_queue)
        self.waiting_queue = deque(item[2] for item in sorted(unmatched))
        self._persist()

    def start_simulation(self):
        # Legacy button name retained: it now means automatic allocation.
        self.assign_patients()

    def advance_time(self, minutes=5):
        # Legacy compatibility only. Real clock is never artificially advanced.
        self.assign_patients()

    def discharge_patient(self, patient_id):
        if patient_id not in self.patients:
            raise ValueError("Patient not found.")
        patient = self.patients[patient_id]
        if patient.status != "In Treatment":
            raise ValueError("Only a patient in treatment can be discharged.")
        finished = local_now()
        patient.treatment_finish = finished
        patient.discharge_time = finished
        patient.status = "Discharged"
        doctor = self.doctors.get(patient.doctor_id)
        if doctor:
            doctor.available = True
            doctor.current_patient = None
        for record in reversed(self.treatment_history):
            if record["Patient ID"] == patient_id and record["Actual Finish"] == "In progress":
                record["Actual Finish"] = self.format_time(finished)
                record["Discharge Time"] = self.format_time(finished)
                break
        self.assign_patients()
        self._persist()

    def get_patient_data(self):
        rows = []
        current = local_now()
        for p in self.patients.values():
            linked_treatment = next(
                (record for record in reversed(self.treatment_history)
                 if record.get("Patient ID") == p.patient_id),
                {},
            )
            doctor_obj = self.doctors.get(p.doctor_id) if p.doctor_id else None
            doctor_name = (
                linked_treatment.get("Doctor Name")
                or linked_treatment.get("Doctor")
                or (doctor_obj.name if doctor_obj else "-")
            )
            doctor_specialization = (
                linked_treatment.get("Doctor Specialization")
                or (doctor_obj.specialization if doctor_obj else "-")
            )
            if p.status == "Waiting":
                waiting = round(max(0, (current - p.arrival_time).total_seconds() / 60), 1)
            else:
                waiting = round(float(p.waiting_time or 0), 1)
            rows.append({
                "Patient ID": p.patient_id,
                "Patient Name": getattr(p, "patient_name", "Not provided"),
                "Age": p.age,
                "Severity": p.severity,
                "Specialization": p.specialization,
                "Priority": self.calculate_priority(p) if p.status == "Waiting" else p.priority,
                "Arrival Date & Time": self.format_time(p.arrival_time),
                "Waiting Time (min)": waiting,
                "Treatment Start": self.format_time(p.treatment_start),
                "Expected Finish": self.format_time(p.expected_finish),
                "Discharge Date & Time": self.format_time(p.discharge_time),
                "Status": p.status,
                "Doctor": p.doctor_id or "-",
                "Doctor Name": doctor_name,
                "Doctor Specialization": doctor_specialization,
            })
        return rows

    def get_doctor_data(self):
        return [{
            "Doctor ID": d.doctor_id,
            "Doctor Name": d.name,
            "Specialization": d.specialization,
            "Availability": "Available" if d.available else "Busy",
            "Current Patient": d.current_patient or "-",
        } for d in self.doctors.values()]

    def get_statistics(self):
        """Calculate waiting time for every patient, regardless of current status."""
        current = local_now()
        waiting_durations = []
        treatment_durations = []
        for patient in self.patients.values():
            if patient.status == "Waiting":
                elapsed = max(0, (current - patient.arrival_time).total_seconds() / 60)
                waiting_durations.append(elapsed)
            elif patient.status == "In Treatment":
                # Waiting time ends when treatment actually starts.
                start = patient.treatment_start or current
                elapsed = max(0, (start - patient.arrival_time).total_seconds() / 60)
                waiting_durations.append(elapsed)
                treatment_elapsed = max(0, (current - start).total_seconds() / 60)
                treatment_durations.append(treatment_elapsed)
            elif patient.status == "Discharged":
                if patient.waiting_time is not None:
                    waiting_durations.append(max(0, patient.waiting_time))
                if patient.treatment_start and patient.treatment_finish:
                    treatment_elapsed = max(
                        0, (patient.treatment_finish - patient.treatment_start).total_seconds() / 60
                    )
                    treatment_durations.append(treatment_elapsed)

        discharged = sum(p.status == "Discharged" for p in self.patients.values())
        return {
            "Total Patients": len(self.patients),
            "Waiting": sum(p.status == "Waiting" for p in self.patients.values()),
            "In Treatment": sum(p.status == "In Treatment" for p in self.patients.values()),
            "Discharged": discharged,
            "Average Waiting Time": round(sum(waiting_durations) / len(waiting_durations), 1) if waiting_durations else 0,
            "Maximum Waiting Time": round(max(waiting_durations), 1) if waiting_durations else 0,
            "Average Treatment Duration": round(sum(treatment_durations) / len(treatment_durations), 1) if treatment_durations else 0,
            "Not Yet Discharged": sum(p.status != "Discharged" for p in self.patients.values()),
        }


    def remove_patient(self, patient_id):
        """Permanently remove one non-active patient and their related records."""
        patient = self.patients.get(patient_id)
        if patient is None:
            raise ValueError("Patient not found.")
        if patient.status == "In Treatment":
            raise ValueError("A patient in treatment cannot be deleted. Discharge the patient first.")

        del self.patients[patient_id]
        self.waiting_queue = deque(pid for pid in self.waiting_queue if pid != patient_id)
        self.priority_queue = [item for item in self.priority_queue if item[2] != patient_id]
        heapq.heapify(self.priority_queue)
        self.treatment_history = [r for r in self.treatment_history if r.get("Patient ID") != patient_id]
        self.priority_history = [r for r in self.priority_history if r.get("Patient ID") != patient_id]
        self._persist()

    def remove_doctor(self, doctor_id):
        """Permanently remove a doctor only when they have no active patient."""
        doctor = self.doctors.get(doctor_id)
        if doctor is None:
            raise ValueError("Doctor not found.")
        if not doctor.available or doctor.current_patient:
            raise ValueError("This doctor is assigned to an active patient and cannot be removed.")
        del self.doctors[doctor_id]
        self._persist()

    def database_backup(self):
        """Create a consistent SQLite backup in memory and return its bytes."""
        source = None
        target = None
        try:
            source = sqlite3.connect(self.db_path)
            target = sqlite3.connect(":memory:")
            source.backup(target)
            return target.serialize()
        except Exception as exc:
            raise RuntimeError(f"Database backup failed: {exc}") from exc
        finally:
            if target is not None:
                target.close()
            if source is not None:
                source.close()

    def export_to_excel(self):
        wb = Workbook()
        self._write_sheet(wb.active, "Patient Records", self.get_patient_data())
        self._write_sheet(wb.create_sheet(), "Doctor Records", self.get_doctor_data())
        self._write_sheet(wb.create_sheet(), "Treatment History", self.treatment_history)
        self._write_sheet(wb.create_sheet(), "Priority History", self.priority_history)
        self._write_sheet(
            wb.create_sheet(), "Statistics",
            [{"Metric": k, "Value": v} for k, v in self.get_statistics().items()],
        )
        output = BytesIO()
        wb.save(output)
        output.seek(0)
        return output.getvalue()

    @staticmethod
    def _write_sheet(sheet, title, rows):
        sheet.title = title
        if not rows:
            sheet.append(["No records"])
            return
        headers = list(rows[0].keys())
        sheet.append(headers)
        for row in rows:
            sheet.append([row.get(h, "") for h in headers])
        sheet.freeze_panes = "A2"
        sheet.auto_filter.ref = sheet.dimensions
        for cells in sheet.columns:
            width = min(max(max(len(str(c.value or "")) for c in cells) + 2, 12), 36)
            sheet.column_dimensions[cells[0].column_letter].width = width
