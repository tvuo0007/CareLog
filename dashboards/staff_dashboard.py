from dashboards.dashboard import *
import time
class StaffDashboard(DashBoard):
    """Staff dashboard implementation (for RN and NP)"""
    
    def __init__(self, staff, data_manager):
        super().__init__(staff, data_manager)
        self.staff = staff
    
    def render(self):
        role_display = self.staff.get_display_role() if hasattr(self.staff, 'get_display_role') else self.staff.get_role()
        self.render_header("Nurse Dashboard", f"{self.staff.name} - {role_display}")
        # Retrieve and show the statistics of number of patients, appointments, and notifications
        assigned_patients = self._get_assigned_patients()
        all_appointments = self.data_manager.get_all_appointments()
        notifications = self.data_manager.get_notifications()
        
        col1, col2, col3 = st.columns(3)
        col1.metric("Assigned Patients", self.staff.get_patient_count())
        col2.metric("Appointments Booked", len([a for a in all_appointments if a.staff_id == self.staff.id]))
        col3.metric("Notifications", len(notifications))
        
        st.markdown("---")
        tab1, tab2, tab3 = st.tabs(["View Patient", "View Log's feedback", "Notification"])

        with tab1:
            # Layout 2 columns. One to display patient lists and one display patient details based on the selected patient
            col1, col2 = st.columns([1, 3])
            
            with col1:
                self._render_patient_list(assigned_patients)
            
            with col2:
                self._render_patient_details(assigned_patients)

        with tab2:
            # Show the Senior consultant feedback for the medical logs of their assigned patients
            st.subheader("Senior Consultant Feedback")
            # Allow selecting a patient to view feedback for (or view all)
            assigned_opts = [None] + [p.id for p in assigned_patients]
            sel = st.selectbox("Select patient (or All)", options=assigned_opts, format_func=lambda x: "All Patients" if x is None else next((p.name for p in assigned_patients if p.id == x), str(x)))
            self._render_feedback_view(sel, assigned_patients)

        with tab3:
            #Show notifications in timestamp order
            st.subheader("My Notifications")
            if notifications:
                for notif in sorted(notifications, key=lambda x: x.timestamp, reverse=True):
                    st.write(f"**{notif.message}**")
                    st.write(f"Timestamp: {notif.timestamp}")
                    st.markdown("---")  
            else:
                st.write("No new notifications")


    def _get_assigned_patients(self):
        patients = []
        for patient_id in self.staff.assigned_patients:
            patient = self.data_manager.get_user_by_id(patient_id)
            if patient and isinstance(patient, Patient):
                patients.append(patient)
        return patients

    def _get_feedback_for_patient(self, patient_id: int):
        """Return list of StaffFeedback objects for a given patient id by checking medical logs linked feedback."""
        # Find medical log ids for this patient
        medical_logs = self.data_manager.get_medical_logs(patient_id)
        log_ids = [ml.id for ml in medical_logs]
        # Get all staff feedback and filter by log_id
        all_feedback = self.data_manager.get_staff_feedback(None)
        feedbacks = [fb for fb in all_feedback if fb.log_id in log_ids]
        # We'll return tuples (feedback, medical_log)
        out = []
        for fb in feedbacks:
            med = next((m for m in medical_logs if m.id == fb.log_id), None)
            out.append((fb, med))
        return out
    

    def _render_feedback_view(self, selected_patient_id, assigned_patients):
        """Render feedback list for selected patient or all assigned patients."""
        if selected_patient_id is None:
            # Show feedback across all assigned patients grouped by patient
            combined = []
            for p in assigned_patients:
                fbs = self._get_feedback_for_patient(p.id)
                for fb in fbs:
                    combined.append((p, fb))
            if not combined:
                st.info("No consultant feedback available for your patients.")
                return

            # Render grouped
            for patient, tup in combined:
                fb, med = tup
                header = f"{patient.name} — {fb.timestamp} — By {fb.consultant_name}"
                with st.expander(header):
                    if med:
                        st.markdown(f"**Medical Log ({med.timestamp}) — By {med.author}**")
                        col1, col2, col3 = st.columns(3)
                        col1.metric("Heart Rate", f"{med.heart_rate} bpm")
                        col2.metric("Blood Pressure", med.blood_pressure)
                        col3.metric("Eyesight", med.eyesight)
                        st.write(f"**Notes:** {med.notes}")
                        st.markdown("---")
                    st.write(fb.feedback)
        else:
            # Single patient
            patient = self.data_manager.get_user_by_id(selected_patient_id)
            if not patient:
                st.error("Patient not found")
                return
            feedbacks = self._get_feedback_for_patient(patient.id)
            if not feedbacks:
                st.info(f"No consultant feedback for {patient.name}.")
                return
            for fb, med in sorted(feedbacks, key=lambda x: x[0].timestamp, reverse=True):
                header = f"{fb.timestamp} — By {fb.consultant_name}"
                with st.expander(header):
                    if med:
                        st.markdown(f"**Medical Log ({med.timestamp}) — By {med.author}**")
                        col1, col2, col3 = st.columns(3)
                        col1.metric("Heart Rate", f"{med.heart_rate} bpm")
                        col2.metric("Blood Pressure", med.blood_pressure)
                        col3.metric("Eyesight", med.eyesight)
                        st.write(f"**Notes:** {med.notes}")
                        st.markdown("---")
                    st.write(fb.feedback)
    
    def _render_patient_list(self, patients):
        st.subheader("My Patients")
        
        if patients:
            # Create a dictionary mapping patient names to their IDs
            patient_options = {f"👤 {patient.name}": patient.id for patient in patients}

            # Display the selectbox
            selected_name = st.selectbox("Select a patient", list(patient_options.keys()))

            # Update session state with the selected patient's ID
            st.session_state.selected_patient_id = patient_options[selected_name]
        else:
            st.info("No patients assigned")
    
    def _render_patient_details(self, assigned_patients):
        selected_patient = self.data_manager.get_user_by_id(st.session_state.selected_patient_id)

        if not selected_patient:
            st.info("Select a patient to view details")
            return

        st.subheader(f"Patient: {selected_patient.name}")
        
        tab1, tab2, tab3 = st.tabs(["📊 Patient Records", "🏥 Add Medical Log", "📅 Schedule Appointment"])
        
        with tab1:
            self._render_patient_records(selected_patient)
        
        with tab2:
            self._render_medical_log_form(selected_patient)
        
        with tab3:
            self._render_appointment_form(assigned_patients)
    
    def _render_patient_records(self, patient):
        """This displays the patient logs and medical logs of the selected patient"""
        st.markdown("#### Patient Self-Logs")
        patient_logs = self.data_manager.get_patient_logs(patient.id)
        
        if patient_logs:
            # Show recent patient logs
            for log in reversed(patient_logs[-5:]):
                with st.expander(f"{log.timestamp} - Mood: {log.mood}/10, Pain: {log.pain_level}/10"):
                    st.write(f"**Feelings:** {log.feelings}")
        else:
            st.info("No patient logs available")
        
        st.markdown("---")
        st.markdown("#### Medical Logs")
        medical_logs = self.data_manager.get_medical_logs(patient.id)
        
        if medical_logs:
            for log in reversed(medical_logs):
                with st.expander(f"{log.timestamp} - By {log.author}"):
                    col1, col2, col3 = st.columns(3)
                    col1.metric("Heart Rate", f"{log.heart_rate} bpm")
                    col2.metric("Blood Pressure", log.blood_pressure)
                    col3.metric("Eyesight", log.eyesight)
                    st.write(f"**Notes:** {log.notes}")
        else:
            st.info("No medical logs available")
    
    def _render_medical_log_form(self, patient):
        st.markdown("#### Add New Medical Log")
        
        with st.form("medical_log_form"):
            col1, col2 = st.columns(2)
            with col1:
                heart_rate = st.number_input("Heart Rate (bpm)", min_value=0, max_value=200, value=72)
                blood_pressure = st.text_input("Blood Pressure", value="120/80")
            with col2:
                eyesight = st.text_input("Eyesight", value="20/20")
            
            notes = st.text_area("Clinical Notes", height=150)
            
            if st.form_submit_button("Save Medical Log", width="stretch"):
                new_log = MedicalLog(
                    id=len(self.data_manager.data['medical_logs']) + 1,
                    patient_id=patient.id,
                    heart_rate=heart_rate,
                    blood_pressure=blood_pressure,
                    eyesight=eyesight,
                    notes=notes,
                    timestamp=datetime.now().strftime('%d/%m/%Y %H:%M'),
                    author=self.staff.name,
                    author_role=self.staff.get_role()
                )
                self.data_manager.add_medical_log(new_log)
                st.success("Medical log saved successfully!")
                time.sleep(1)
                st.rerun()
    
    def _render_appointment_form(self, assigned_patients):
        st.markdown("#### Schedule New Appointment")
        
        with st.form("appointment_form"):
            patient_select = st.selectbox(
                "Select Patient",
                options=[p.id for p in assigned_patients],
                format_func=lambda x: next(p.name for p in assigned_patients if p.id == x)
            )
            
            col1, col2 = st.columns(2)
            with col1:
                apt_date = st.date_input("Date")
            with col2:
                apt_time = st.time_input("Time")
            
            apt_notes = st.text_input("Appointment Notes")
            
            if st.form_submit_button("Schedule Appointment", width="stretch"):
                patient = self.data_manager.get_user_by_id(patient_select)
                new_apt = Appointment(
                    id=len(self.data_manager.data['appointments']) + 1,
                    patient_id=patient_select,
                    staff_id=self.staff.id,
                    patient_name=patient.name,
                    staff_name=self.staff.name,
                    date=apt_date.strftime('%d/%m/%Y'),
                    time=apt_time.strftime('%H:%M'),
                    status='scheduled',
                    notes=apt_notes
                )
                self.data_manager.add_appointment(new_apt)
                
                notification = Notification(
                    id=len(self.data_manager.data['notifications']) + 1,
                    message=f"New appointment scheduled for {patient.name}",
                    timestamp=datetime.now().strftime('%d/%m/%Y %H:%M')
                )
                self.data_manager.add_notification(notification)
                
                st.success("Appointment scheduled successfully!")
                time.sleep(1)
                st.rerun()
