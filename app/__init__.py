from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_bcrypt import Bcrypt
from flask_login import LoginManager
from flask_migrate import Migrate
from flask_mail import Mail
from flask_wtf.csrf import CSRFProtect
from config import Config
import os

db = SQLAlchemy()
bcrypt = Bcrypt()
login_manager = LoginManager()
migrate = Migrate()
mail = Mail()
csrf = CSRFProtect()


@login_manager.user_loader
def load_user(user_id):
    from app.models.user import User
    return User.query.get(int(user_id))

def create_app(config_class=Config):
    app = Flask(__name__)
    app.config.from_object(config_class)
    
    # Initialize extensions
    db.init_app(app)
    bcrypt.init_app(app)
    login_manager.init_app(app)
    migrate.init_app(app, db)
    mail.init_app(app)
    csrf.init_app(app)
    
    # Custom error handlers
    @app.errorhandler(413)
    def request_entity_too_large(error):
        from flask import render_template
        return render_template('errors/413.html'), 413
    
    # Login manager configuration
    login_manager.login_view = 'auth.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    # Create upload folder if it doesn't exist
    os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
    
    # Register blueprints
    from app.routes import auth, main, jobs, portfolio, admin, employer, employer_auth, chatbot
    app.register_blueprint(auth.bp)
    app.register_blueprint(main.bp)
    app.register_blueprint(jobs.bp)
    app.register_blueprint(portfolio.bp)
    app.register_blueprint(admin.bp)
    app.register_blueprint(employer.bp)
    app.register_blueprint(employer_auth.bp)
    app.register_blueprint(chatbot.bp)
    
    # Create database tables and perform migrations
    with app.app_context():
        db.create_all()
        
        # Manual migration for industry and company_size
        import sqlite3
        try:
            # Resolve the database path correctly (handle instance folder)
            db_uri = app.config['SQLALCHEMY_DATABASE_URI']
            if db_uri.startswith('sqlite:///'):
                db_path = db_uri.replace('sqlite:///', '')
                if not os.path.isabs(db_path):
                    db_path = os.path.join(app.instance_path, db_path)
            else:
                db_path = db_uri
            
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()
            try:
                cursor.execute("ALTER TABLE users ADD COLUMN industry VARCHAR(100)")
            except: pass
            try:
                cursor.execute("ALTER TABLE users ADD COLUMN company_size VARCHAR(50)")
            except: pass
            
            # Populate sample data for employers if columns are empty
            cursor.execute("SELECT id, email FROM users WHERE is_employer = 1 AND (industry IS NULL OR company_size IS NULL)")
            empty_employers = cursor.fetchall()
            for emp_id, email in empty_employers:
                domain = email.split('@')[-1] if email and '@' in email else 'google.com'
                companies = {'google.com':('Technology', '1000+ employees'), 'amazon.com':('Retail', '1000+ employees'), 'microsoft.com':('Technology', '1000+ employees')}
                industry, size = companies.get(domain, ('Services', '11-50 employees'))
                cursor.execute("UPDATE users SET industry = ?, company_size = ? WHERE id = ?", (industry, size, emp_id))
            
            conn.commit()
            conn.close()
        except Exception as e:
            print(f"Migration error: {e}")
        
        # Create default admin user if not exists
        from app.models.user import User
        admin_user = User.query.filter_by(username='admin').first()
        if not admin_user:
            import secrets
            import string
            
            # Use environment variable or generate a random secure password
            env_admin_pass = os.environ.get('ADMIN_PASSWORD')
            if env_admin_pass:
                admin_pass = env_admin_pass
            else:
                alphabet = string.ascii_letters + string.digits
                admin_pass = ''.join(secrets.choice(alphabet) for i in range(12))
                print(f"\n{'='*60}\nSECURITY WARNING: Created admin user with random password: {admin_pass}\nPlease save this and set ADMIN_PASSWORD in your .env file!\n{'='*60}\n")
            
            admin = User(
                username='admin',
                email='admin@jobportal.com',
                full_name='Administrator',
                is_admin=True,
                password=admin_pass
            )
            db.session.add(admin)
            db.session.commit()

        # --- JOB SEEKER BULK DATA SEEDING (20 Users) ---
        seeker_count = User.query.filter_by(is_employer=False, is_admin=False).count()
        if seeker_count < 20:
            print("Purging old generic seekers and creating world-class talent pool...")
            # Purge old generic seekers first
            User.query.filter(User.username.like('seeker_%')).delete(synchronize_session=False)
            db.session.commit()
            
            import random
            seeker_profiles = [
                ("Aarav Sharma", "Software Engineering Manager", "Python, AWS, Go, Distributed Systems", "Bangalore, India", "B.Tech in Computer Science from IIT"),
                ("Priya Patel", "Senior Product Designer", "Figma, Adobe Creative Suite, UI/UX, Prototyping", "Mumbai, India", "M.Des from NID"),
                ("Aditya Reddy", "Lead Data Scientist", "Machine Learning, PyTorch, TensorFlow, BigQuery", "Hyderabad, India", "Ph.D. in Machine Learning from IIIT"),
                ("Ananya Iyer", "Senior Frontend Engineer", "React, TypeScript, Next.js, GraphQL, Webpack", "Remote", "M.Tech in Software Engineering"),
                ("Vikram Singh", "Cloud Infrastructure Architect", "AWS, Terraform, Kubernetes, Istio, Docker", "Pune, India", "B.E. in IT"),
                ("Ishani Gupta", "Director of Product Management", "Product Strategy, Agile, OKRs, Stakeholder Management", "Bangalore, India", "MBA from IIM"),
                ("Rohan Mehta", "Staff Backend Developer", "Java, Spring Boot, Microservices, Kafka, Redis", "London, UK", "M.S. in Computer Science"),
                ("Sanya Kapur", "Head of Growth Marketing", "SEO, Lifecycle Marketing, Google Analytics, B2B", "New York, NY", "B.A. in Marketing"),
                ("Kabir Roy", "Principal Mobile Engineer", "Swift, Kotlin, Flutter, Mobile CI/CD", "San Francisco, CA", "B.Tech from NIT"),
                ("Diya Malhotra", "Cybersecurity Lead", "Penetration Testing, OWASP, ISO 27001, SIEM", "Toronto, Canada", "Master's in Cybersecurity")
            ]
            
            for i in range(20):
                name, role, skills, loc, edu = seeker_profiles[i % len(seeker_profiles)]
                # Add variation if we loop past the first 10
                if i >= 10:
                    name = name.split()[0] + " " + ["Verma", "Das", "Rao", "Nair", "Pillai", "Joshi", "Sen"][i % 7]
                    role = role.replace("Senior ", "").replace("Lead ", "Senior ").replace("Director of ", "")
                
                username = f"pro_{i}_{name.lower().split()[0]}"
                email = f"{name.lower().replace(' ', '.')}@premium.com"
                
                if User.query.filter_by(email=email).first():
                    continue
                    
                new_seeker = User(
                    username=username,
                    email=email,
                    full_name=name,
                    is_employer=False,
                    location=loc,
                    experience_years=random.randint(4, 15),
                    skills=skills,
                    education=edu,
                    phone=f"+91 {random.randint(70, 99)}{random.randint(10000000, 99999999)}",
                    bio=f"World-class {role} driving impact at scale. Specializing in {skills.split(',')[0]} and systems architecture. Proven track record of 10x ROI."
                )
                new_seeker.password = "password123"
                db.session.add(new_seeker)
            
            db.session.commit()
            print("Talent pool seeding completed!")

        # --- BULK COMPANY DATA SEEDING (Premium Tech Data) ---
        user_count = User.query.filter_by(is_employer=True).count()
        # Checking for our new premium company format to avoid re-seeding if done
        has_premium = User.query.filter_by(username='google').first()

        if not has_premium or user_count < 10:
            print("Purging old generic companies and creating global enterprise ecosystem...")
            from app.models.job import Job, JobCategory
            
            # Clean generic
            User.query.filter(User.username.like('emp_%')).delete(synchronize_session=False)
            db.session.commit()
            
            # Ensure categories exist
            cats = ['Engineering', 'Product & Design', 'Data & AI', 'Operations', 'Marketing']
            for cname in cats:
                if not JobCategory.query.filter_by(name=cname).first():
                    db.session.add(JobCategory(name=cname))
            db.session.commit()
            
            premium_companies = [
                ("Google", "Technology", "10000+ employees", "Mountain View, CA", "google@premium.com", "Organizing the world's information and making it universally accessible and useful."),
                ("Microsoft", "Technology", "10000+ employees", "Redmond, WA", "microsoft@premium.com", "Empowering every person and every organization on the planet to achieve more."),
                ("Tesla", "Automotive & Energy", "10000+ employees", "Austin, TX", "tesla@premium.com", "Accelerating the world's transition to sustainable energy."),
                ("Airbnb", "Hospitality", "5000+ employees", "San Francisco, CA", "airbnb@premium.com", "Create a world where anyone can belong anywhere."),
                ("Netflix", "Entertainment", "10000+ employees", "Los Gatos, CA", "netflix@premium.com", "Entertaining the world. Whatever your taste, and no matter where you live."),
                ("Spotify", "Entertainment", "5000+ employees", "Stockholm, Sweden", "spotify@premium.com", "Unlocking the potential of human creativity."),
                ("Stripe", "Fintech", "5000+ employees", "San Francisco, CA", "stripe@premium.com", "Building the economic infrastructure for the internet."),
                ("SpaceX", "Aerospace", "10000+ employees", "Hawthorne, CA", "spacex@premium.com", "Making humanity multiplanetary."),
                ("NVIDIA", "Technology", "10000+ employees", "Santa Clara, CA", "nvidia@premium.com", "Pioneering accelerated computing to tackle challenges that otherwise can’t be solved."),
                ("Apple", "Technology", "10000+ employees", "Cupertino, CA", "apple@premium.com", "Bringing the best user experience to its customers through innovative hardware, software, and services.")
            ]
            
            import random
            for cname, ind, size, loc, email, bio in premium_companies:
                username = cname.lower()
                emp = User.query.filter_by(username=username).first()
                if not emp:
                    emp = User(
                        username=username,
                        email=email,
                        full_name=cname,
                        is_employer=True,
                        industry=ind,
                        company_size=size,
                        location=loc,
                        bio=bio
                    )
                    emp.password = "password123"
                    db.session.add(emp)
                    db.session.commit()
                
                # Add 3 premium jobs for each
                if len(emp.posted_jobs) == 0:
                    jobs = [
                        (f"Senior Software Engineer", "Python, React, System Design", 1, 3500000, 5000000),
                        (f"Staff Data Scientist", "Machine Learning, Python, SQL", 3, 4000000, 6500000),
                        (f"Product Manager", "Strategy, Leadership, Analytics", 2, 2800000, 4200000)
                    ]
                    for j_title, req_skills, cat_id, min_sal, max_sal in jobs:
                        new_job = Job(
                            title=j_title,
                            company=cname,
                            location=loc if random.random() > 0.3 else "Remote",
                            job_type=random.choice(['Full-time', 'Full-time', 'Contract']),
                            description=f"Join {cname}'s world-class team. {bio} We are looking for top-tier talent to drive impact globally. Comprehensive benefits included.",
                            required_skills=req_skills,
                            experience_min=random.randint(3, 5),
                            experience_max=random.randint(8, 12),
                            salary_min=min_sal,
                            salary_max=max_sal,
                            salary_currency='INR',
                            posted_by=emp.id,
                            category_id=cat_id,
                            is_active=True
                        )
                        db.session.add(new_job)
                    db.session.commit()
            
            print("Premium Global Enterprise seeding completed!")

        print("Data Ecosystem Validation Protocol Complete.")
    
    return app