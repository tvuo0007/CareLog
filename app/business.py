from app.data_models import *
from app.users import *
import json
from datetime import datetime, timedelta
from collections import defaultdict
_FMT = "%d/%m/%Y %H:%M"
# ---- User Creator ----
class UserCreator:
    """To create appropriate user objects"""

    @staticmethod
    def create_user(user_data):
        """Create user object based on role"""
        role = user_data["role"]

        if role == "patient":
            return Patient(
                id = user_data["id"],
                username = user_data["username"],
                password = user_data["password"],
                name = user_data["name"],
                citizen_id=user_data.get("citizen_id", ""),
                assigned_staff=user_data.get("assigned_staff", [])
            )
        elif role == "registered_nurse":
            obj = RegisteredNurse(
                id=user_data["id"],
                username=user_data["username"],
                password=user_data["password"],
                name=user_data["name"],
                assigned_patients=user_data.get("assigned_patients", []),
            )
            obj.available = user_data.get("available", True)
            return obj
        
        elif role == "nurse_practitioner":
            obj = NursePractitioner(
                id=user_data["id"],
                username=user_data["username"],
                password=user_data["password"],
                name=user_data["name"],
                assigned_patients=user_data.get("assigned_patients", []),
            )
            obj.available = user_data.get("available", True)
            return obj

        elif role == "senior_consultant":
            obj = SeniorConsultant(
                id=user_data["id"],
                username=user_data["username"],
                password=user_data["password"],
                name=user_data["name"],
            )
            obj.available = user_data.get("available", True)
            return obj
        
        elif role == "manager":
            obj = Manager(
                id=user_data["id"],
                username=user_data["username"],
                password=user_data["password"],
                name=user_data["name"],
            )
            obj.available = user_data.get("available", True)
            return obj
        else:
            raise ValueError(f"Unknown role: {role}")
        
