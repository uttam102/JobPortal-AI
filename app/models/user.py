import os
from app import db, bcrypt
from flask_login import UserMixin
from datetime import datetime
import jwt
from time import time
from config import Config

class User(UserMixin, db.Model):
    __tablename__ = 'users'
    
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(80), unique=True, nullable=False)
    email = db.Column(db.String(120), unique=True, nullable=False)
    password_hash = db.Column(db.String(128))
    full_name = db.Column(db.String(100))
    profile_pic = db.Column(db.String(200), default='default-avatar.png')
    resume = db.Column(db.String(200))  # Resume file path
    phone = db.Column(db.String(20))
    bio = db.Column(db.Text)
    location = db.Column(db.String(100))
    website = db.Column(db.String(200))
    github = db.Column(db.String(200))
    linkedin = db.Column(db.String(200))
    twitter = db.Column(db.String(200))
    is_employer = db.Column(db.Boolean, default=False)
    is_admin = db.Column(db.Boolean, default=False)
    is_active = db.Column(db.Boolean, default=True)
    
    @property
    def portfolio(self):
        """Get the user's primary portfolio"""
        return self.portfolios[0] if self.portfolios else None

    @property
    def experience_years(self):
        """Calculate total experience years from portfolio work history"""
        p = self.portfolio
        if not p or not p.experiences:
            return 0.0
        
        total_days = 0
        for exp in p.experiences:
            start = exp.start_date
            end = exp.end_date or datetime.utcnow().date()
            if start:
                total_days += (end - start).days
        
        return round(total_days / 365.25, 1)

    @property
    def education(self):
        """Get flattened education string for compatibility"""
        p = self.portfolio
        if not p or not p.education:
            return ""
        return "\n".join([f"{e.degree} in {e.field_of_study} from {e.institution}" for e in p.education])

    @property
    def skills(self):
        """Get comma-separated skills from portfolio for compatibility"""
        p = self.portfolio
        if not p or not p.skills:
            return ""
        return ", ".join([s.skill_name for s in p.skills])

    industry = db.Column(db.String(100))  # For employers
    company_size = db.Column(db.String(50))  # For employers
    created_at = db.Column(db.DateTime, default=datetime.utcnow)
    updated_at = db.Column(db.DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    portfolios = db.relationship('Portfolio', backref='user', lazy=True, cascade='all, delete-orphan')
    job_applications = db.relationship('JobApplication', backref='applicant', lazy=True, cascade='all, delete-orphan')
    saved_jobs = db.relationship('SavedJob', backref='user', lazy=True, cascade='all, delete-orphan')
    posted_jobs = db.relationship('Job', backref='poster', lazy=True, cascade='all, delete-orphan')
    
    @property
    def password(self):
        raise AttributeError('password is not readable')
    
    @password.setter
    def password(self, password):
        self.password_hash = bcrypt.generate_password_hash(password).decode('utf-8')
    
    def verify_password(self, password):
        return bcrypt.check_password_hash(self.password_hash, password)
    
    def get_reset_token(self, expires_in=3600):
        return jwt.encode(
            {'reset_password': self.id, 'exp': time() + expires_in},
            Config.SECRET_KEY, algorithm='HS256'
        )
    
    @staticmethod
    def verify_reset_token(token):
        try:
            id = jwt.decode(token, Config.SECRET_KEY, algorithms=['HS256'])['reset_password']
            return User.query.get(id)
        except:
            return None
    
    def get_skills_list(self):
        if self.skills:
            # Handle multiple separators: comma, semicolon
            import re
            skills = re.split(r'[,;]+', self.skills)
            return [skill.strip() for skill in skills if skill.strip()]
        return []
    
    def __repr__(self):
        return f'<User {self.username}>'

# Events for file cleanup
from sqlalchemy import event

@event.listens_for(User, 'after_delete')
def receive_after_delete(mapper, connection, target):
    """Delete files (profile pic, resume) after user is deleted"""
    # Use config for upload folder if available, or fallback to default path
    from config import Config
    upload_path = getattr(Config, 'UPLOAD_FOLDER', os.path.join(os.getcwd(), 'app', 'static', 'uploads'))
    
    # Delete profile picture if it's not the default
    if target.profile_pic and target.profile_pic not in ['default-avatar.png', 'default.png', '']:
        file_path = os.path.join(upload_path, target.profile_pic)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception as e:
                print(f"Error deleting profile pic {file_path}: {e}")
                
    # Delete resume
    if target.resume:
        file_path = os.path.join(upload_path, target.resume)
        if os.path.exists(file_path):
            try:
                os.remove(file_path)
            except Exception as e:
                print(f"Error deleting resume {file_path}: {e}")