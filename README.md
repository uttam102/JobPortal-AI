# Job Recommender System (Python-ADBMS Project)

An AI-powered job recommendation platform connecting job seekers with employers using advanced machine learning algorithms. This project integrates database management (ADBMS) with intelligent recommendation engines.

---

## 🚀 Project Overview

The **Job Recommender System** is a sophisticated, AI-powered platform designed to bridge the gap between job seekers and employers. By leveraging machine learning algorithms, the system provides personalized job recommendations, skill gap analysis, and an interactive chatbot assistant to streamline the hiring process.

![Homepage](img/localhost_5000_.png)

---

## 📸 User Interface Gallery

### Job Seeker Experience

| Registration | Login | Job Browsing |
| :---: | :---: | :---: |
| ![Register](img/localhost_5000_auth_register.png) | ![Login](img/localhost_5000_auth_login.png) | ![Search](img/localhost_5000_jobs_browse_search=.png) |

| User Profile | Interview Preparation |
| :---: | :---: |
| ![Profile](img/localhost_5000_auth_profile.png) | ![Interview Prep](img/localhost_5000_interview-prep.png) |

### Employer Dashboard

| Dashboard Overview | Job Management |
| :---: | :---: |
| ![Employer Dash](img/localhost_5000_employer_dashboard.png) | ![Manage Jobs](img/localhost_5000_employer_jobs.png) |

### Admin Control Panel

| Admin Dashboard | User Management | Job Moderation |
| :---: | :---: | :---: |
| ![Admin Dash](img/localhost_5000_admin_.png) | ![Users](img/localhost_5000_admin_users.png) | ![Jobs](img/localhost_5000_admin_jobs.png) |

---

## 🏗️ System Architecture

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

## 📊 Database Schema (ADBMS)

The system utilizes **Flask-SQLAlchemy** for ORM, managing several interconnected entities to provide a robust data management layer.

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
        string role
        float experience_years
        text skills
    }
```

---

## 🧠 AI & Machine Learning Integration

The core of the project involves two major intelligent components:

### A. ML Recommender Engine

Uses **Content-Based Filtering** and **Hybrid Logic**:
1. **Vectorization**: Uses `TfidfVectorizer` to convert job descriptions and user profiles into mathematical vectors.
2. **Similarity Analysis**: Calculates `cosine_similarity` between user skills/experience and active listings.
3. **Hybrid Scoring**:
    - **Content Score (70%)**: Based on skill match.
    - **Experience Score (30%)**: Based on years of experience.

### B. Intelligent AI Chatbot

A rule-based AI with natural language understanding (NLU) capabilities:
- **Interactive Search**: 4-step wizard to find jobs by role, skills, and location.
- **Skill Gap Analysis**: Suggests missing skills based on job requirements.
- **Career Growth**: Provides tips for resumes and interview preparation.

---

## ✅ Key Features (Checklist)

| Feature Category | Features Included |
| :--- | :--- |
| **Authentication** | Dual-role Login (Employer/JobSeeker), Password Reset, Session persistence |
| **Search/Filter** | Multi-criteria search (Location, Salary, Skills), Pagination |
| **Social Tools** | Saved Jobs, Application tracking, Portfolio/Project builder |
| **AI Powered** | Hybrid Recommendations, Skill Gap Analysis, Interactive Chatbot |
| **Admin Control** | Full Moderation Dashboard, User/Job management, Analytics |
| **Security** | Bcrypt hashing, CSRF protection, SQL Injection prevention |

---

## 🛠️ Quick Start

### 1. Installation

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# Windows:
.\venv\Scripts\activate
# Linux/Mac:
source venv/bin/activate

# Install dependencies
pip install -r requirements.txt
```

---

## 💻 Technology Stack

- **Backend**: Python (Flask), SQLAlchemy, SQLite
- **Frontend**: Bootstrap 5 (Premium CSS), JavaScript, Jinja2
- **Machine Learning**: Scikit-learn, Pandas, NumPy, NLTK
- **ADBMS**: Relation Data modeling, ORM indexing

---

## 👥 Support & Development

- **Developer**: Uttam Kalsariya
- - 📧 Email: [uttamkalsariya2@gmail.com](mailto:uttamkalsariya2@gmail.com)
- 🐙 GitHub: [@uttam-kalsariya](https://github.com/uttam-kalsariya)
- 💼 LinkedIn: [Uttam Kalsariya](https://www.linkedin.com/in/uttam-kalsariya/)
- **Version**: 1.0.0
- **Last Updated**: April 2026

---

*Developed for Python-ADBMS Project*
