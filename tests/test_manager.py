import datetime
import pytest
import sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from app.business import DataManager
from app.users import Manager, RegisteredNurse, NursePractitioner, Patient, HospitalStaff

TS_FMT = '%d/%m/%Y %H:%M'


def dm_with(users=None, data=None):
    """Build a DataManager backed by in-memory dict, no file I/O."""
    dm = DataManager()
    dm.data = data or {'users': [], 'notifications': [], 'assignment_history': []}
    if hasattr(dm, 'save_data'):
        try:
            dm.save_data = lambda *a, **k: None  # avoid disk I/O in tests
        except Exception:
            pass
    if users:
        for u in users:
            if hasattr(dm, 'store_user'):
                dm.store_user(u)
            elif hasattr(dm, 'add_user'):
                dm.add_user(u)
            else:
                rec = u.to_dict() if hasattr(u, 'to_dict') else u.__dict__
                dm.data['users'].append(rec)
    return dm


def now_minus(minutes=0, hours=0, days=0):
    return (datetime.datetime.now() - datetime.timedelta(minutes=minutes, hours=hours, days=days)).strftime(TS_FMT)


def find_user(dm, uid):
    for u in dm.get_users():
        if getattr(u, 'id', None) == uid:
            return u
    raise AssertionError('user not found')


def count_notifs(dm, *, to_id=None, contains=None):
    ns = dm.data.get('notifications', [])
    if to_id is not None:
        ns = [n for n in ns if isinstance(n, dict) and 'recipient_ids' in n and to_id in n['recipient_ids']]
    if contains:
        ns = [n for n in ns if contains in n.get('message', '')]
    return len(ns)


@pytest.fixture
def setup_simple():
    m = Manager(99, 'mgr', 'pw', 'Manager')
    rn1 = RegisteredNurse(1, 'rn1', 'pw', 'RN One', assigned_patients=[])
    rn2 = RegisteredNurse(2, 'rn2', 'pw', 'RN Two', assigned_patients=[])
    np1 = NursePractitioner(3, 'np1', 'pw', 'NP One', assigned_patients=[])
    patient_1 = Patient(10, 'patient_1', 'pw', 'Pat One', citizen_id='C1', assigned_staff=[])
    patient_2 = Patient(11, 'patient_2', 'pw', 'Pat Two', citizen_id='C2', assigned_staff=[])
    dm = dm_with(users=[m, rn1, rn2, np1, patient_1, patient_2])
    return (m, rn1, rn2, np1, patient_1, patient_2, dm)


def test_assign_success_adds_links_history_and_notification(setup_simple):
    m, rn1, rn2, np1, patient_1, patient_2, dm = setup_simple
    ok, msg = m.assign_patient_with_policies(dm, patient_1, rn1)
    assert ok

    rn1_now = find_user(dm, rn1.id)
    p1_now = find_user(dm, patient_1.id)
    assert patient_1.id in rn1_now.assigned_patients
    assert rn1.id in p1_now.assigned_staff

    hist = [e for e in dm.data['assignment_history'] if e.get('staff_id') == rn1.id and e.get('patient_id') == patient_1.id]
    assert any(e.get('action') == 'assign' for e in hist)
    assert count_notifs(dm, to_id=rn1.id, contains=patient_1.name) == 1

def test_set_staff_availability_persists(setup_simple):
    m, rn1, rn2, np1, patient_1, patient_2, dm = setup_simple
    ok, _ = m.set_staff_availability(dm, rn1, available=False)
    assert ok and rn1.available is False 
    ok, _ = m.set_staff_availability(dm, rn1, available=True)
    assert ok and rn1.available is True  


def test_history_and_notifications_shapes(setup_simple):
    m, rn1, rn2, np1, patient_1, patient_2, dm = setup_simple
    assert m.assign_patient_with_policies(dm, patient_1, rn1)[0]
    assert isinstance(dm.data.get('assignment_history'), list)
    assert isinstance(dm.data.get('notifications'), list)
    ev = dm.data['assignment_history'][-1]
    assert {'timestamp', 'staff_id', 'patient_id', 'action'} <= set(ev.keys())
    notif = dm.data['notifications'][-1]
    assert 'message' in notif and ('recipient_ids' in notif or 'recipient_roles' in notif)

