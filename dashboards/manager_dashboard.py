from dashboards.dashboard import DashBoard
import streamlit as st
from datetime import datetime
import pandas as pd
import time

def now_str():
    return datetime.now().strftime("%d/%m/%Y %H:%M")

class ManagerDashboard(DashBoard):
    def __init__(self, manager, data_manager):
        super().__init__(manager, data_manager)
        self.manager = manager

    @staticmethod
    def _convert_to_datetime(s: str):
        if not s:
            return None
        s = s.strip()
        try:
            return datetime.strptime(s, "%d/%m/%Y %H:%M")
        except (ValueError, TypeError):
            return None

    @staticmethod
    def week_of_month(dt):
        return (dt.day - 1) // 7 + 1

    @staticmethod
    def fmt(u):
        role_fn = getattr(u, "get_display_role", None) or getattr(u, "get_role", None)
        role = role_fn() if callable(role_fn) else u.__class__.__name__
        role = role.replace("_", " ").title()
        tail = f" @{u.username}" if getattr(u, "username", None) else ""
        return f"{role} — {u.name} (ID {u.id}){tail}"

    def _staff(self):
        return self.data_manager.get_staff()

    def _patients(self):
        return self.data_manager.get_patients()

    def _user(self, uid):
        return self.data_manager.get_user_by_id(uid)

    def render(self):
        self.render_header("Manager Dashboard", f"Welcome, {self.manager.name}")
        if st.button("Refresh"):
            st.rerun()
        # Retrieve and display relevant statistics
        staff = self._staff()
        patients = self._patients()
        rn_np = [u for u in staff if u.get_role() in {"registered_nurse", "nurse_practitioner"}]
        col1, col2, col3, col4 = st.columns(4)
        col1.metric("Total Patients", len(patients))
        col2.metric("Registered Nurses", sum(s.get_role() == "registered_nurse" for s in staff))
        col3.metric("Nurse Practitioners", sum(s.get_role() == "nurse_practitioner" for s in staff))
        col4.metric("Max Load / Staff", max((s.get_patient_count() for s in staff), default=0))
        st.markdown("---")

        tab_assign, tab_staff, tab_reports, tab_analytics, tab_accounts, tab_notif = st.tabs(
            ["Assign / Reassign", "Staff & Availability", "Reports & Export", "Analytics", "Accounts", "Notifcation"]
        )
        with tab_assign:
            st.subheader("Assign / Reassign Patient")
            sub_assign, sub_unassign = st.tabs(["Assign", "Unassign"])
            with sub_assign:
                self._render_assign_section()
            with sub_unassign:
                self._render_unassign_section()

        with tab_staff:
            st.subheader("Staff Availability")
            query = st.text_input("Search staff")
            max_load = st.slider("Max patients", 0, 10, 10)
            filtered = [
                u for u in rn_np
                if (not query or query.lower() in (u.name + u.get_role()).lower())
                and u.get_patient_count() <= max_load
            ]
            for s in filtered:
                col1, col2 = st.columns([3, 1])
                col1.write(f"{s.get_display_role()} - {s.name}")
                avail = st.toggle("Available", value=getattr(s, "available", True), key=f"avail_{s.id}")
                if avail != getattr(s, "available", True):
                    ok, msg = self.manager.set_staff_availability(self.data_manager, s, avail)
                    try:
                        st.toast(msg)
                    except Exception:
                        st.success(msg if ok else f"Failed: {msg}")

        with tab_reports:
            # Allow the manager to view and download the report
            st.subheader("Reports (last 7 days)")
            keys, assigns, unassigns = self.data_manager.track_assignments("day", 7)
            if keys:
                df = pd.DataFrame({"Date": keys, "Assigned": assigns, "Unassigned": unassigns})
                st.dataframe(df, width=1000, height=220)
                st.download_button(
                    "Download CSV",
                    df.to_csv(index=False).encode(),
                    f"carelog_assignments_last_7_days_{datetime.now().date()}.csv",
                    mime="text/csv",
                )
            else:
                st.info("No assignment activity in the last 7 days.")

        with tab_analytics:
            st.subheader("Analytics")
            keys, assigns, unassigns = self.data_manager.track_assignments("day", 14)
            if keys:
                st.caption("Assignment activity (last 14 days)")
                st.line_chart(pd.DataFrame({"Assigned": assigns, "Unassigned": unassigns}, index=keys))
            choice = st.selectbox(
                "View",
                ["Patients per Staff (now)", "Idle Staff (no patients)"],
                index=0
            )

            if choice == "Patients per Staff (now)":
                df = pd.DataFrame(
                    {"patients": [s.get_patient_count() for s in rn_np]},
                    index=[f"{s.get_display_role()} - {s.name}" for s in rn_np],
                )
                st.bar_chart(df)
            else:
                idle = [s for s in rn_np if s.get_patient_count() == 0]
                if not idle:
                    st.success("No idle staff.")
                else:
                    st.warning(f"Idle staff: {len(idle)}")
                    for s in idle:
                        st.write(f"- {s.get_display_role()} - {s.name}")

        with tab_accounts:
            self._render_create_users()

        with tab_notif:
            notifications = self.data_manager.get_notifications()
            #Show notifications in timestamp order
            st.subheader("My Notifications")
            if notifications:
                for notif in sorted(notifications, key=lambda x: x.timestamp, reverse=True):
                    st.write(f"**{notif.message}**")
                    st.write(f"Timestamp: {notif.timestamp}")
                    st.markdown("---")  
            else:
                st.write("No new notifications")

    def _render_assign_section(self):
        """Allow the manager to assign patient with creating draft before finalizing the assignment"""
        staff = self._staff()
        patients = self._patients()
        assignable_roles = {"registered_nurse", "nurse_practitioner"}
        assignable_staff = [u for u in staff if u.get_role() in assignable_roles]

        patient = st.selectbox(
            "Select patient",
            patients,
            format_func=lambda u: f"{u.name} (ID {u.id})",
            key="mgr_assign_patient",
        )

        available_staff = [
            u for u in assignable_staff
            if getattr(u, "available", True)
            and patient.id not in getattr(u, "assigned_patients", [])
            and u.get_patient_count() < 5
        ]
        if not available_staff:
            st.info("No available staff for this patient right now.")
            return

        staff_member = st.selectbox(
            "Assign to staff",
            available_staff,
            format_func=lambda u: f"{u.get_display_role()} - {u.name} (ID {u.id}) (Patients: {u.get_patient_count()})",
            key="mgr_assign_staff",
        )

        assigned_now = [m for m in staff if patient.id in getattr(m, "assigned_patients", [])]
        st.caption("Currently assigned to: " + (", ".join(m.name for m in assigned_now) if assigned_now else "None"))
        note = st.text_area("Note to assignee (optional)", key="mgr_assign_note")
        disabled_create = staff_member.get_patient_count() >= 5
        if st.button("Create Draft", type="secondary", disabled=disabled_create, key="mgr_assign_create_draft"):
            seq = st.session_state.setdefault("draft_seq", 0)
            st.session_state["draft_seq"] = seq + 1
            st.session_state["assign_draft"] = {
                "tempid": f"draft-{seq}",
                "patient_id": patient.id,
                "staff_id": staff_member.id,
                "note": (note or "").strip(),
                "created_at": now_str(),
            }

        draft = st.session_state.get("assign_draft")
        if not draft:
            return

        st.info(
            "Confirm assignment\n\n"
            f"- Draft ID: {draft['tempid']}\n"
            f"- Patient: {patient.name} (ID {patient.id})\n"
            f"- Staff: {staff_member.get_display_role()} - {staff_member.name} (ID {staff_member.id})\n"
            f"- Note: {draft['note'] or '(none)'}"
        )
        confirm = st.checkbox("I confirm the above assignment details", key="mgr_assign_confirm")
        if st.button("Confirm and Save", type="primary", disabled=not confirm, key="mgr_assign_commit"):
            p_obj = self._user(draft["patient_id"])
            s_obj = self._user(draft["staff_id"])
            if not (p_obj and s_obj):
                st.error("Draft references unknown user(s).")
                return
            ok, message_text = self.manager.assign_patient_with_policies(self.data_manager, p_obj, s_obj)
            if ok and draft["note"]:
                self.manager._notify(
                    self.data_manager,
                    message=f"Manager note for {p_obj.name}: {draft['note']}",
                    recipient_ids=[s_obj.id],
                )
            if ok:
                st.success(message_text)
                st.session_state.pop("assign_draft", None)
                time.sleep(1)
                st.rerun()
            else:
                if message_text.startswith("Patient ") and "already assigned" in message_text:
                    st.info(message_text)
                else:
                    st.error(message_text)

    def _render_unassign_section(self):
        """Allow manager to unassign patient from a staff"""
        staff = self._staff()
        patients = self._patients()

        patient = st.selectbox(
            "Select patient to unassign",
            patients,
            format_func=lambda u: f"{u.name} (ID {u.id})",
            key="mgr_unassign_patient",
        )
        assigned_staff_objs = [m for m in staff if patient.id in getattr(m, "assigned_patients", [])]
        if not assigned_staff_objs:
            st.info("This patient is not currently assigned to any staff.")
            return
        st.caption("Currently assigned to: " + ", ".join(m.name for m in assigned_staff_objs))
        rm_staff = st.selectbox(
            "Select staff to unassign",
            assigned_staff_objs,
            key=f"mgr_unassign_staff_{patient.id}",
            format_func=lambda u: f"{u.get_display_role()} - {u.name} (ID {u.id})",
        )
        if st.button("Delete assignment", key=f"mgr_btn_unassign_{patient.id}_{rm_staff.id}"):
            changed = False
            if patient.id in getattr(rm_staff, "assigned_patients", []):
                rm_staff.assigned_patients.remove(patient.id)
                changed = True
            if rm_staff.id in getattr(patient, "assigned_staff", []):
                patient.assigned_staff.remove(rm_staff.id)
                changed = True
            if changed:
                self.data_manager.data.setdefault("assignment_history", []).append({
                    "timestamp": now_str(),
                    "staff_id": rm_staff.id,
                    "patient_id": patient.id,
                    "action": "unassign",
                })
                self.data_manager.update_user(patient)
                self.data_manager.update_user(rm_staff)
                self.data_manager.save_data()
                st.success(f"Unassigned {patient.name} from {rm_staff.name}.")
            else:
                st.info("That assignment did not exist.")

    def _render_create_users(self):
        st.subheader("Add / Delete Accounts")
        self._create_staff_section()
        self._create_patient_section()
        self._delete_account_section()

    def _create_staff_section(self):
        st.markdown("#### Add Staff")
        if st.session_state.get("reset_staff_form", False):
            for k in ("staff_full_name", "staff_username", "staff_password", "staff_confirm"):
                st.session_state.pop(k, None)
            st.session_state["reset_staff_form"] = False
        role = st.selectbox("Role", ["registered_nurse", "nurse_practitioner"], key="staff_role")
        name = st.text_input("Staff full name", key="staff_full_name", placeholder="e.g., Farah Ali")
        username = st.text_input("Staff username", key="staff_username", placeholder="e.g., farah.ali")
        password = st.text_input("Staff password", key="staff_password", type="password", placeholder="Set a password")
        confirm = st.checkbox("I confirm the details are correct", key="staff_confirm")
        if confirm and st.button("Create Staff", type="primary", key="staff_create_btn"):
            if all([role, name, username, password]):
                obj, msg = self.manager.create_staff_account(self.data_manager, role, username, password, name)
                if obj:
                    st.success(msg)
                    time.sleep(1)
                    st.session_state["reset_staff_form"] = True
                    st.rerun()
                else:
                    st.error(msg)
            else:
                st.warning("Fill all fields.")

    def _create_patient_section(self):
        st.markdown("#### Add Patient")
        name = st.text_input("Full name", key="newp_name")
        username = st.text_input("Username", key="newp_user")
        password = st.text_input("Password", type="password", key="newp_pass")
        citizen = st.text_input("Citizen ID (optional)", key="newp_cid")
        if st.checkbox("Confirm details", key="newp_conf") and st.button("Create Patient", type="secondary"):
            if all([name, username, password]):
                obj, msg = self.manager.create_patient_account(self.data_manager, username, password, name, citizen)
                st.success(msg) if obj else st.error(msg)
            else:
                st.warning("Required fields missing.")

    def _delete_account_section(self):
        st.markdown("### Delete Account")
        users = [u for u in self.data_manager.get_users() if u.id != self.manager.id]
        target = st.selectbox("Select account", users, format_func=self.fmt)
        expected = getattr(target, "username", None) or target.name
        confirm = st.text_input(f"Type **{expected}** to confirm deletion")
        if st.checkbox("I understand this is permanent.") and confirm == expected:
            if st.button("Delete account", type="primary"):
                ok, msg = self.manager.delete_account(self.data_manager, target)
                st.success("Deleted successfully!") if ok else st.error(msg)