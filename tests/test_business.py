import os

from app.business import DataManager, UserCreator, AuthService
from app.data_models import PatientLog, Notification, MedicalLog


def test_datamanager_loads_default_when_missing(tmp_path):
    # use a non-existent file path
    fake_file = tmp_path / "nonexistent.json"
    dm = DataManager(data_file=str(fake_file))
    # default data should be loaded
    users = dm.get_users()
    assert len(users) >= 1


def test_get_user_by_credentials_and_auth(tmp_path):
    dm = DataManager(data_file=str(tmp_path / "x.json"))
    # ensure default users are present
    user = dm.get_user_by_credentials("patient1", "douwh12", "patient")
    assert user is not None
    auth = AuthService(dm)
    assert auth.authenticate("patient1", "douwh12", "patient") is not None
    # wrong password
    assert auth.authenticate("patient1", "wrong", "patient") is None


def test_add_and_get_patient_logs(tmp_path):
    dm = DataManager(data_file=str(tmp_path / "y.json"))
    # create a new patient log and add
    pl = PatientLog(id=99, patient_id=1, mood=8, pain_level=1, feelings="Good", timestamp="18/10/2025", author="A", author_role="patient")
    dm.add_patient_log(pl)
    logs = dm.get_patient_logs(1)
    # there should be at least the two default logs plus new one
    assert any(l.id == 99 for l in logs)

def test_add_and_get_medical_logs(tmp_path):
    dm = DataManager(data_file=str(tmp_path / "t.json"))
    # create a new medical log and add
    m1 = MedicalLog(id=2, patient_id=1, heart_rate=72, blood_pressure=120, eyesight=20, notes="Vital stable", timestamp="19=8/10/2025", author="B", author_role="registered_nurse")
    dm.add_medical_log(m1)
    logs = dm.get_medical_logs(1)
    assert any(l.id == 2 for l in logs)

def test_notifications_and_save(tmp_path):
    dm = DataManager(data_file=str(tmp_path / "z.json"))
    n = Notification(id=1, message="Hello", timestamp="18/10/2025")
    dm.add_notification(n)
    notifs = dm.get_notifications()
    assert any(noti.id == 1 for noti in notifs)
    # check file was created when saving
    assert os.path.exists(dm.data_file)
