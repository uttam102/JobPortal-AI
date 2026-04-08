from flask import Blueprint, render_template, request, jsonify, flash, redirect, url_for
from flask_login import login_required, current_user, login_url
from app import db
from app.models.job import Job, JobCategory, JobApplication, SavedJob
from datetime import datetime
from app.ml_models.recommender import JobRecommender

bp = Blueprint('jobs', __name__, url_prefix='/jobs')
recommender = JobRecommender()

@bp.route('/saved')
@login_required
def saved_jobs():
    """View all saved jobs"""
    page = request.args.get('page', 1, type=int)
    
    saved = SavedJob.query.filter_by(user_id=current_user.id)\
        .order_by(SavedJob.saved_at.desc())\
        .paginate(page=page, per_page=10)
    
    return render_template('dashboard/saved_jobs.html', saved_jobs=saved)

@bp.route('/browse')
def browse_jobs():
    page = request.args.get('page', 1, type=int)
    search = request.args.get('search', '')
    location = request.args.get('location', '')
    job_type = request.args.get('job_type', '')
    category = request.args.get('category', '')

    query = Job.query.filter_by(is_active=True)

    if search:
        query = query.filter(Job.title.contains(search) | Job.company.contains(search) | Job.required_skills.contains(search))
    if location:
        query = query.filter(Job.location.contains(location))
    if job_type:
        query = query.filter_by(job_type=job_type)
    if category:
        query = query.filter_by(category_id=category)

    jobs = query.order_by(Job.created_at.desc()).paginate(page=page, per_page=10)
    categories = JobCategory.query.all()

    # Pass user skills + already-applied IDs + top recommended jobs
    user_skills = []
    applied_job_ids = []
    recommended_jobs = []
    
    if current_user.is_authenticated and not current_user.is_employer:
        user_skills = current_user.get_skills_list()
        applied_job_ids = [
            a.job_id for a in JobApplication.query.filter_by(user_id=current_user.id).all()
        ]
        
        # Fetch ML-powered Hybrid Recommendations
        if user_skills:
            try:
                # Always ensure DB is fresh
                recommender.prepare_job_data() 
                ml_recs = recommender.get_hybrid_recommendations(current_user.id, n_recommendations=4)
                
                # Debug logging
                print(f"[DEBUG] ML Recs for {current_user.username}: Found {len(ml_recs)} matches")
                if not ml_recs:
                    print(f"[DEBUG] No recommendations found for user skills: {user_skills}")
                
                for rec in ml_recs:
                    job_obj = rec['job']
                    pct = int(rec['score'])
                    # Fetching precise matched skills via gap analysis
                    gap = recommender.get_skill_gap_analysis(current_user.id, job_obj.id)
                    matched_skills = gap['matching_skills'] if gap else []
                    
                    recommended_jobs.append({
                        'job': job_obj, 
                        'match_pct': min(100, pct), 
                        'matched_skills': matched_skills
                    })
            except Exception as e:
                print(f"ML Engine Error: {e}")
                import traceback
                traceback.print_exc()

    return render_template('jobs/browse_jobs.html',
                           jobs=jobs,
                           categories=categories,
                           user_skills=user_skills,
                           applied_job_ids=applied_job_ids,
                           recommended_jobs=recommended_jobs)

@bp.route('/<int:job_id>')
def job_detail(job_id):
    job = Job.query.get_or_404(job_id)
    
    # Increment view count
    job.views_count += 1
    db.session.commit()
    
    # Check if user has saved/applied
    is_saved = False
    has_applied = False
    
    if current_user.is_authenticated:
        is_saved = SavedJob.query.filter_by(user_id=current_user.id, job_id=job_id).first() is not None
        has_applied = JobApplication.query.filter_by(user_id=current_user.id, job_id=job_id).first() is not None
    
    # Similar jobs based on ML
    similar_jobs = []
    try:
        recommender.prepare_job_data()
        similar_jobs = recommender.get_similar_jobs(job.id, n_similar=3)
    except Exception as e:
        print(f"Similar Jobs ML Error: {e}")
        similar_jobs = Job.query.filter(Job.category_id == job.category_id, Job.id != job.id, Job.is_active == True).limit(3).all()
        
    # Compute Skill Gap Analysis
    gap_analysis = None
    if current_user.is_authenticated and not current_user.is_employer:
        try:
            gap_analysis = recommender.get_skill_gap_analysis(current_user.id, job.id)
        except Exception as e:
            print(f"ML Gap Analysis Error: {e}")
            
    return render_template('jobs/job_detail.html',
                         job=job,
                         user_skills=current_user.get_skills_list() if current_user.is_authenticated and not current_user.is_employer else [],
                         is_saved=is_saved,
                         has_applied=has_applied,
                         similar_jobs=similar_jobs,
                         gap_analysis=gap_analysis)

