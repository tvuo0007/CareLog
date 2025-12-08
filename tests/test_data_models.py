from app.data_models import PatientLog, MedicalLog, Appointment, Notification, StaffFeedback


def test_patientlog_to_dict():
    pl = PatientLog(
        id=1,
        patient_id=10,
        mood=5,
        pain_level=2,
        feelings="Feeling ok",
        timestamp="18/10/2025 10:00",
        author="Alice",
        author_role="patient",
    )

    d = pl.to_dict()
    assert d["id"] == 1
    assert d["patient_id"] == 10
    assert d["mood"] == 5
    assert isinstance(d["feelings"], str)


def test_medicallog_to_dict():
    ml = MedicalLog(
        id=2,
        patient_id=10,
        heart_rate=80,
        blood_pressure="120/80",
        eyesight="20/20",
        notes="Stable",
        timestamp="18/10/2025 11:00",
        author="Nurse",
        author_role="registered_nurse",
    )

    d = ml.to_dict()
    assert d["heart_rate"] == 80
    assert d["blood_pressure"] == "120/80"


def test_other_models_to_dict():
    ap = Appointment(
        id=3,
        patient_id=10,
        staff_id=2,
        patient_name="Alice",
        staff_name="Nurse",
        date="20/10/2025",
        time="09:00",
        status="booked",
        notes="Follow up",
    )
    n = Notification(id=4, message="Test", timestamp="18/10/2025 12:00")
    fb = StaffFeedback(id=5, log_id=2, feedback="OK", consultant_name="Dr.", timestamp="18/10/2025 13:00")

    assert isinstance(ap.to_dict(), dict)
    assert n.to_dict()["message"] == "Test"
    assert fb.to_dict()["log_id"] == 2
