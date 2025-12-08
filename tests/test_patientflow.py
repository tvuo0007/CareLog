from app.business import DataManager, AuthService, UserCreator
from app.data_models import PatientLog, Notification


def test_end_to_end_patient_flow(tmp_path):
    # Setup data manager with isolated file
    dm = DataManager(data_file=str(tmp_path / "patientflow.json"))
    auth = AuthService(dm)

    # Authenticate existing patient from default data
    user = auth.authenticate("patient1", "douwh12", "patient")
    assert user is not None

    # Initial counts
    initial_logs = dm.get_patient_logs(user.id)
    initial_notifs = dm.get_notifications()

    # Add a new log using the same flow as the dashboard would do
    new_log = PatientLog(
        id=999,
        patient_id=user.id,
        mood=9,
        pain_level=0,
        feelings="Great",
        timestamp="18/10/2025 14:00",
        author=user.name,
        author_role=user.get_role()
    )
    dm.add_patient_log(new_log)

    # Add a notification
    n = Notification(id=888, message=f"New patient log from {user.name}", timestamp="18/10/2025 14:01")
    dm.add_notification(n)

    # Verify counts increased
    after_logs = dm.get_patient_logs(user.id)
    after_notifs = dm.get_notifications()

    assert len(after_logs) == len(initial_logs) + 1
    assert len(after_notifs) == len(initial_notifs) + 1
