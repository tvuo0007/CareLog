from dataclasses import dataclass, asdict

@dataclass
class PatientLog:
    """Data class representing a patient log"""
    id: int
    patient_id: int
    mood: int
    pain_level: int
    feelings: str
    timestamp: str
    author: str
    author_role: str
    
    def to_dict(self):
        return asdict(self)

@dataclass
class MedicalLog:
    """Data class representing a medical log"""
    id: int
    patient_id: int
    heart_rate: int
    blood_pressure: str
    eyesight: str
    notes: str
    timestamp: str
    author: str
    author_role: str
    
    def to_dict(self):
        return asdict(self)

@dataclass
class Appointment:
    """Data class representing an appointment"""
    id: int
    patient_id: int
    staff_id: int
    patient_name: str
    staff_name: str
    date: str
    time: str
    status: str
    notes: str
    
    def to_dict(self):
        return asdict(self)

@dataclass
class Notification:
    """Data class representing a notification"""
    id: int
    message: str
    timestamp: str
    recipient_ids: list[int] | None = None
    recipient_roles: list[str] | None = None
    
    def to_dict(self):
        return asdict(self)

@dataclass
class StaffFeedback:
    """Data class representing a staff feedback"""
    id: int
    log_id: int
    feedback: str
    consultant_name: str
    timestamp: str
    
    def to_dict(self):
        return asdict(self)