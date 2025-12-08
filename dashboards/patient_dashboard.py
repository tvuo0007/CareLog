from dashboards.dashboard import *
import time
from datetime import datetime
# ---- Patient dashboard ----
class PatientDashboard(DashBoard):
    """Patient dashboard implementation"""
    
    def __init__(self, patient, data_manager):
        super().__init__(patient, data_manager)
        self.patient = patient
    
    def render(self):
        self.render_header("Patient Dashboard", f"Welcome, {self.patient.name}")
        
        # Metrics to display statistics of the number of logs, appointments, and notifications
        my_logs = self.data_manager.get_patient_logs(self.patient.id)
        my_appointments = self.data_manager.get_appointments(self.patient.id, 'patient')
        notifications = self._get_notification_patient()

        col1, col2, col3 = st.columns(3)
        col1.metric("Total Logs", len(my_logs))
        col2.metric("Appointments", len(my_appointments))
        col3.metric("Notifications", len(notifications))
        
        st.markdown("---")
        
        # Tabs to navigate through each feature
        tab1, tab2, tab3, tab4, tab5 = st.tabs(["Health Logs", "Appointments", "Profile", "Notification", "Emergency"])
        
        with tab1:
            self._render_health_logs(my_logs)
        
        with tab2:
            self._render_appointments(my_appointments)
        
        with tab3:
            self._render_profile()

        with tab4:
            self._render_notification()
        
        with tab5:
            self._render_emergency_help()
    
    def _render_health_logs(self, logs):
        col1, col2 = st.columns([2, 1])
        
        with col1:
            st.subheader("My Health Logs")
            
            if logs:
                # Show most 5 recent logs
                st.markdown("#### Recent Logs")
                for log in reversed(logs[-5:]):
                    with st.expander(f"{log.timestamp} - Mood: {log.mood}/10, Pain: {log.pain_level}/10"):
                        st.write(f"**Feelings:** {log.feelings}")
                        st.caption(f"Logged by: {log.author} ({log.author_role})")
            else:
                st.info("No logs yet. Create your first log!")
        
        with col2:
            st.subheader("Create New Log")
            self._render_log_form()
    
    def _render_log_form(self):
        # Render a log form by allowing patient to slide for their mood and pain, and some additional box
        # for them to express their feeling
        with st.form("patient_log_form"):
            mood = st.slider("Mood (1-10)", 1, 10, 5)
            pain_level = st.slider("Pain Level (0-10)", 0, 10, 0)
            feelings = st.text_area("How are you feeling?", height=150)
            
            if st.form_submit_button("Submit Log", width="stretch"):
                new_log = PatientLog(
                    id=len(self.data_manager.data['patient_logs']) + 1,
                    patient_id=self.patient.id,
                    mood=mood,
                    pain_level=pain_level,
                    feelings=feelings,
                    timestamp=datetime.now().strftime('%d/%m/%Y %H:%M'),
                    author=self.patient.name,
                    author_role=self.patient.get_role()
                )
                self.data_manager.add_patient_log(new_log)
                patient = self.data_manager.get_user_by_id(self.patient.id)
                assigned_staff_ids = getattr(patient, "assigned_staff", [])
                # Add notification
                notification = Notification(
                    id=len(self.data_manager.data['notifications']) + 1,
                    message=f"New patient log from {self.patient.name}",
                    timestamp=datetime.now().strftime('%d/%m/%Y %H:%M'),
                    recipient_ids=assigned_staff_ids,     
                    recipient_roles=["registered_nurse", "nurse_practitioner"]
                )
                self.data_manager.add_notification(notification)
                
                st.success("Log submitted successfully!")
                time.sleep(1) # Pause for 1 seconds before rerun
                st.rerun()
    
    def _render_appointments(self, appointments):
        st.subheader("My Appointments")
        
        if appointments:
            for apt in appointments:
                with st.container():
                    col1, col2, col3 = st.columns([2, 1, 1])
                    col1.write(f"**{apt.staff_name}**")
                    col2.write(f"📅 {apt.date}")
                    col3.write(f"🕐 {apt.time}")
                    st.write(f"*{apt.notes}*")
                    st.info("scheduled")
                    st.markdown("---")
        else:
            st.info("No appointments scheduled")
    
    def _render_profile(self):
        st.subheader("Profile Information")
        st.write(f"**Name:** {self.patient.name}")
        st.write(f"**Citizen ID:** {self.patient.citizen_id}")
        st.write(f"**Role:** Patient")
        
        st.subheader("Update citizen ID")
        with st.form("update_profile"):
            new_citizen_id = st.text_input("Update Citizen ID", value=self.patient.citizen_id)
            if st.form_submit_button("Update"):
                self.patient.citizen_id = new_citizen_id
                self.data_manager.update_user(self.patient)
                st.success("Profile updated successfully!")
                time.sleep(1) # Pause for 1 second before rerun
                st.rerun()

        st.subheader("Update Password")
        with st.form("update_password"):
            old_password = st.text_input("Enter old Password", type= "password" ,placeholder = "Old Password")
            new_password = st.text_input("New Password", type = "password" , placeholder = "New Password")
            confirm_password = st.text_input("Confirm New Password" , type = "password" ,placeholder = "Confirm Password")
            submitted  = st.form_submit_button("Update")
            if submitted:
                if old_password != self.patient.password:
                    st.error("Incorrect Current Password")
                elif old_password == new_password:
                    st.error("Cannot reuse the same password!")
                elif len(new_password) < 8 or len(new_password) > 32:
                    st.error("Password must be between length 8 to 32!")
                elif new_password != confirm_password:
                    st.error("New password and confirm password does not match")
                else:
                    self.patient.password = new_password
                    self.data_manager.update_user(self.patient)
                    st.success("Password updated successfully!")
                    time.sleep(1) # Pause for 1 second before rerun
                    st.rerun()

    def _get_notification_patient(self):
        all_notifications = self.data_manager.get_notifications()
        patient_notifications = [n for n in all_notifications if (self.patient.name in n.message and "New patient log" in n.message) or 
                                 (n.recipient_ids and self.patient.id in n.recipient_ids) or 
                                 (n.recipient_roles and self.patient.get_role() in n.recipient_roles)]
        return patient_notifications

    def _render_notification(self):
        # Filter notifications, sorted by timestamp so the patient can see notifications relating to them
        st.subheader("My Notifications")
        patient_notifications = self._get_notification_patient()
        patient_notifications.sort(key=lambda x: x.timestamp, reverse=True)
        if patient_notifications:
            for notification in patient_notifications:
                st.write(f"**{notification.message}**")
                st.write(f"Timestamp: {notification.timestamp}")
                st.markdown("---")
        else:
            st.info("No new notifications")

    def _render_emergency_help(self):
        """Create a button to send a help message in notification sections"""
        st.subheader("Emergency Help")
        if st.button("Send Emergency Help Request", key="emergency_help_button"):
            assigned_staff_ids = getattr(self.patient, "assigned_staff", [])
            notification = Notification(
                id=len(self.data_manager.data['notifications']) + 1,
                message=f"Emergency help request from {self.patient.name}",
                timestamp=datetime.now().strftime('%d/%m/%Y %H:%M'),
                recipient_ids=assigned_staff_ids,
                recipient_roles=["registered_nurse", "nurse_practitioner"]
            )
            self.data_manager.add_notification(notification)
            st.success("Emergency help request sent!")
            time.sleep(1) # Pause for 1 second before rerun
            st.rerun()