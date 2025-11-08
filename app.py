# app.py
import streamlit as st
import pandas as pd
import sqlite3
from io import BytesIO
from datetime import datetime
import time
import os

st.set_page_config(
    page_title="College Placement Portal",
    page_icon="🎓",
    layout="wide"
)

# ---------- Custom CSS ----------
st.markdown("""
<style>
    .main-header {
        font-size: 2.4rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 1rem;
    }
    .company-card {
        padding: 15px;
        border-radius: 8px;
        border-left: 4px solid #1f77b4;
        background-color: #f0f8ff;
        margin: 10px 0;
    }
    .alumni-card {
        padding: 15px;
        border-radius: 8px;
        border-left: 4px solid #28a745;
        background-color: #f0fff4;
        margin: 10px 0;
    }
    .question-card {
        padding: 12px;
        border-radius: 6px;
        border: 1px solid #e0e0e0;
        background-color: #fffaf0;
        margin: 8px 0;
    }
</style>
""", unsafe_allow_html=True)

# ---------- Database Path ----------
DB_PATH = "portal.db"

# ---------- Simple Database Functions ----------
def init_db_simple():
    """Simple database initialization without complex locking"""
    # First, delete the existing database if it's locked
    if os.path.exists(DB_PATH):
        try:
            os.remove(DB_PATH)
        except:
            pass  # If we can't delete it, continue anyway
    
    time.sleep(0.5)  # Small delay
    
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    
    # Create tables
    cur.execute("""
        CREATE TABLE IF NOT EXISTS drives (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company_name TEXT,
            role TEXT,
            package TEXT,
            eligibility TEXT,
            description TEXT,
            rounds TEXT,
            deadline TEXT,
            status TEXT,
            venue TEXT,
            date_time TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS alumni (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            graduation_year INTEGER,
            department TEXT,
            current_company TEXT,
            position TEXT,
            linkedin TEXT,
            advice TEXT
        )
    """)
    
    cur.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT,
            question_type TEXT,
            question TEXT,
            answer TEXT,
            difficulty TEXT
        )
    """)
    
    conn.commit()
    conn.close()

def add_sample_data():
    """Add sample data to the database"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    
    # Sample alumni
    alumni_data = [
        ('Alice Johnson', 2020, 'Computer Science', 'Google', 'Senior Software Engineer', 
         'https://linkedin.com/in/alicejohnson', 'Focus on DSA and system design.'),
        ('Bob Smith', 2019, 'Computer Science', 'Microsoft', 'SDE II', 
         'https://linkedin.com/in/bobsmith', 'Build projects and contribute to open source.'),
        ('Carol Davis', 2021, 'Computer Science', 'Amazon', 'SDE I', 
         'https://linkedin.com/in/caroldavis', 'Networking is key. Attend tech meetups.')
    ]
    
    for alum in alumni_data:
        try:
            cur.execute("INSERT INTO alumni (name, graduation_year, department, current_company, position, linkedin, advice) VALUES (?, ?, ?, ?, ?, ?, ?)", alum)
        except:
            pass
    
    # Sample questions
    questions_data = [
        ('Google', 'DSA', 'Find the longest substring without repeating characters.', 'Use sliding window technique.', 'Medium'),
        ('Amazon', 'DSA', 'Implement LRU cache.', 'Use hash map and doubly linked list.', 'Hard'),
        ('Microsoft', 'Aptitude', 'Speed of train calculation.', '45 km/hr', 'Medium')
    ]
    
    for q in questions_data:
        try:
            cur.execute("INSERT INTO questions (company, question_type, question, answer, difficulty) VALUES (?, ?, ?, ?, ?)", q)
        except:
            pass
    
    # Sample drives
    drives_data = [
        ('Tech Solutions Inc.', 'Software Developer', '12 LPA', 'CGPA >= 7.5', 
         'Looking for talented developers.', 'Aptitude,Technical,HR', '2024-12-31', 'Active', 
         'College Auditorium', 'March 15, 2024 - 10:00 AM'),
        ('Google', 'Software Engineer', '25 LPA', 'CGPA >= 8.0', 
         'Join cutting-edge projects.', 'Online,Technical,Host Matching', '2024-11-30', 'Active',
         'CS Department Lab', 'April 5, 2024 - 9:00 AM')
    ]
    
    for drive in drives_data:
        try:
            cur.execute("INSERT INTO drives (company_name, role, package, eligibility, description, rounds, deadline, status, venue, date_time) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", drive)
        except:
            pass
    
    conn.commit()
    conn.close()