@bp.route('/<int:job_id>/apply', methods=['POST'])
def apply_job(job_id):
    """Apply for a job. Redirects to login if not authenticated."""
    # If not logged in, redirect to login with next URL
    if not current_user.is_authenticated:
        flash('Please login to apply for jobs!', 'warning')
        return redirect(url_for('auth.login', next=url_for('jobs.job_detail', job_id=job_id)))
    
    if current_user.is_employer:
        flash('Employers cannot apply for jobs.', 'danger')
        return redirect(url_for('jobs.job_detail', job_id=job_id))

    job = Job.query.get_or_404(job_id)
    
    # Check if already applied
    existing = JobApplication.query.filter_by(
        user_id=current_user.id, 
        job_id=job_id
    ).first()
    
    if existing:
        if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
            return jsonify({'success': False, 'message': 'You have already applied for this job!'})
        flash('You have already applied for this job!', 'warning')
        return redirect(url_for('jobs.job_detail', job_id=job_id))
    
    cover_letter = request.form.get('cover_letter', '')
    
    application = JobApplication(
        user_id=current_user.id,
        job_id=job_id,
        cover_letter=cover_letter,
        resume=current_user.resume  # Auto-attach user's uploaded resume
    )
    
    db.session.add(application)
    
    # Increment applications count
    job.applications_count = (job.applications_count or 0) + 1
    
    db.session.commit()
    
    # AJAX response for dashboard quick-apply
    if request.headers.get('X-Requested-With') == 'XMLHttpRequest':
        return jsonify({
            'success': True,
            'message': f'Successfully applied for {job.title} at {job.company}!'
        })
    
    flash(f'Application submitted for {job.title}!', 'success')
    return redirect(url_for('jobs.job_detail', job_id=job_id))


@bp.route('/<int:job_id>/quick-apply', methods=['POST'])
def quick_apply(job_id):
    """Quick one-click apply from dashboard (AJAX). Returns JSON."""
    if not current_user.is_authenticated:
        return jsonify({
            'success': False,
            'requires_login': True,
            'login_url': url_for('auth.login', next=url_for('jobs.job_detail', job_id=job_id))
        })
    
    if current_user.is_employer:
        return jsonify({'success': False, 'message': 'Employers cannot apply for jobs.'})
    
    job = Job.query.get_or_404(job_id)
    
    # Already applied?
    existing = JobApplication.query.filter_by(
        user_id=current_user.id,
        job_id=job_id
    ).first()
    
    if existing:
        return jsonify({'success': False, 'already_applied': True, 'message': 'Already applied!'})
    
    application = JobApplication(
        user_id=current_user.id,
        job_id=job_id,
        resume=current_user.resume  # Auto-attach resume from profile
    )
    db.session.add(application)
    job.applications_count = (job.applications_count or 0) + 1
    db.session.commit()
    
    return jsonify({
        'success': True,
        'message': f'✅ Applied for "{job.title}" at {job.company}!'
    })


@bp.route('/<int:job_id>/save', methods=['POST'])
@login_required
def save_job(job_id):
    job = Job.query.get_or_404(job_id)
    
    saved = SavedJob.query.filter_by(
        user_id=current_user.id, 
        job_id=job_id
    ).first()
    
    if saved:
        db.session.delete(saved)
        db.session.commit()
        return jsonify({'saved': False, 'message': 'Job removed from saved'})
    else:
        saved_job = SavedJob(
            user_id=current_user.id,
            job_id=job_id
        )
        db.session.add(saved_job)
        db.session.commit()
        return jsonify({'saved': True, 'message': 'Job saved successfully'})
