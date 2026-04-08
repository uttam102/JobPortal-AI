# Job Recommender System: Detailed Project Report

## 1. Project Overview
The **Job Recommender System** is a sophisticated, AI-powered platform designed to bridge the gap between job seekers and employers. By leveraging machine learning algorithms, the system provides personalized job recommendations, skill gap analysis, and an interactive chatbot assistant to streamline the hiring process.

---

## 2. System Architecture
The application follows a modern **MVC (Model-View-Controller)** pattern implemented using the Flask framework.

```mermaid
graph TD
    User((User/Browser))
    subgraph "Frontend (UI/UX)"
        Bootstrap["Bootstrap 5 / HTML / JS"]
    end
    subgraph "Backend (Flask)"
        Auth["Auth & User Management"]
        JobRouter["Job Management"]
        ML_Rec["ML Recommender Engine"]
        Chatbot["AI Chatbot Controller"]
        PortfolioMan["Portfolio Manager"]
    end
    subgraph "Data Layer"
        DB[(SQLite / SQLAlchemy)]
        Filesystem["Resume/Images Uploads"]
    end

    User <--> Bootstrap
    Bootstrap <--> Auth
    Bootstrap <--> JobRouter
    Bootstrap <--> Chatbot
    Bootstrap <--> PortfolioMan
    
    Auth <--> DB
    JobRouter <--> DB
    PortfolioMan <--> DB
    ML_Rec <--> DB
    Chatbot <--> DB
    Chatbot <--> ML_Rec
    
    Auth --> Filesystem
```

---

## 3. Database Schema (Entities & Relationships)
The system utilizes **Flask-SQLAlchemy** for ORM, managing several interconnected entities.

```mermaid
erDiagram
    USERS ||--o{ JOBS : "posts"
    USERS ||--o{ JOB_APPLICATIONS : "applies"
    USERS ||--o{ SAVED_JOBS : "bookmarks"
    USERS ||--|| PORTFOLIOS : "creates"
    
    JOBS ||--o{ JOB_APPLICATIONS : "receives"
    JOBS ||--o{ SAVED_JOBS : "stored_in"
    JOBS }o--|| JOB_CATEGORIES : "belongs_to"
    
    PORTFOLIOS ||--o{ WORK_EXPERIENCES : "contains"
    PORTFOLIOS ||--o{ PROJECTS : "showcases"
    PORTFOLIOS ||--o{ PORTFOLIO_SKILLS : "lists"
    
    USERS {
        int id PK
        string username
        string email
        string password_hash
        string full_name
        string role "Employer/JobSeeker"
        float experience_years
        text skills
    }
    
    JOBS {
        int id PK
        string title
        string company
        text description
        string location
        int salary_min
        int salary_max
        text required_skills
        int posted_by FK
    }

    JOB_APPLICATIONS {
        int id PK
        int user_id FK
        int job_id FK
        string status "Pending/Accepted/..."
        text cover_letter
    }
```

---

## 4. Frontend Implementation
The frontend is designed for a premium user experience using **Bootstrap 5** and custom CSS.

### Key Features:
- **Responsive Design**: Fully functional on Mobile, Tablet, and Desktop.
- **Dynamic Dashboards**:
    - **Job Seeker**: Personalized recommendations, application tracking, saved jobs.
    - **Employer**: Job posting management, applicant viewing, analytics.
    - **Admin**: Full platform moderation, user/job statistics, activity tracking.
- **Interactive UI**:
    - Animated chatbot interface.
    - Visual skill gap charts.
    - Portfolio builder with real-time updates.

---

## 5. Backend Logic & API
Built with **Python Flask**, the backend ensures security, efficiency, and scalability.

### Core Modules:
- **Authentication**: Uses `Flask-Bcrypt` for secure password hashing and `Flask-Login` for session management. Handles dual user roles (Employer vs. Job Seeker).
- **Job Engine**: Handles complex filtering (Location, Salary, Type, Skills) and pagination.
- **Portfolio Manager**: Allows users to build dynamic profiles including projects, certifications, and work history.
- **Admin Panel**: A restricted-access area for staff to monitor platform health and manage content.

---

## 6. AI & Machine Learning Integration
The "AI" in the project is implemented through two main components:

### A. ML Recommender Engine (`recommender.py`)
Uses **Content-Based Filtering** and **Hybrid Logic**:
1.  **Vectorization**: Uses `TfidfVectorizer` (scikit-learn) to convert job descriptions and user profiles into mathematical vectors.
2.  **Similarity Analysis**: Calculates `cosine_similarity` between the user's skills/experience and active job listings.
3.  **Scoring**:
    - **Content Score**: 70% (Skill match).
    - **Experience Score**: 30% (Match based on years of experience).
    - **Recency Boost**: Extra points for newly posted jobs.

```mermaid
sequenceDiagram
    participant U as User Profile
    participant J as Job Database
    participant R as Recommender Engine
    
    U->>R: Fetches Skills/Experience
    J->>R: Fetches Active Jobs
    R->>R: Text Normalization (TF-IDF)
    R->>R: Cosine Similarity Calculation
    R->>R: Apply Experience Weighting
    R->>U: Return Sorted Matches (%)
```

### B. Intelligent AI Chatbot (`chatbot.py`)
A rule-based AI with natural language understanding (NLU) capabilities:
- **Interactive Search**: A 4-step wizard to find jobs by role, skills, location, and salary.
- **Skill Gap Analysis**: Compares user skills with job requirements and suggests missing skills.
- **Career Growth**: Provides templates/tips for resumes, interviews, and salary negotiation.

---

## 7. Project Features (Checklist)
| Feature Category | Features Included |
| :--- | :--- |
| **Authentication** | Dual-role Login, Password Reset (JWT), Session persistence |
| **Search/Filter** | Multi-criteria search, Pagination, Location-based sorting |
| **Social** | Saved Jobs, Application status tracking, Portfolio sharing |
| **AI Tools** | Hybrid Recommendation, Skill Gap Analysis, Interactive Chatbot |
| **Admin** | Moderation Dashboard, User/Job management, Platform Analytics |
| **Security** | Hashed passwords, CSRF protection, SQL Injection prevention, File validation |

---

## 8. How It Works (Workflow)
1. **Registration**: User signs up as either a Job Seeker or Employer.
2. **Profile Building**: Job Seekers create a Portfolio; Employers set up Company details.
3. **AI Discovery**: The system automatically suggests jobs to seekers based on their skills.
4. **Interactive Help**: Users can talk to the Chatbot to find specific jobs or get interview tips.
5. **Application**: Seekers apply for jobs; Employers receive notifications and review candidates.
6. **Moderation**: Admin monitors the platform to ensure high-quality job postings.

---

## 9. Bug Fixes & Optimization
During the audit, the following improvements were implemented:
- **Robust Numeric Handling**: Fixed potential crashes when entering non-numeric values for salary and experience years.
- **Safe String Formatting**: Optimized the chatbot's salary display to handle missing values (`NoneType`) gracefully.
- **Admin Validation**: Ensured default admin creation occurs safely in the application context.

---

## 10. Future Roadmap
- **Email Notifications**: Real-time alerts for application status changes.
- **Resume Parsing**: Automatic skill extraction from uploaded PDF resumes using NLP.
- **Video Portfolios**: Support for short video introductions for candidates.
- **Interview Scheduling**: Integrated calendar for employer-candidate synchronization.