def get_drives():
    """Get drives from database"""
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query("SELECT * FROM drives WHERE status = 'Active'", conn)
        conn.close()
        return df
    except:
        return pd.DataFrame()

def get_alumni():
    """Get alumni from database"""
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query("SELECT * FROM alumni", conn)
        conn.close()
        return df
    except:
        return pd.DataFrame()

def get_questions():
    """Get questions from database"""
    try:
        conn = sqlite3.connect(DB_PATH)
        df = pd.read_sql_query("SELECT * FROM questions", conn)
        conn.close()
        return df
    except:
        return pd.DataFrame()

# ---------- ATS Functions ----------
import re
import PyPDF2

COMMON_SKILLS = [
    "python", "java", "javascript", "html", "css", "react", "sql", "mysql",
    "machine learning", "data analysis", "git", "aws", "docker", "communication",
    "problem solving", "leadership", "teamwork"
]

def analyze_resume_simple(uploaded_file, job_description=""):
    """Simple resume analysis without complex file handling"""
    try:
        # Simple text extraction
        if uploaded_file.name.lower().endswith('.pdf'):
            uploaded_file.seek(0)
            reader = PyPDF2.PdfReader(BytesIO(uploaded_file.read()))
            text = ""
            for page in reader.pages:
                text += page.extract_text() or ""
        else:
            uploaded_file.seek(0)
            text = uploaded_file.read().decode('utf-8', errors='ignore')
        
        text = text.lower()
        
        # Extract skills
        skills = []
        for skill in COMMON_SKILLS:
            if re.search(r'\b' + re.escape(skill) + r'\b', text):
                skills.append(skill)
        
        # Simple score calculation
        if job_description:
            jd_words = set(re.findall(r'\w+', job_description.lower()))
            resume_words = set(re.findall(r'\w+', text))
            common_words = jd_words.intersection(resume_words)
            score = min(100, len(common_words) * 2)
        else:
            score = min(100, len(skills) * 5)
        
        return {
            "name": "Student",
            "skills": skills,
            "score": score
        }
    except Exception as e:
        return {
            "name": "Student",
            "skills": [],
            "score": 50
        }

# ---------- Main App ----------
def main():
    # Initialize database once
    if 'db_initialized' not in st.session_state:
        init_db_simple()
        add_sample_data()
        st.session_state.db_initialized = True
    
    # User session state
    if 'logged_in' not in st.session_state:
        st.session_state.logged_in = False
        st.session_state.user_role = None
        st.session_state.current_user = None
        st.session_state.resume_score = None
    
    if not st.session_state.logged_in:
        show_login()
    else:
        show_dashboard()

def show_login():
    st.markdown('<h1 class="main-header">🎓 College Placement Portal</h1>', unsafe_allow_html=True)
    
    with st.form("login_form"):
        username = st.text_input("Username")
        password = st.text_input("Password", type="password")
        role = st.selectbox("Role", ["Student", "TPO", "Company"])
        
        if st.form_submit_button("Login"):
            # Simple authentication
            if username and password:
                st.session_state.logged_in = True
                st.session_state.user_role = role
                st.session_state.current_user = username
                st.rerun()
            else:
                st.error("Please enter username and password")

