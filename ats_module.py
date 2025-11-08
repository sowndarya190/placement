# app.py
import streamlit as st
import pandas as pd
import sqlite3
from io import BytesIO
from datetime import datetime
from ats_module import analyze_resume, save_analysis_to_db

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
    .role-card {
        padding: 18px;
        border-radius: 10px;
        border: 1px solid #ddd;
        margin: 8px 0;
        background-color: #f9f9f9;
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
    .resume-score-good {
        padding: 15px;
        border-radius: 8px;
        border-left: 4px solid #28a745;
        background-color: #f0fff4;
        margin: 10px 0;
    }
    .resume-score-average {
        padding: 15px;
        border-radius: 8px;
        border-left: 4px solid #ffc107;
        background-color: #fff9e6;
        margin: 10px 0;
    }
    .resume-score-poor {
        padding: 15px;
        border-radius: 8px;
        border-left: 4px solid #dc3545;
        background-color: #ffe6e6;
        margin: 10px 0;
    }
</style>
""", unsafe_allow_html=True)

# ---------- Database Path ----------
DB_PATH = "portal.db"

# ---------- Helper DB functions ----------
def init_db():
    """Create database and all required tables if they don't exist"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()

    # Placement drives table with all required columns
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
            venue TEXT DEFAULT 'College Auditorium',
            date_time TEXT DEFAULT '10:00 AM',
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # Resume analysis table (ATS results)
    cur.execute("""
        CREATE TABLE IF NOT EXISTS resume_analysis (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            skills TEXT,
            score INTEGER,
            company_name TEXT,
            job_role TEXT,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Alumni table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS alumni (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT,
            graduation_year INTEGER,
            department TEXT,
            current_company TEXT,
            position TEXT,
            linkedin TEXT,
            advice TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Questions table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS questions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            company TEXT,
            question_type TEXT,
            question TEXT,
            answer TEXT,
            difficulty TEXT,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)
    
    # Student applications table
    cur.execute("""
        CREATE TABLE IF NOT EXISTS student_applications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            student_username TEXT,
            company_name TEXT,
            job_role TEXT,
            application_date TEXT,
            status TEXT,
            resume_score REAL,
            created_at DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    conn.commit()
    conn.close()

def update_db_schema():
    """Update existing database with new columns"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    
    try:
        # Add missing columns to drives table
        cur.execute("PRAGMA table_info(drives)")
        columns = [column[1] for column in cur.fetchall()]
        
        if 'venue' not in columns:
            cur.execute("ALTER TABLE drives ADD COLUMN venue TEXT DEFAULT 'College Auditorium'")
            print("Added 'venue' column to drives table")
        
        if 'date_time' not in columns:
            cur.execute("ALTER TABLE drives ADD COLUMN date_time TEXT DEFAULT '10:00 AM'")
            print("Added 'date_time' column to drives table")
            
    except Exception as e:
        print(f"Schema update error: {e}")
    
    conn.commit()
    conn.close()

def save_drive_to_db(drive):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO drives (company_name, role, package, eligibility, description, rounds, deadline, status, venue, date_time)
        VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    """, (
        drive.get("company_name"),
        drive.get("role"),
        drive.get("package"),
        drive.get("eligibility"),
        drive.get("description"),
        ",".join(drive.get("rounds", [])),
        drive.get("deadline"),
        drive.get("status", "Active"),
        drive.get("venue", "College Auditorium"),
        drive.get("date_time", "10:00 AM")
    ))
    conn.commit()
    conn.close()

def get_drives_from_db():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM drives ORDER BY created_at DESC", conn)
    conn.close()
    return df

def get_alumni_from_db():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM alumni ORDER BY graduation_year DESC", conn)
    conn.close()
    return df

def get_questions_from_db():
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query("SELECT * FROM questions ORDER BY company, difficulty", conn)
    conn.close()
    return df

def save_application_to_db(student_username, company_name, job_role, status, resume_score):
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    cur.execute("""
        INSERT INTO student_applications (student_username, company_name, job_role, application_date, status, resume_score)
        VALUES (?, ?, ?, ?, ?, ?)
    """, (
        student_username,
        company_name,
        job_role,
        datetime.now().strftime("%Y-%m-%d"),
        status,
        resume_score
    ))
    conn.commit()
    conn.close()

def get_student_applications(student_username):
    conn = sqlite3.connect(DB_PATH)
    df = pd.read_sql_query(
        "SELECT * FROM student_applications WHERE student_username = ? ORDER BY created_at DESC", 
        conn, params=(student_username,)
    )
    conn.close()
    return df

# ---------- Initialize Sample Data ----------
def initialize_sample_data():
    """Initialize sample data if tables are empty"""
    conn = sqlite3.connect(DB_PATH)
    cur = conn.cursor()
    
    try:
        # Check if alumni table is empty
        cur.execute("SELECT COUNT(*) FROM alumni")
        if cur.fetchone()[0] == 0:
            sample_alumni = [
                ('Alice Johnson', 2020, 'Computer Science', 'Google', 'Senior Software Engineer', 
                 'https://linkedin.com/in/alicejohnson', 'Focus on DSA and system design. Practice leetcode daily.'),
                ('Bob Smith', 2019, 'Computer Science', 'Microsoft', 'Software Development Engineer II', 
                 'https://linkedin.com/in/bobsmith', 'Build projects and contribute to open source.'),
                ('Carol Davis', 2021, 'Computer Science', 'Amazon', 'SDE I', 
                 'https://linkedin.com/in/caroldavis', 'Networking is key. Attend tech meetups and conferences.'),
                ('David Wilson', 2018, 'Computer Science', 'Meta', 'Tech Lead', 
                 'https://linkedin.com/in/davidwilson', 'Master the fundamentals and practice communication skills.')
            ]
            cur.executemany("""
                INSERT INTO alumni (name, graduation_year, department, current_company, position, linkedin, advice)
                VALUES (?, ?, ?, ?, ?, ?, ?)
            """, sample_alumni)
        
        # Check if questions table is empty
        cur.execute("SELECT COUNT(*) FROM questions")
        if cur.fetchone()[0] == 0:
            sample_questions = [
                ('Google', 'DSA', 'Find the longest substring without repeating characters.', 
                 'Use sliding window technique with hash set.', 'Medium'),
                ('Amazon', 'DSA', 'Implement LRU cache.', 
                 'Use hash map and doubly linked list.', 'Hard'),
                ('Microsoft', 'Aptitude', 'A train 125 m long passes a man, running at 5 km/hr in the same direction in 10 seconds. Find the speed of the train.', 
                 '45 km/hr', 'Medium'),
                ('Google', 'DSA', 'Two Sum problem.', 
                 'Use hash map to store complements.', 'Easy'),
                ('Amazon', 'System Design', 'Design Twitter.', 
                 'Discuss microservices, feed generation, caching, and database sharding.', 'Hard'),
                ('Microsoft', 'DSA', 'Reverse a linked list.', 
                 'Use iterative method with three pointers.', 'Easy')
            ]
            cur.executemany("""
                INSERT INTO questions (company, question_type, question, answer, difficulty)
                VALUES (?, ?, ?, ?, ?)
            """, sample_questions)
        
        # Check if drives table is empty
        cur.execute("SELECT COUNT(*) FROM drives")
        if cur.fetchone()[0] == 0:
            sample_drives = [
                ('Tech Solutions Inc.', 'Software Developer', '12 LPA', 'CGPA >= 7.5, No Backlogs',
                 'Looking for talented software developers with strong problem-solving skills.',
                 'Aptitude Test,Technical Interview,HR Round', '2024-12-31', 'Active', 
                 'College Auditorium', 'March 15, 2024 - 10:00 AM'),
                ('Google', 'Software Engineer', '25 LPA', 'CGPA >= 8.0, Strong DSA skills',
                 'Join Google to work on cutting-edge technology projects.',
                 'Online Assessment,Technical Interviews,Host Matching', '2024-11-30', 'Active',
                 'CS Department Lab', 'April 5, 2024 - 9:00 AM'),
                ('Microsoft', 'Frontend Developer', '18 LPA', 'CGPA >= 7.0, React experience',
                 'Build amazing user experiences with Microsoft products.',
                 'Coding Test,Technical Interview,Manager Round', '2024-10-15', 'Active',
                 'IT Building Room 101', 'May 10, 2024 - 2:00 PM')
            ]
            cur.executemany("""
                INSERT INTO drives (company_name, role, package, eligibility, description, rounds, deadline, status, venue, date_time)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, sample_drives)
        
    except Exception as e:
        print(f"Sample data initialization error: {e}")
    
    conn.commit()
    conn.close()

# ---------- Main App Class ----------
class PlacementPortal:
    def __init__(self):
        init_db()
        update_db_schema()
        initialize_sample_data()
        self.init_state()

    def init_state(self):
        if 'users' not in st.session_state:
            st.session_state.users = {
                'tpo': {'password': 'tpo123', 'role': 'TPO', 'email': 'tpo@college.edu'},
                'hod_cs': {'password': 'hod123', 'role': 'HOD', 'department': 'Computer Science', 'email': 'hod.cs@college.edu'},
                'student1': {'password': 'student123', 'role': 'Student', 'department': 'Computer Science', 'email': 'student1@college.edu'},
                'company_acme': {'password': 'acme123', 'role': 'Company', 'company_name': 'Acme Corp', 'email': 'hr@acme.com'}
            }
        if 'logged_in' not in st.session_state:
            st.session_state.logged_in = False
            st.session_state.current_user = None
            st.session_state.user_role = None
            st.session_state.resume_score = None
            st.session_state.resume_results = None

    # ---------- Login ----------
    def login(self):
        st.markdown('<h1 class="main-header">🎓 College Placement Portal</h1>', unsafe_allow_html=True)
        st.write("Select your sign-in type and enter credentials.")
        col1, col2, col3 = st.columns(3)
        with col1:
            st.subheader("Student")
        with col2:
            st.subheader("Head of Dept (HOD)")
        with col3:
            st.subheader("Company / TPO")

        st.divider()
        with st.form("login_form"):
            role = st.selectbox("Sign in as", ["Student", "HOD", "TPO", "Company"])
            username = st.text_input("Username")
            password = st.text_input("Password", type="password")
            submitted = st.form_submit_button("Sign In")
            if submitted:
                users = st.session_state.users
                if username in users and users[username]['password'] == password and users[username]['role'] == role:
                    st.session_state.logged_in = True
                    st.session_state.current_user = username
                    st.session_state.user_role = role
                    st.success(f"Welcome {username}! Role: {role}")
                    st.rerun()
                else:
                    st.error("Invalid credentials or role mismatch.")

    # ---------- Student Dashboard ----------
    def student_dashboard(self):
        st.title("🎓 Student Dashboard")
        
        tab1, tab2, tab3, tab4, tab5, tab6 = st.tabs([
            "Upcoming Drives", "Alumni Network", "Practice Questions", 
            "Resume Checker", "My Applications", "Analytics"
        ])
        
        with tab1:
            self.upcoming_drives()
            
        with tab2:
            self.alumni_network()
            
        with tab3:
            self.practice_questions()
            
        with tab4:
            self.resume_checker()
            
        with tab5:
            self.student_applications()
            
        with tab6:
            self.analytics_dashboard()

    def upcoming_drives(self):
        st.subheader("🏢 Upcoming Placement Drives")
        
        # Get drives from database
        drives_df = get_drives_from_db()
        
        if drives_df.empty:
            st.info("No upcoming placement drives found.")
            return
            
        # Filter active drives
        active_drives = drives_df[drives_df['status'] == 'Active']
        
        if active_drives.empty:
            st.info("No active placement drives at the moment.")
            return
            
        for _, drive in active_drives.iterrows():
            with st.container():
                st.markdown(f"""
                <div class="company-card">
                    <h3>{drive['company_name']} - {drive['role']}</h3>
                    <p><strong>Package:</strong> {drive['package']} | <strong>Deadline:</strong> {drive['deadline']}</p>
                    <p><strong>Venue:</strong> {drive.get('venue', 'College Auditorium')} | <strong>Date & Time:</strong> {drive.get('date_time', 'To be announced')}</p>
                    <p><strong>Eligibility:</strong> {drive['eligibility']}</p>
                    <p><strong>Description:</strong> {drive['description']}</p>
                    <p><strong>Rounds:</strong> {drive['rounds'].replace(',', ', ')}</p>
                </div>
                """, unsafe_allow_html=True)
                
                col1, col2 = st.columns([1, 4])
                with col1:
                    if st.button("Apply Now", key=f"apply_{drive['id']}"):
                        # Check if resume is uploaded and score is good
                        if 'resume_score' in st.session_state and st.session_state.resume_score >= 70:
                            save_application_to_db(
                                st.session_state.current_user,
                                drive['company_name'],
                                drive['role'],
                                'Applied',
                                st.session_state.resume_score
                            )
                            st.success(f"Applied to {drive['company_name']} successfully!")
                        else:
                            st.warning("Please upload and check your resume first (Score should be >= 70%)")
                st.divider()

    def alumni_network(self):
        st.subheader("🌟 Alumni Success Stories")
        
        # Get alumni from database
        alumni_df = get_alumni_from_db()
        
        if alumni_df.empty:
            st.info("No alumni data available yet.")
            return
            
        search_name = st.text_input("🔍 Search Alumni by Name or Company")
        
        filtered_alumni = alumni_df
        if search_name:
            filtered_alumni = alumni_df[
                alumni_df['name'].str.contains(search_name, case=False, na=False) |
                alumni_df['current_company'].str.contains(search_name, case=False, na=False)
            ]
        
        if filtered_alumni.empty:
            st.info("No alumni found matching your search.")
            return
        
        for _, alum in filtered_alumni.iterrows():
            with st.container():
                st.markdown(f"""
                <div class="alumni-card">
                    <h3>{alum['name']} - {alum['current_company']}</h3>
                    <p><strong>Position:</strong> {alum['position']} | <strong>Graduated:</strong> {alum['graduation_year']} | <strong>Department:</strong> {alum['department']}</p>
                    <p><strong>Career Advice:</strong> {alum['advice']}</p>
                    <p><strong>LinkedIn:</strong> <a href="{alum['linkedin']}" target="_blank">Connect on LinkedIn</a></p>
                </div>
                """, unsafe_allow_html=True)
                
                # Add LinkedIn profile button
                if st.button(f"View {alum['name']}'s LinkedIn Profile", key=f"linkedin_{alum['id']}"):
                    st.markdown(f'<meta http-equiv="refresh" content="0; url={alum["linkedin"]}">', unsafe_allow_html=True)
                    st.success(f"Opening {alum['name']}'s LinkedIn profile...")
                
                st.divider()

    def practice_questions(self):
        st.subheader("📚 Practice Questions for Placements")
        
        # Get questions from database
        questions_df = get_questions_from_db()
        
        if questions_df.empty:
            st.info("No practice questions available yet.")
            return
            
        col1, col2, col3 = st.columns(3)
        
        with col1:
            company_filter = st.selectbox("Filter by Company", 
                                        ["All"] + list(questions_df['company'].unique()))
        with col2:
            type_filter = st.selectbox("Filter by Type", 
                                     ["All"] + list(questions_df['question_type'].unique()))
        with col3:
            difficulty_filter = st.selectbox("Filter by Difficulty", 
                                           ["All"] + list(questions_df['difficulty'].unique()))
        
        filtered_questions = questions_df
        if company_filter != "All":
            filtered_questions = filtered_questions[filtered_questions['company'] == company_filter]
        if type_filter != "All":
            filtered_questions = filtered_questions[filtered_questions['question_type'] == type_filter]
        if difficulty_filter != "All":
            filtered_questions = filtered_questions[filtered_questions['difficulty'] == difficulty_filter]
        
        if filtered_questions.empty:
            st.info("No questions found with the selected filters.")
            return
        
        for _, q in filtered_questions.iterrows():
            with st.expander(f"{q['company']} - {q['question_type']} ({q['difficulty']})"):
                st.markdown(f"""
                <div class="question-card">
                    <p><strong>Question:</strong> {q['question']}</p>
                </div>
                """, unsafe_allow_html=True)
                
                if st.button("Show Solution", key=f"solution_{q['id']}"):
                    st.markdown(f"**Solution:** {q['answer']}")
                
                st.divider()

    def resume_checker(self):
        st.subheader("📄 Resume ATS Checker")
        st.write("Upload your resume to check its ATS compatibility and get a score")
        
        with st.form("resume_check_form"):
            uploaded_file = st.file_uploader("Upload Resume (PDF/DOCX)", type=["pdf", "docx"])
            job_description = st.text_area("Paste Job Description (Optional)", 
                                         placeholder="Paste a sample job description to check match percentage...")
            
            submitted = st.form_submit_button("Analyze Resume")
            
            if submitted:
                if not uploaded_file:
                    st.warning("Please upload a resume file.")
                else:
                    with st.spinner("Analyzing your resume..."):
                        # Use a default job description if none provided
                        if not job_description:
                            job_description = """
                            Software Developer position requiring skills in Python, Java, JavaScript, 
                            SQL, Data Structures, Algorithms, Problem Solving, Communication skills, 
                            Teamwork, React, Node.js, MongoDB, Git, Docker, AWS.
                            """
                        
                        results = analyze_resume(uploaded_file, job_description)
                        
                        # Store results in session state
                        st.session_state.resume_results = results
                        st.session_state.resume_score = results['score']
                        
                        # Display results with appropriate styling
                        st.success("Resume analysis complete!")
                        
                        # Score-based styling
                        score = results['score']
                        if score >= 80:
                            css_class = "resume-score-good"
                            feedback = "Excellent! Your resume is well-optimized for ATS."
                        elif score >= 60:
                            css_class = "resume-score-average"
                            feedback = "Good, but there's room for improvement."
                        else:
                            css_class = "resume-score-poor"
                            feedback = "Needs significant improvement for better ATS compatibility."
                        
                        st.markdown(f"""
                        <div class="{css_class}">
                            <h3>ATS Score: {score}%</h3>
                            <p><strong>Feedback:</strong> {feedback}</p>
                            <p><strong>Candidate Name:</strong> {results['name']}</p>
                            <p><strong>Skills Found:</strong> {', '.join(results['skills'])}</p>
                        </div>
                        """, unsafe_allow_html=True)
                        
                        # Recommendations
                        st.subheader("📋 Recommendations to Improve Your Resume:")
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.write("✅ **Do's:**")
                            st.write("- Use standard section headings (Experience, Education, Skills)")
                            st.write("- Include relevant keywords from job description")
                            st.write("- Use bullet points for readability")
                            st.write("- Keep formatting clean and simple")
                            
                        with col2:
                            st.write("❌ **Don'ts:**")
                            st.write("- Don't use images or graphics")
                            st.write("- Avoid tables and columns")
                            st.write("- Don't use headers/footers")
                            st.write("- Avoid unusual fonts")

    def student_applications(self):
        st.subheader("📋 My Job Applications")
        
        applications_df = get_student_applications(st.session_state.current_user)
        
        if applications_df.empty:
            st.info("You haven't applied to any placement drives yet.")
            return
        
        # Display applications
        for _, app in applications_df.iterrows():
            col1, col2, col3, col4 = st.columns([2, 2, 1, 1])
            with col1:
                st.write(f"**{app['company_name']}**")
                st.write(app['job_role'])
            with col2:
                st.write(f"Applied: {app['application_date']}")
            with col3:
                # Color code status
                status = app['status']
                if status == 'Applied':
                    st.info("📝 Applied")
                elif status == 'Interview':
                    st.warning("🎯 Interview")
                elif status == 'Selected':
                    st.success("✅ Selected")
                elif status == 'Rejected':
                    st.error("❌ Rejected")
                else:
                    st.write(status)
            with col4:
                st.write(f"Score: {app['resume_score']}%")
            
            st.divider()

    def analytics_dashboard(self):
        st.subheader("📈 Placement Analytics")
        
        # Overall placement stats
        drives_df = get_drives_from_db()
        applications_df = get_student_applications(st.session_state.current_user)
        
        col1, col2, col3 = st.columns(3)
        with col1:
            total_drives = len(drives_df[drives_df['status'] == 'Active'])
            st.metric("Active Drives", total_drives)
        with col2:
            applications_count = len(applications_df)
            st.metric("My Applications", applications_count)
        with col3:
            if 'resume_score' in st.session_state:
                st.metric("My Resume Score", f"{st.session_state.resume_score}%")
            else:
                st.metric("My Resume Score", "Not checked")
        
        # Personal analytics
        st.subheader("📊 Your Placement Readiness")
        
        col1, col2, col3 = st.columns(3)
        with col1:
            # Mock skills data
            skills_learned = 8
            total_skills = 12
            st.metric("Skills Learned", f"{skills_learned}/{total_skills}")
        with col2:
            # Mock practice data
            questions_solved = 45
            st.metric("Questions Solved", questions_solved)
        with col3:
            # Mock interview data
            mock_interviews = 3
            st.metric("Mock Interviews", mock_interviews)
        
        # Progress bars
        st.subheader("🎯 Progress Tracking")
        
        st.write("Skills Completion:")
        skills_progress = skills_learned / total_skills
        st.progress(skills_progress)
        
        st.write("Application Progress:")
        application_progress = min(applications_count / 5, 1.0)  # Cap at 5 applications
        st.progress(application_progress)

    # ---------- TPO Dashboard ----------
    def tpo_dashboard(self):
        st.title("📊 Training & Placement Officer Dashboard")
        st.info("TPO Dashboard - Manage placement drives, companies, and analytics")
        
        tab1, tab2, tab3 = st.tabs(["Manage Drives", "View Analytics", "System Management"])
        
        with tab1:
            self.manage_drives()
        with tab2:
            self.tpo_analytics()
        with tab3:
            self.system_management()

    def manage_drives(self):
        st.subheader("Manage Placement Drives")
        
        with st.expander("Create New Placement Drive"):
            with st.form("new_drive_form"):
                col1, col2 = st.columns(2)
                with col1:
                    company_name = st.text_input("Company Name")
                    role = st.text_input("Job Role")
                    package = st.text_input("Package")
                    venue = st.text_input("Venue", value="College Auditorium")
                with col2:
                    eligibility = st.text_area("Eligibility Criteria")
                    deadline = st.date_input("Application Deadline")
                    date_time = st.text_input("Date & Time", value="10:00 AM")
                description = st.text_area("Job Description")
                rounds = st.text_input("Rounds (comma separated)", value="Aptitude Test, Technical Interview, HR Round")
                
                if st.form_submit_button("Create Drive"):
                    new_drive = {
                        'company_name': company_name,
                        'role': role,
                        'package': package,
                        'eligibility': eligibility,
                        'description': description,
                        'rounds': [r.strip() for r in rounds.split(',')],
                        'deadline': deadline.strftime('%Y-%m-%d'),
                        'status': 'Active',
                        'venue': venue,
                        'date_time': date_time
                    }
                    save_drive_to_db(new_drive)
                    st.success("Placement drive created successfully!")

    def tpo_analytics(self):
        st.subheader("Placement Analytics")
        
        drives_df = get_drives_from_db()
        applications_df = pd.read_sql_query("SELECT * FROM student_applications", sqlite3.connect(DB_PATH))
        
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("Total Drives", len(drives_df))
        with col2:
            st.metric("Active Drives", len(drives_df[drives_df['status'] == 'Active']))
        with col3:
            st.metric("Total Applications", len(applications_df))
        
        st.subheader("Recent Drives")
        st.dataframe(drives_df, use_container_width=True)

    def system_management(self):
        st.subheader("System Management")
        
        if st.button("Initialize Sample Data"):
            initialize_sample_data()
            st.success("Sample data initialized successfully!")
            
        if st.button("Clear All Data"):
            conn = sqlite3.connect(DB_PATH)
            cur = conn.cursor()
            tables = ['drives', 'alumni', 'questions', 'student_applications', 'resume_analysis']
            for table in tables:
                cur.execute(f"DELETE FROM {table}")
            conn.commit()
            conn.close()
            st.success("All data cleared!")

    # ---------- Company Dashboard ----------
    def company_dashboard(self):
        st.title("🏢 Company Dashboard")
        user = st.session_state.users[st.session_state.current_user]
        company_name = user.get("company_name", "")
        st.header(f"Welcome — {company_name}")

        tab1, tab2 = st.tabs(["Post Drive", "View Applicants"])
        with tab1:
            st.subheader("Post a Placement Drive")
            with st.form("company_post_drive"):
                role = st.text_input("Job Role")
                package = st.text_input("Package (e.g., 8 LPA)")
                eligibility = st.text_area("Eligibility Criteria")
                description = st.text_area("Job Description")
                rounds = st.text_input("Rounds (comma separated)", value="Aptitude Test, Technical Interview, HR Round")
                deadline = st.date_input("Application Deadline")
                venue = st.text_input("Venue", value="College Auditorium")
                date_time = st.text_input("Date & Time", value="10:00 AM")
                
                created = st.form_submit_button("Post Drive")
                if created:
                    new_drive = {
                        'company_name': company_name,
                        'role': role,
                        'package': package,
                        'eligibility': eligibility,
                        'description': description,
                        'rounds': [r.strip() for r in rounds.split(',')],
                        'deadline': deadline.strftime('%Y-%m-%d'),
                        'status': 'Active',
                        'venue': venue,
                        'date_time': date_time
                    }
                    save_drive_to_db(new_drive)
                    st.success("Drive posted successfully!")

        with tab2:
            st.subheader("View Analyzed Applicants for Your Company")
            conn = sqlite3.connect(DB_PATH)
            df = pd.read_sql_query("SELECT * FROM resume_analysis WHERE company_name = ? ORDER BY timestamp DESC", conn, params=(company_name,))
            conn.close()
            if df.empty:
                st.info("No analyzed applicants yet for your company.")
            else:
                min_score = st.slider("Filter by Minimum ATS Score", 0, 100, 70, key="company_min_score")
                filtered = df[df["score"] >= min_score]
                st.dataframe(filtered)
                def to_csv_bytes(df_):
                    return df_.to_csv(index=False).encode("utf-8")
                st.download_button("Download Filtered Results as CSV", to_csv_bytes(filtered), file_name=f"{company_name}_applicants.csv", mime="text/csv")

    # ---------- HOD Dashboard ----------
    def hod_dashboard(self):
        st.title("👨‍🏫 HOD Dashboard")
        st.info("Head of Department Dashboard - View department placement statistics")

    # ---------- Routing ----------
    def main(self):
        if not st.session_state.logged_in:
            self.login()
        else:
            with st.sidebar:
                st.title(f"Welcome, {st.session_state.current_user}")
                st.write(f"Role: {st.session_state.user_role}")
                if st.button("Logout"):
                    st.session_state.logged_in = False
                    st.session_state.current_user = None
                    st.session_state.user_role = None
                    st.session_state.resume_score = None
                    st.session_state.resume_results = None
                    st.rerun()

            role = st.session_state.user_role
            if role == 'TPO':
                self.tpo_dashboard()
            elif role == 'HOD':
                self.hod_dashboard()
            elif role == 'Student':
                self.student_dashboard()
            elif role == 'Company':
                self.company_dashboard()


# ---------- Run ----------
if __name__ == "__main__":
    app = PlacementPortal()
    app.main()