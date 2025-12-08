from app.users import Patient, RegisteredNurse, NursePractitioner, SeniorConsultant


def test_patient_to_dict_and_auth():
    patient = Patient(id=1, username="pat", password="pw", name="Pat", citizen_id="CID001", assigned_staff=[2])
    d = patient.to_dict()
    assert d["role"] == "patient"
    assert patient.authenticate("pw") is True
    assert patient.authenticate("wrong") is False


def test_hospitalstaff_assign_and_capacity():
    reg_nur = RegisteredNurse(id=2, username="rn", password="pw", name="RN", assigned_patients=[1,2,3,4])
    assert reg_nur.get_patient_count() == 4
    # can accept until 5
    assert reg_nur.can_accept_patient(max_patients=5) is True

    # Manager should do this, but we test the function for now
    added = reg_nur.assign_patient(5)
    assert added is True
    # duplicate assign returns False
    added_dup = reg_nur.assign_patient(5)
    assert added_dup is False


def test_can_accept_boundary():
    # exactly at limit
    np = NursePractitioner(id=3, username="np", password="pw", name="NP", assigned_patients=[1,2,3,4,5])
    assert np.get_patient_count() == 5
    assert np.can_accept_patient(max_patients=5) is False

def test_consultant_feedback():
    sc = SeniorConsultant(id=4, username="sc", password="pw", name="Dr")
    fb = sc.provide_feedback(log_id=10, feedback="Looks good")
    assert fb.log_id == 10 and fb.feedback == "Looks good"