def show_dashboard():
    st.sidebar.title(f"Welcome, {st.session_state.current_user}")
    st.sidebar.write(f"Role: {st.session_state.user_role}")
    
    if st.sidebar.button("Logout"):
        st.session_state.logged_in = False
        st.session_state.user_role = None
        st.session_state.current_user = None
        st.rerun()
    
    if st.session_state.user_role == "Student":
        show_student_dashboard()
    elif st.session_state.user_role == "TPO":
        show_tpo_dashboard()
    else:
        show_company_dashboard()

def show_student_dashboard():
    st.title("🎓 Student Dashboard")
    
    tab1, tab2, tab3, tab4 = st.tabs(["Upcoming Drives", "Alumni Network", "Practice Questions", "Resume Checker"])
    
    with tab1:
        st.subheader("🏢 Upcoming Placement Drives")
        drives_df = get_drives()
        
        if drives_df.empty:
            st.info("No active placement drives found.")
        else:
            for _, drive in drives_df.iterrows():
                st.markdown(f"""
                <div class="company-card">
                    <h3>{drive['company_name']} - {drive['role']}</h3>
                    <p><strong>Package:</strong> {drive['package']}</p>
                    <p><strong>Venue:</strong> {drive['venue']} | <strong>Date:</strong> {drive['date_time']}</p>
                    <p><strong>Eligibility:</strong> {drive['eligibility']}</p>
                </div>
                """, unsafe_allow_html=True)
                
                if st.button(f"Apply to {drive['company_name']}", key=f"apply_{drive['id']}"):
                    st.success(f"Applied to {drive['company_name']}!")
    
    with tab2:
        st.subheader("🌟 Alumni Network")
        alumni_df = get_alumni()
        
        if alumni_df.empty:
            st.info("No alumni data available.")
        else:
            for _, alum in alumni_df.iterrows():
                st.markdown(f"""
                <div class="alumni-card">
                    <h3>{alum['name']} - {alum['current_company']}</h3>
                    <p><strong>Position:</strong> {alum['position']}</p>
                    <p><strong>Advice:</strong> {alum['advice']}</p>
                    <p><a href="{alum['linkedin']}" target="_blank">Connect on LinkedIn</a></p>
                </div>
                """, unsafe_allow_html=True)
    
    with tab3:
        st.subheader("📚 Practice Questions")
        questions_df = get_questions()
        
        if questions_df.empty:
            st.info("No practice questions available.")
        else:
            for _, q in questions_df.iterrows():
                with st.expander(f"{q['company']} - {q['question_type']} ({q['difficulty']})"):
                    st.write(f"**Question:** {q['question']}")
                    if st.button("Show Answer", key=f"ans_{q['id']}"):
                        st.write(f"**Answer:** {q['answer']}")
    
    with tab4:
        st.subheader("📄 Resume Checker")
        uploaded_file = st.file_uploader("Upload Resume (PDF)", type=["pdf"])
        
        if uploaded_file:
            if st.button("Analyze Resume"):
                with st.spinner("Analyzing..."):
                    results = analyze_resume_simple(uploaded_file)
                    st.session_state.resume_score = results['score']
                    
                    st.success(f"Resume Score: {results['score']}%")
                    st.write(f"Skills Found: {', '.join(results['skills'])}")
                    
                    if results['score'] >= 70:
                        st.balloons()

def show_tpo_dashboard():
    st.title("📊 TPO Dashboard")
    st.info("Training & Placement Officer Dashboard")
    
    with st.expander("Add New Drive"):
        with st.form("new_drive"):
            company = st.text_input("Company Name")
            role = st.text_input("Job Role")
            package = st.text_input("Package")
            if st.form_submit_button("Add Drive"):
                st.success(f"Added drive for {company}")

def show_company_dashboard():
    st.title("🏢 Company Dashboard")
    st.info("Company Portal - Post drives and view candidates")

if __name__ == "__main__":
    main()