# ---- Data Manager ----
class DataManager:
    """Handles all data operations and functions"""
    def __init__(self, data_file = "data/carelog.json"):
        self.data_file = data_file
        self.data = self._load_data()
        self._users_cache = None
    
    def _get_default_data(self):
        """Preload default data structure"""
        return {
            "users": [
                {"id": 1, "username": "patient1", "password": "douwh12", "role": "patient",
                "name": "Ted Alexander", "citizen_id": "CID001", "assigned_staff": [2, 3]},
                {"id": 2, "username": "nurse1", "password": "soweo123", "role": "registered_nurse",
                "name": "Farah Ho", "assigned_patients": [1, 6]},
                {"id": 3, "username": "np1", "password": "svhoho23", "role": "nurse_practitioner",
                "name": "Jenifer Nguyen", "assigned_patients": [1]},
                {"id": 4, "username": "consultant1", "password": "weuoc2", "role": "senior_consultant",
                "name": "Dr. Vincent Vuong", "assigned_patients": []},
                {"id": 5, "username": "manager1", "password": "vsodo17", "role": "manager",
                "name": "Regine Tan", "assigned_patients": []},
                {"id": 6, "username": "patient2", "password": "sdoo32", "role": "patient",
                "name": "Alice Smith", "citizen_id": "CID002", "assigned_staff": [2]}
            ],
            "patient_logs": [
                {"id": 1, "patient_id": 1, "mood": 7, "pain_level": 3, "feelings": "Feeling better today",
                "timestamp": "03/10/2025 09:30", "author": "Ted Alexander", "author_role": "patient"},
                {"id": 2, "patient_id": 1, "mood": 6, "pain_level": 4, "feelings": "Some discomfort",
                "timestamp": "02/10/2025 14:20", "author": "Ted Alexander", "author_role": "patient"}
            ],
            "medical_logs": [
                {"id": 1, "patient_id": 1, "heart_rate": 72, "blood_pressure": "120/80", "eyesight": "20/20",
                "notes": "Vitals stable", "timestamp": "03/10/2025 10:00", "author": "Farah Ho",
                "author_role": "registered_nurse"}
            ],
            "appointments": [],
            "notifications": [],
            "staff_feedback": []
        }
    
    def _load_data(self):
        """Load data from JSON file or create default"""
        try:
            with open(self.data_file, 'r') as f:
                    return json.load(f)
        except FileNotFoundError:
            print("Data file not found. Starting with a preloaded data.")
            # Preload with default data
            return self._get_default_data()
        
    def save_data(self):
        """Save data to JSON file"""
        try:
            with open(self.data_file, 'w') as f:
                json.dump(self.data, f, indent = 4)
            self._users_cache = None  # Clear cache
        except Exception as e:
            print(f"Error saving data: {e}")
    
    def get_users(self):
        """Get all users as User objects"""
        if self._users_cache is None:
            self._users_cache = [UserCreator.create_user(u) for u in self.data["users"]]
        return self._users_cache
    
    def get_patients(self):
        """Get all patients"""
        return [u for u in self.get_users() if isinstance(u, Patient)]
    
    def get_staff(self):
        """Get all hospital staff"""
        return [u for u in self.get_users() if isinstance(u, HospitalStaff) and 
                not isinstance(u, (Manager, SeniorConsultant))]
    
    def get_user_by_id(self, user_id):
        """Get user by ID"""
        users = self.get_users()
        return next((u for u in users if u.id == user_id), None)
    
    def get_user_by_credentials(self, username, password, role):
        """Get user by credentials"""
        users = self.get_users()
        return next((u for u in users if u.username == username and 
                    u.authenticate(password) and u.get_role() == role), None)
    
    def update_user(self, user):
        """Update user in database"""
        for i, u in enumerate(self.data["users"]):
            if u["id"] == user.id:
                self.data["users"][i] = user.to_dict()
                self.save_data()
                break
    
    def get_patient_logs(self, patient_id):
        return [PatientLog(**log) for log in self.data["patient_logs"] if log["patient_id"] == patient_id]
    
    def get_all_patient_logs(self):
        return [PatientLog(**log) for log in self.data['patient_logs']]
    
    def add_patient_log(self, log):
        self.data["patient_logs"].append(log.to_dict())
        self.save_data()
    
    def add_medical_log(self, log):
        self.data["medical_logs"].append(log.to_dict())
        self.save_data()

    def get_medical_logs(self, patient_id):
        return [MedicalLog(**log) for log in self.data["medical_logs"] if log["patient_id"] == patient_id]
    
    def get_all_medical_logs(self):
        return [MedicalLog(**log) for log in self.data['medical_logs']]
    
    def add_appointment(self, appointment):
        self.data['appointments'].append(appointment.to_dict())
        self.save_data()

    def get_appointments(self, user_id, role):
        if role == "patient":
            appointments = [apt for apt in self.data["appointments"] if apt["patient_id"] == user_id]
        else:
            appointments = [apt for apt in self.data["appointments"] if apt["staff_id"] == user_id]
        return [Appointment(**apt) for apt in appointments]
    
    def get_all_appointments(self):
        return [Appointment(**apt) for apt in self.data['appointments']]

    def add_notification(self, notification):
        self.data["notifications"].append(notification.to_dict())
        self.save_data()
    
    def get_notifications(self):
        return [Notification(**n) for n in self.data["notifications"]]
    
    def add_staff_feedback(self, feedback):
        feedback.id = len(self.data['staff_feedback']) + 1
        self.data['staff_feedback'].append(feedback.to_dict())
        self.save_data()
    
    def get_staff_feedback(self, log_id):
        if log_id:
            return [StaffFeedback(**f) for f in self.data['staff_feedback'] if f['log_id'] == log_id]
        return [StaffFeedback(**f) for f in self.data['staff_feedback']]

    def get_assignment_events(self, staff_id, since):
        """
        Return assignment_history events, optionally filtered by staff_id and/or since (dd/mm/YYYY HH:MM).
        """
        raw_events = self.data.setdefault("assignment_history", [])
        events = [ev for ev in raw_events if isinstance(ev, dict)]
        if staff_id is not None:
            # Filter by staff_id if provided
            events = [ev for ev in events if ev.get("staff_id") == staff_id]
        if since:
            try:
                # Parse the timestamp to compare against
                cutoff = datetime.strptime(since, _FMT)
                events = [ev for ev in events if "timestamp" in ev and datetime.strptime(ev["timestamp"], _FMT) >= cutoff]
            except ValueError as e:
                # Raise an error message if the user gave the wrong format
                raise ValueError("Format must be '%d/%m/%Y %H:%M'") from e
        return events


    def count_assignments_in_last_24h(self, staff_id):
        """Count 'assign' events for staff within the last 24 hours."""
        cutoff_time = datetime.now() - timedelta(hours=24)
        count = 0
        for event in self.data.setdefault("assignment_history", []):
            #Find the assignment events for the given staff
            if event.get("action") != "assign" or event.get("staff_id") != staff_id:
                continue
            try:
                timestamp = datetime.strptime(event.get("timestamp", ""), _FMT)
            except ValueError:
                continue  # If timestamp is bad, just skip it
            if timestamp >= cutoff_time:
                count += 1

        return count


    def store_user(self, user_obj):
        """
        Insert or replace a user record in self.data['users'] using user_obj.id.
        Works for Patient and HospitalStaff subclasses.
        """
        # Turn object into dict 
        user_dict = user_obj.to_dict() if hasattr(user_obj, "to_dict") else user_obj.__dict__
        users = self.data.setdefault("users", [])
        # Try to find existing user by ID and update them
        for idx, u in enumerate(users):
            if int(u.get("id", -1)) == int(user_dict.get("id", -2)):
                users[idx] = user_dict
                self.save_data()
                return
        # Otherwise, add as a new user
        users.append(user_dict)
        self.save_data()

    def get_patients_per_staff(self):
        """{staff_id: count} and a parallel {staff_id: display_name}."""
        counts = {}
        labels = {}
        for user in self.get_users():
            if hasattr(user, "assigned_patients"):
                sid = user.id
                counts[sid] = len(user.assigned_patients)
                labels[sid] = f"{user.get_display_role()} - {user.name}"
        return counts, labels

    def track_assignments(self, bucket = "day", window_days = 14):
        """
        Return (keys, assigns, unassigns) for last N days/hours.
        """
        start_time = datetime.now() - timedelta(days=window_days)
        timeline = defaultdict(lambda: {"assign": 0, "unassign": 0})
        for ev in self.data.setdefault("assignment_history", []):
            try:
                ts = datetime.strptime(ev.get("timestamp", ""), _FMT)
            except Exception:
                continue  # Some events might have bad/missing timestamps which is why we skip
            if ts < start_time:
                continue
            key = ts.strftime("%Y-%m-%d") if bucket == "day" else ts.strftime("%Y-%m-%d %H:00")
            action = ev.get("action")
            if action in ("assign", "unassign"):
                timeline[key][action] += 1
        keys = sorted(timeline.keys())
        assign_vals = [timeline[k]["assign"] for k in keys]
        unassign_vals = [timeline[k]["unassign"] for k in keys]
        return keys, assign_vals, unassign_vals

    def find_inactive_staff(self):
        """
        Return list of (staff_obj, minutes_since_last_assignment) sorted desc.
        """
        last_seen = {}
        for event in self.data.setdefault("assignment_history", []):
            if event.get("action") != "assign":
                continue
            try:
                ts = datetime.strptime(event.get("timestamp", ""), _FMT)
            except Exception:
                continue
            sid = event.get("staff_id")
            if sid and (sid not in last_seen or ts > last_seen[sid]):
                last_seen[sid] = ts
        now = datetime.now()
        results = []
        for staff in self.get_users():
            if hasattr(staff, "assigned_patients"):
                minutes = (now - last_seen.get(staff.id, now)).total_seconds() / 60
                results.append((staff, int(minutes)))
        results.sort(key=lambda pair: pair[1], reverse=True)
        return results

    def patient_coverage_distribution(self):
        """
        How many staff per patient? returns (k_values, counts)
        """
        dist = defaultdict(int)
        for user in self.get_users():
            if isinstance(user, Patient):
                num_staff = len(getattr(user, "assigned_staff", []))
                dist[num_staff] += 1
        sorted_keys = sorted(dist.keys())
        return sorted_keys, [dist[k] for k in sorted_keys]

    def recent_reassignments(self, limit = 10):
        """
        Most-recent assignment/unassignment events.
        """
        events = [e for e in self.data.setdefault("assignment_history", [])
                if e.get("action") in ("assign", "unassign")]
        try:
            events.sort(key=lambda ev: datetime.strptime(ev.get("timestamp", ""), _FMT), reverse=True)
        except Exception:
            pass  # Goes back to unsorted if there's a bad timestamp
        return events[:limit]

    def delete_user_and_cleanup(self, user_obj):
        """
        Remove a user and clean up any patient↔staff links.
        Safe to call for Patient, HospitalStaff, or Manager.
        """
        all_users = self.get_users()
        if isinstance(user_obj, HospitalStaff):
            for user in all_users:
                if isinstance(user, Patient) and hasattr(user, "assigned_staff"):
                    if user_obj.id in user.assigned_staff:
                        user.assigned_staff.remove(user_obj.id)
                        self.update_user(user)
            user_obj.assigned_patients = [] 
        elif isinstance(user_obj, Patient):
            for user in all_users:
                if isinstance(user, HospitalStaff) and hasattr(user, "assigned_patients"):
                    if user_obj.id in user.assigned_patients:
                        user.assigned_patients.remove(user_obj.id)
                        self.update_user(user)
            user_obj.assigned_staff = []  
        #Remove from stored user list
        if "users" in self.data and isinstance(self.data["users"], list):
            if self.data["users"] and isinstance(self.data["users"][0], dict):
                self.data["users"] = [rec for rec in self.data["users"] if rec.get("id") != user_obj.id]
            else:
                if hasattr(self, "_users_cache") and isinstance(self._users_cache, list):
                    self._users_cache = [u for u in all_users if getattr(u, "id", None) != user_obj.id]
        # Add a deletion record to history
        self.data.setdefault("assignment_history", []).append({
            "timestamp": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "staff_id": getattr(user_obj, "id", None) if isinstance(user_obj, HospitalStaff) else None,
            "patient_id": getattr(user_obj, "id", None) if isinstance(user_obj, Patient) else None,
            "action": "delete_account",
        })
        self.save_data()


# ---- Auth Service ----
class AuthService:
    """Handles user authentication"""
    def __init__(self, data_manager):
        self.data_manager = data_manager
    
    def authenticate(self, username, password, role):
        """Authenticate user with credentials"""
        return self.data_manager.get_user_by_credentials(username, password, role)