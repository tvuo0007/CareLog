from dashboards.dashboard import *
class ConsultantDashboard(DashBoard):
    """Senior consultant dashboard implementation"""
    
    def __init__(self, consultant, data_manager):
        super().__init__(consultant, data_manager)
        self.consultant = consultant
    
    def render(self):
        self.render_header("Senior Consultant Dashboard", self.consultant.name)
        # Retrieve and display the relevant statistics such as number of patients, patient logs, and medical logs
        all_patients = self.data_manager.get_patients()
        all_medical_logs = self.data_manager.get_all_medical_logs()
        all_patient_logs = self.data_manager.get_all_patient_logs()
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Total Patients", len(all_patients))
        col2.metric("Medical Logs", len(all_medical_logs))
        col3.metric("Patient Logs", len(all_patient_logs))
        
        st.markdown("---")
        
        tab1, tab2, tab3 = st.tabs(["Review Logs", "Staff Feedback", "Notification"])
        
        with tab1:
            self._render_review_logs(all_patients, all_medical_logs, all_patient_logs)
        
        with tab2:
            self._render_staff_feedback(all_medical_logs)

        with tab3:
            self._render_notification()
    
    def _render_review_logs(self, all_patients, all_medical_logs, all_patient_logs):
        st.subheader("All Patient & Staff Logs")
        
        col1, col2 = st.columns(2)
        with col1:
            log_type = st.selectbox("Log Type", ["Medical Logs", "Patient Logs"])
        with col2:
            patient_filter = st.selectbox(
                "Filter by Patient",
                ["All"] + [p.name for p in all_patients]
            )
        
        if log_type == "Medical Logs":
            logs_to_show = all_medical_logs
            # Show medical logs for specific patient
            if patient_filter != "All":
                patient_id = next(p.id for p in all_patients if p.name == patient_filter)
                logs_to_show = [log for log in logs_to_show if log.patient_id == patient_id]
            if len(logs_to_show) == 0:
                st.info("No logs to display")
            else:
                for log in reversed(logs_to_show):
                    patient = self.data_manager.get_user_by_id(log.patient_id)
                    with st.expander(f"{patient.name} - {log.timestamp} - By {log.author}"):
                        col1, col2, col3 = st.columns(3)
                        col1.metric("Heart Rate", f"{log.heart_rate} bpm")
                        col2.metric("Blood Pressure", log.blood_pressure)
                        col3.metric("Eyesight", log.eyesight)
                        st.write(f"**Notes:** {log.notes}")
                        st.caption(f"Author: {log.author} ({log.author_role})")
        else:
            logs_to_show = all_patient_logs
            if patient_filter != "All":
                # Show patient logs for specific patient
                patient_id = next(p.id for p in all_patients if p.name == patient_filter)
                logs_to_show = [log for log in logs_to_show if log.patient_id == patient_id]
            if len(logs_to_show) == 0:
                st.info("No logs to display")
            else:
                for log in reversed(logs_to_show):
                    patient = self.data_manager.get_user_by_id(log.patient_id)
                    with st.expander(f"{patient.name} - {log.timestamp} - Mood: {log.mood}/10, Pain: {log.pain_level}/10"):
                        st.write(f"**Feelings:** {log.feelings}")
                        st.caption(f"Author: {log.author} ({log.author_role})")
    
    def _render_staff_feedback(self, all_medical_logs):
        st.subheader("Provide Staff Feedback")
        st.markdown("#### Recent Medical Logs")
        
        for log in reversed(all_medical_logs[-10:]):
            patient = self.data_manager.get_user_by_id(log.patient_id)
            with st.expander(f"{patient.name} - {log.timestamp} - By {log.author}"):
                col1, col2, col3 = st.columns(3)
                col1.metric("Heart Rate", f"{log.heart_rate} bpm")
                col2.metric("Blood Pressure", log.blood_pressure)
                col3.metric("Eyesight", log.eyesight)
                st.write(f"**Notes:** {log.notes}")
                
                # Feedback form
                with st.form(f"feedback_form_{log.id}"):
                    feedback_text = st.text_area("Your Feedback", key=f"feedback_{log.id}")
                    if st.form_submit_button("Submit Feedback"):
                        feedback = self.consultant.provide_feedback(log.id, feedback_text)
                        self.data_manager.add_staff_feedback(feedback)
                        st.success("Feedback submitted successfully!")
                        st.rerun()
                
                # Show existing feedback
                existing_feedback = self.data_manager.get_staff_feedback(log.id)
                if existing_feedback:
                    st.markdown("**Previous Feedback:**")
                    for fb in existing_feedback:
                        st.info(f"{fb.feedback}\n\n— {fb.consultant_name} at {fb.timestamp}")

    def _render_notification(self):
        st.subheader("My Notifications")
        notifications = self.data_manager.get_notifications()
        if notifications:
            for notif in notifications:
                st.write(f"**{notif.message}**")
                st.write(f"Timestamp: {notif.timestamp}")
                st.markdown("---")  
        else:
            st.write("No new notifications")
