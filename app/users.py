from abc import abstractmethod
from app.data_models import *
from datetime import datetime

class User:
    """Base class for all users in the CareLog"""
    def __init__(self, id, username, password, name):
        self.id = id
        self.username = username
        self.password = password
        self.name = name

    @abstractmethod
    def get_role(self):
        """Return the role of the User"""
        pass

    @abstractmethod
    def to_dict(self):
        """Convert user to dictionary type"""
        pass

    def authenticate(self, password):
        """Check if password matches"""
        return self.password == password
    
class Patient(User):
    """Class representing a patient, inheriting from User"""
    def __init__(self, id, username, password, name,
                 citizen_id, assigned_staff):
        super().__init__(id, username, password, name)
        self.citizen_id = citizen_id
        self.assigned_staff = assigned_staff or []

    def get_role(self):
        return "patient"
    
    def to_dict(self):
        return {
            "id": self.id,
            "username" : self.username,
            "password" : self.password,
            "name" : self.name,
            "role" : self.get_role(),
            "citizen_id" : self.citizen_id,
            "assigned_staff" : self.assigned_staff
        }
    
    def add_assigned_staff(self, staff_id):
        """Assign a staff memeber to this patient"""
        if staff_id not in self.assigned_staff:
            self.assigned_staff.append(staff_id)

class HospitalStaff(User):
    """Base class for all hospital staff"""
    def __init__(self, id, username, password, name, 
                 assigned_patients):
        super().__init__(id, username, password, name)
        self.assigned_patients = assigned_patients or []
        self.available = True

    @abstractmethod
    def get_role(self):
        pass

    def to_dict(self):
        return {
            'id': self.id,
            'username': self.username,
            'password': self.password,
            'name': self.name,
            'role': self.get_role(),
            'assigned_patients': self.assigned_patients,
            'available': getattr(self, "available", True),
        }
    
    def assign_patient(self, patient_id):
        """Assign a patient to a staff"""
        if patient_id not in self.assigned_patients:
            self.assigned_patients.append(patient_id)
            return True
        return False
    
    def get_patient_count(self):
        """Get number of assigned patients"""
        return len(self.assigned_patients)
    
    def can_accept_patient(self, max_patients: int = 5):
        """Check if staff can accept more patients"""
        return self.get_patient_count() < max_patients
    
class RegisteredNurse(HospitalStaff):
    """Class representing a registered nurse, inheriting from HospitalStaff"""
    def get_role(self):
        return "registered_nurse"
    
    def get_display_role(self):
        return "Registered Nurse"
    
class NursePractitioner(HospitalStaff):
    """Class representing a nurse practitioner, inheriting from HospitalStaff"""
    def get_role(self):
        return "nurse_practitioner"
    
    def get_display_role(self):
        return "Nurse Practitioner"
    
class SeniorConsultant(HospitalStaff):
    """Class representing a senior consultant, inheriting from HospitalStaff"""
    def __init__(self, id, username, password, name):
        super().__init__(id, username, password, name, assigned_patients=[])
    
    def get_role(self):
        return "senior_consultant"
    
    def get_display_role(self):
        return "Senior Consultant"
    
    def provide_feedback(self, log_id, feedback):
        """Create feedback for a medical log"""
        return StaffFeedback(
            id=0,  # Will be set by DataManager
            log_id=log_id,
            feedback=feedback,
            consultant_name=self.name,
            timestamp=datetime.now().strftime('%d/%m/%Y %H:%M')
        )

