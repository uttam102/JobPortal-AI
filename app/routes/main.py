from flask import Blueprint, render_template
from flask_login import login_required, current_user
from app.models.job import Job, JobCategory, JobApplication, SavedJob
from app.models.user import User
from app.ml_models.recommender import JobRecommender

bp = Blueprint('main', __name__)

@bp.route('/')
def index():
    # Get recently posted jobs (last 30 days)
    recent_jobs = Job.query.filter_by(is_active=True).order_by(Job.created_at.desc()).limit(6).all()
    job_categories = JobCategory.query.limit(8).all()
    
    # Get live statistics from database
    total_active_jobs = Job.query.filter_by(is_active=True).count()
    total_companies = User.query.filter_by(is_employer=True).count()
    total_job_seekers = User.query.filter_by(is_employer=False, is_admin=False).count()
    
    # Match Rate calculation: Percentage of applications that are NOT pending
    total_applications = JobApplication.query.count()
    processed_applications = JobApplication.query.filter(JobApplication.status.in_(['accepted', 'reviewed', 'rejected'])).count()
    success_rate = round((processed_applications / total_applications * 100), 1) if total_applications > 0 else 0
    
    # Format numbers for display
    def format_stat(number):
        if number >= 1000:
            return f"{number // 1000}K+"
        elif number >= 100:
            return f"{number}+"
        else:
            return str(number)
    
    # Homepage skill-matched jobs for logged-in job seekers
    home_matched_jobs = []
    home_applied_ids = []
    if current_user.is_authenticated and not current_user.is_employer and current_user.skills:
        user_skill_list = current_user.get_skills_list()
        home_applied_ids = [a.job_id for a in JobApplication.query.filter_by(user_id=current_user.id).all()]
        
        # Find jobs with overlapping skills
        all_jobs = Job.query.filter_by(is_active=True).limit(50).all()
        for job in all_jobs:
            job_skills = job.get_required_skills_list()
            if not job_skills:
                continue
            matched = [s for s in job_skills if any(s.lower() == u.lower() for u in user_skill_list)]
            if matched:
                pct = int(len(matched) / len(job_skills) * 100)
                home_matched_jobs.append({'job': job, 'match_pct': pct, 'matched_skills': matched})
        
        # Sort by match percentage descending, take top 6
        home_matched_jobs.sort(key=lambda x: x['match_pct'], reverse=True)
        home_matched_jobs = home_matched_jobs[:6]

    return render_template('index.html',
                         featured_jobs=recent_jobs,
                         job_categories=job_categories,
                         total_active_jobs=total_active_jobs,
                         total_companies=total_companies,
                         total_job_seekers=total_job_seekers,
                         success_rate=success_rate if success_rate > 0 else 'N/A',
                         home_matched_jobs=home_matched_jobs,
                         home_applied_ids=home_applied_ids)

@bp.route('/dashboard')
@login_required
def dashboard():
    if current_user.is_employer:
        # Redirect to the premium employer dashboard
        return redirect(url_for('employer.dashboard'))
    else:
        # Job seeker dashboard
        saved_jobs = SavedJob.query.filter_by(user_id=current_user.id).order_by(SavedJob.saved_at.desc()).limit(5).all()
        # Fetch all applications for stats accuracy, recent 10 for display
        applications = JobApplication.query.filter_by(user_id=current_user.id).order_by(JobApplication.applied_at.desc()).limit(10).all()
        
        # Get Hybrid AI Recommendations via optimized engine
        recommender = JobRecommender()
        # Ensure data is fresh
        recommender.prepare_job_data()
        recommendations = recommender.get_hybrid_recommendations(current_user.id, n_recommendations=6)
        
        return render_template('dashboard/user_dashboard.html',
                             saved_jobs=saved_jobs,
                             applications=applications,
                             recommendations=recommendations)

@bp.route('/about')
def about():
    return render_template('about.html')

@bp.route('/contact')
def contact():
    return render_template('contact.html')

@bp.route('/interview-prep')
@login_required
def interview_prep():
    """AI-powered interview preparation page."""
    return render_template('interview_prep.html')