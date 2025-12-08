# Project
## CareLog: a healthcare management system
### Overview
- CareLog is a a lightweight, Python-based software solution designed for hospital staff and patients to log daily notes about patients. These logs include both standard clinical observations (e.g., mood, eating, pain level, diagnoses) and more personal, human-centred insights, such as stories patients share, their emotional concerns, cultural needs, or social context.
- This version demonstrate the patient dashboard, nurses dashboard, senior consultant dashboard, and manager dashboard and the features a patient can do within the app.
### Project structure

```
├── 📁 app
│ ├── 📄 business.py              # Contains the core logic of functional features
│ ├── 📄 data_models.py           # Contains the data classes for a patient log, medical log, and an appointment, etc.
│ ├── 📄 users.py                 # Contains classes and relevant methods for each user in the CareLog system
├── 📁 dashboards
│ ├── 📄 dashboard.py                   # Contains base class for all the dashboards
│ ├── 📄 patient_dashboard.py           # GUI design for patient dashboard
│ ├── 📄 manager_dashboard.py           # GUI design for manager dashboard
│ ├── 📄 seniorconsultant_dashboard.py  # GUI design for senior consultant dashboard
│ ├── 📄 staff_dashboard.py             # GUI design for nurses dashboard
├── 📁 data
│ ├── 🗂️ carelog.json             # Database of the CareLog
├── 📄 main.py                    # This will launch the GUI
├── 📜 README.md
├── 📁 tests
│ ├── 📄 test_business.py
│ ├── 📄 test_data_models.py
│ ├── 📄 test_manager.py
│ ├── 📄 test_patientflow.py
│ ├── 📄 test_users.py
│ ├── 📄 __init__.py

```
### Package requirements
To be able to run the code, make sure to install streamlit using this command in VS Code terminal
```
pip install streamlit
```
### Instructions
- To run the app, please use ``` streamlit run main.py ``` in the VS Code terminal
- To use the app as a patient, you can use one of the following accounts:
1. **username**: patient1; **password**: douwh12
2. **username**: patient2; **password**: sdoo32
- To use the app as a registered nurse or a nurse practitioner, you can use one of the following account:
1. **username**: nurse1; **password**: soweo123
2. **username**: np1; **password**: svhoho23
- To use the app as a senior consultant, you can use the account:
1. **username**: consultant1; **password**: weuoc2
- To use the app as a manager, you can use the account:
1. **username**: manager1; **password**: vsodo17
### Main features implemented for the users
- **Patient session**:
1. The app allows the patient to log in with credentials authentication. It will display a warning feedback if authentication failed.
2. The app allows the patient view their most recent 5 logs with details displayed such as the time they logged, their mood and pain level, their feelings, and the author of the logs.
3. The app allows the patient to log their mood and pain level along with their feeings or personal stories, with friendly notifications displayed in the sidebar
4. The app allows the patient to view their appointment details.
5. The app allows the patient to view their profile and update their information.
- **Nurses session**:
1. The app allows the nurses to view selected patient details (patient logs and medical logs)
2. The app allows the nurses to schedule appointment for the patients.
3. The app allows the nurses to create a medical log of basic figures (heart rate, blood pressure, and eyesight) with additional notes.
4. The app allows the nurses to view notifications on manager's assignment
- **Senior Consultant session**:
1. The app allows the senior consultant to review all the logs from staff and patients
2. The app allows the senior consultant to give feedback to the logs with timestamp recorded and previous feedback shown.
- **Manager session**:
1. The app allows the manager to assign/unassign patients from staff with regulations on number of assigned patients per staff and draft before finalizing.
2. The app allows the manager to see the number of assignments over the last 7 days and download data as csv file.
3. The app allows the manager to view the analytics of the assignment activities for the last 14 days and the patient per staff and idle staff.
4. The app allows the manager to manager staff and patient accounts (creating or deleting)
5. The app allows the manager to search for staff and toggle their availability

### Design choices
- We used dataclasses to store data for the patient logs, medical logs, appointments, notifications, and feedback.
- We used classes for the users. User is the base class for all users in the system. We also have another base class which inherits from User called HospitalStaff. The classes for other hospital staffs inherit from this base class.
- We used DataManager class to contain the core logic of loading and saving data as well as other functional functions.
- We used DashBoard class as a base class for all user dashboards. The DashBoard renders header and contains the abstract method render that would be defined in the child classes.
# Written by CL_WED_G1_FIT1056