class Manager(HospitalStaff):
    """Class representing a manager, inheriting from HospitalStaff"""
    def __init__(self, id, username, password, name):
        super().__init__(id, username, password, name, assigned_patients=[])
    
    def get_role(self):
        return "manager"
    
    def get_display_role(self):
        return "Manager"

    def can_unassign_patient(self, patient) -> bool:
        """Check if a staff can be unassigned"""
        return len(getattr(patient, "assigned_staff", [])) >= 2
    
    def _record_assignment_event(self, data_manager, staff_id, patient_id, action):
        """Record timestamp of the assignment"""
        data_manager.data.setdefault("assignment_history", []).append({
            "timestamp": datetime.now().strftime("%d/%m/%Y %H:%M"),
            "staff_id": staff_id,
            "patient_id": patient_id,
            "action": action,
        })
        data_manager.save_data()

    def _notify(self, data_manager, message, recipient_ids=None, recipient_roles=None):
        """Generate notificaton for an event"""
        notif = Notification(
            id=len(data_manager.data.get("notifications", [])) + 1,
            message=message,
            timestamp=datetime.now().strftime("%d/%m/%Y %H:%M"),
            recipient_ids=recipient_ids,
            recipient_roles=recipient_roles,
        )
        data_manager.add_notification(notif)

    def can_accept_patient_24h(self, data_manager, staff, limit=5):
        """Check if a staff can handle more patient within 24h"""
        if not staff.can_accept_patient(limit):
            return False
        return data_manager.count_assignments_in_last_24h(staff.id) < limit
    
    def assign_patient_with_policies(self, data_manager, patient, staff):
        """Assign patient to staff with regulations and timestamp recorded"""
        patient = data_manager.get_user_by_id(patient.id)
        staff = data_manager.get_user_by_id(staff.id)
        if patient.id in getattr(staff, "assigned_patients", []):
            return False, f"Patient {patient.name} is already assigned to {staff.name}."
        if not self.can_accept_patient_24h(data_manager, staff, limit=5):
            return False, f"{staff.name} already has 5 patients."
        staff.assign_patient(patient.id)
        patient.add_assigned_staff(staff.id)
        self._record_assignment_event(
            data_manager, staff_id=staff.id, patient_id=patient.id, action="assign"
        )
        self._notify(
            data_manager,
            f"{staff.name} has been assigned patient {patient.name}.",
            recipient_ids=[staff.id],
        )
        data_manager.store_user(staff)
        data_manager.store_user(patient)
        data_manager.save_data()
        return True, f"Assigned {patient.name} to {staff.name}."

    def set_staff_availability(self, data_manager, staff, available):
        staff.available = bool(available)
        for rec in data_manager.data.get('users', []):
            rid = rec.get('id') if isinstance(rec, dict) else getattr(rec, 'id', None)
            if rid == staff.id:
                if isinstance(rec, dict):
                    rec['available'] = staff.available
                else:
                    setattr(rec, 'available', staff.available)
                break
        data_manager.store_user(staff)
        return (True, f"{staff.name} is now {('Available' if staff.available else 'Unavailable')}.")
    
    def create_staff_account(self, data_manager, role, username, password, name):
        allowed = {"registered_nurse", "nurse_practitioner"}
        if role not in allowed:
            return None, "Role must be nurse_practitioner or registered_nurse."
        if any(getattr(u, "username", None) == username for u in data_manager.get_users()):
            return None, f"Username '{username}' already exists."
        next_id = max((getattr(u, "id", 0) for u in data_manager.get_users()), default=0) + 1
        role_cls = {
            "registered_nurse": RegisteredNurse,
            "nurse_practitioner": NursePractitioner,
        }[role]
        new_user = role_cls(next_id, username, password, name, assigned_patients=[])
        new_user.available = True
        data_manager.store_user(new_user)
        return new_user, f"{new_user.get_display_role()} account created for {name}."

    def create_patient_account(self, data_manager, username, password, name, citizen_id=""):
        if any(getattr(u, "username", None) == username for u in data_manager.get_users()):
            return None, f"Username '{username}' already exists."
        next_id = max((getattr(u, "id", 0) for u in data_manager.get_users()), default=0) + 1
        new_patient = Patient(
            next_id, username, password, name,
            citizen_id=citizen_id, assigned_staff=[]
        )
        data_manager.store_user(new_patient)
        return new_patient, f"Patient created: {name} (Citizen ID: {citizen_id or '—'})"
  
    def delete_account(self, data_manager, target_user):
        """Managers can delete accounts; cannot delete their own."""
        if getattr(target_user, "id", None) == getattr(self, "id", None):
            return False, "You cannot delete your own account from here."
        data_manager.delete_user_and_cleanup(target_user)
        role_name = target_user.get_display_role() if hasattr(target_user, "get_display_role") else target_user.__class__.__name__
        return True, f"Deleted {role_name}: {getattr(target_user, 'name', '(no name)')} (ID {getattr(target_user, 'id', '?')})."