def test_create_staff_account_success_and_defaults():
    m = Manager(1, "mgr", "pw", "Mgr")
    dm = dm_with([m])
    rn, msg = m.create_staff_account(dm, role="registered_nurse", username="rn1", password="pw", name="RN One")
    np, _   = m.create_staff_account(dm, role="nurse_practitioner", username="np1", password="pw", name="NP One")
    assert rn.get_role() == "registered_nurse" and rn.available is True
    assert np.get_role() == "nurse_practitioner" and np.available is True
    assert "account created" in msg.lower()
    assert len({u.id for u in dm.get_users()}) == len(dm.get_users())


def test_create_staff_account_invalid_role_rejected():
    m = Manager(1, "mgr", "pw", "Mgr")
    dm = dm_with([m])
    usr, msg = m.create_staff_account(dm, role="physician_assistant", username="x", password="pw", name="X")
    assert usr is None and "role must be" in msg.lower()


def test_delete_account_self_forbidden():
    m = Manager(1, "mgr", "pw", "Mgr")
    dm = dm_with([m])
    ok, msg = m.delete_account(dm, m)
    assert ok is False and "cannot delete your own" in msg.lower()

def test_assign_24h_boundary_allows_when_4_blocks_when_5():
    m = Manager(1, "mgr", "pw", "Mgr")
    rn = RegisteredNurse(2, "rn", "pw", "RN", assigned_patients=[])
    p  = Patient(10, "p", "pw", "Pat", citizen_id="C", assigned_staff=[])
    dm = dm_with([m, rn, p])
    dm.data["assignment_history"] = [
        {"timestamp": now_minus(hours=i*2), "staff_id": rn.id, "patient_id": 100+i, "action": "assign"}
        for i in range(4)
    ]
    ok4, _ = m.assign_patient_with_policies(dm, p, rn)
    assert ok4
    rn = find_user(dm, rn.id)
    rn.assigned_patients.remove(p.id)
    p = find_user(dm, p.id)
    p.assigned_staff.remove(rn.id)
    dm.data["assignment_history"].append({"timestamp": now_minus(hours=1), "staff_id": rn.id, "patient_id": 200, "action": "assign"})

    ok5, msg5 = m.assign_patient_with_policies(dm, p, rn)
    assert not ok5 and ("5" in msg5 or "limit" in msg5.lower())

def test_assign_duplicate_message_text():
    m = Manager(1, "mgr", "pw", "Mgr")
    rn = RegisteredNurse(2, "rn", "pw", "RN", assigned_patients=[])
    p  = Patient(10, "p", "pw", "Pat", citizen_id="C", assigned_staff=[])
    dm = dm_with([m, rn, p])
    assert m.assign_patient_with_policies(dm, p, rn)[0]
    ok, msg = m.assign_patient_with_policies(dm, p, rn)
    assert ok is False and "already assigned" in msg.lower()

def test_set_staff_availability_toggles_and_persists_both_places():
    m = Manager(1, "mgr", "pw", "Mgr")
    rn = RegisteredNurse(2, "rn", "pw", "RN", assigned_patients=[])
    dm = dm_with([m, rn])
    ok1, msg1 = m.set_staff_availability(dm, rn, available=False)
    assert ok1 and rn.available is False and "unavailable" in msg1.lower()
    raw = next(rec for rec in dm.data["users"] if rec.get("id") == rn.id)
    assert raw.get("available") is False

    ok2, msg2 = m.set_staff_availability(dm, rn, available=True)
    assert ok2 and rn.available is True and "available" in msg2.lower()
    raw = next(rec for rec in dm.data["users"] if rec.get("id") == rn.id)
    assert raw.get("available") is True


def test_can_unassign_patient_requires_at_least_two_staff():
    m = Manager(1, "mgr", "pw", "Mgr")
    rn1 = RegisteredNurse(2, "rn1", "pw", "RN1", assigned_patients=[])
    rn2 = RegisteredNurse(3, "rn2", "pw", "RN2", assigned_patients=[])
    p   = Patient(10, "p", "pw", "Pat", citizen_id="C", assigned_staff=[])
    rn1.assign_patient(p.id); p.add_assigned_staff(rn1.id)
    assert m.can_unassign_patient(p) is False
    rn2.assign_patient(p.id); p.add_assigned_staff(rn2.id)
    assert m.can_unassign_patient(p) is True