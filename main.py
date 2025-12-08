from dashboards.patient_dashboard import *
from app.business import *
from dashboards.manager_dashboard import ManagerDashboard
from dashboards.staff_dashboard import StaffDashboard
from dashboards.seniorconsultant_dashboard import ConsultantDashboard
# ---- DashBoard Creator ----
class DashboardCreator:
    """To create appropriate dashboard based on user role"""
    @staticmethod
    def create_dashboard(user, data_manager):
        role = user.get_role()

        if role == "patient":
            return PatientDashboard(user, data_manager)
        elif role == "manager":
            return ManagerDashboard(user, data_manager)
        elif role in ['registered_nurse', 'nurse_practitioner']:
            return StaffDashboard(user, data_manager)
        elif role == 'senior_consultant':
            return ConsultantDashboard(user, data_manager)
        else:
            raise ValueError(f"Unknown user role: {role}")
        
# ---- Main ----
class CarelogApp:
    """Main application class"""
    def __init__(self):
        self.data_manager = DataManager()
        self.auth_service = AuthService(self.data_manager)
        self._initialize_session_state()
    
    def _initialize_session_state(self):
        """Initialize session state variables"""
        if 'current_user' not in st.session_state:
            st.session_state.current_user = None
        if 'selected_patient_id' not in st.session_state:
            st.session_state.selected_patient_id = None
    
    
    def render_sidebar(self):
        """Render sidebar content"""
        with st.sidebar:
            
            if st.session_state.current_user:
                user = st.session_state.current_user
                
                # Get display role
                if hasattr(user, "get_display_role"):
                    role_display = user.get_display_role()
                else:
                    role_display = user.get_role().replace("_", " ").title()
                
                st.markdown(f"### 👤 {user.name}")
                st.markdown(f"**Role:** {role_display}")
                
                # Show additional info based on user role
                if user.get_role() == "patient":
                    st.markdown(f"**Citizen ID:** {user.citizen_id}")
                elif user.get_role() in ['registered_nurse', 'nurse_practitioner']:
                    st.markdown(f"**Assigned Patients:** {user.get_patient_count()}")
                
                st.markdown("---")
                
                if st.button("🚪 Logout", width="stretch"):
                    st.session_state.current_user = None
                    st.rerun()              
                st.markdown("---")
    
    def render_login_page(self):
        """Render login page"""
        st.markdown("<h1 style='text-align: center; color: #1f77b4;'>🏥 CareLog</h1>", unsafe_allow_html=True)
        st.markdown("<h3 style='text-align: center; color: #666;'>Healthcare Management System</h3>", unsafe_allow_html=True)
        
        col1, col2, col3 = st.columns([1, 2, 1])
        
        with col2:
            with st.container():
                st.markdown("### Login")
                
                role = st.selectbox(
                    "Login as",
                    ["patient", "manager", "registered_nurse", "nurse_practitioner", "senior_consultant"],
                    format_func=lambda x: x.replace('_', ' ').title()
                )
                
                username = st.text_input("Username")
                password = st.text_input("Password", type="password")
                
                if st.button("Login", width="stretch"):
                    user = self.auth_service.authenticate(username, password, role)
                    
                    if user:
                        st.session_state.current_user = user
                        st.session_state.selected_patient_id = None
                        st.rerun()
                    else:
                        st.error("Invalid credentials or role mismatch")
    
    def run(self):
        """Main application entry point"""
        # Configure page
        st.set_page_config(
            page_title="CareLog - Healthcare Management System",
            page_icon="🏥",
            layout="wide",
            initial_sidebar_state="expanded"
        )
        
        # Render sidebar
        self.render_sidebar()
        
        # Render main content
        if not st.session_state.current_user:
            self.render_login_page()
        else:
            user = st.session_state.current_user
            dashboard = DashboardCreator.create_dashboard(user, self.data_manager)
            dashboard.render()

# ---- Running ----

if __name__ == "__main__":
    app = CarelogApp()
    app.run()