from app.business import *
from app.data_models import *
from app.users import *
import streamlit as st
from abc import abstractmethod
# ---- Dashboard Base class ----
class DashBoard:
    """Base class for all dashboards"""
    def __init__(self, user, data_manager):
        self.user = user
        self.data_manager = data_manager
    
    @abstractmethod
    def render(self):
        """Render the dashboard"""
        pass
    
    def render_header(self, title, subtitle = ""):
        """Render common header"""
        st.title(title)
        if subtitle:
            st.markdown(f"**{subtitle}**")