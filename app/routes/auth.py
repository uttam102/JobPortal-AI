from flask import Blueprint, render_template, redirect, url_for, flash, request, current_app
from flask_login import login_user, logout_user, current_user, login_required
from app import db, bcrypt
from app.models.user import User
from app.models.portfolio import Portfolio
from urllib.parse import urlparse
from werkzeug.utils import secure_filename
import os

bp = Blueprint('auth', __name__, url_prefix='/auth')

@bp.route('/register', methods=['GET', 'POST'])
def register():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        username = request.form.get('username')
        email = request.form.get('email')
        password = request.form.get('password')
        confirm_password = request.form.get('confirm_password')
        full_name = request.form.get('full_name')
        
        # Validation
        if not username or len(username) < 3:
            flash('Username must be at least 3 characters long!', 'danger')
            return redirect(url_for('auth.register'))
            
        import re
        email_regex = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
        if not email or not re.match(email_regex, email):
            flash('Please enter a valid email address!', 'danger')
            return redirect(url_for('auth.register'))
            
        if not password or len(password) < 8:
            flash('Password must be at least 8 characters long!', 'danger')
            return redirect(url_for('auth.register'))
            
        if password != confirm_password:
            flash('Passwords do not match!', 'danger')
            return redirect(url_for('auth.register'))
        
        # Check if user exists
        user_exists = User.query.filter(
            (User.username == username) | (User.email == email)
        ).first()
        
        if user_exists:
            if user_exists.email == email:
                flash('Email already registered!', 'danger')
            else:
                flash('Username already taken!', 'danger')
            return redirect(url_for('auth.register'))
        
        # Create new user
        user = User(
            username=username,
            email=email,
            full_name=full_name,
            password=password
        )
        
        db.session.add(user)
        db.session.commit()
        
        # Create portfolio for user
        portfolio = Portfolio(
            user_id=user.id,
            title=f"{full_name}'s Portfolio"
        )
        db.session.add(portfolio)
        db.session.commit()
        
        flash('Registration successful! Please login.', 'success')
        return redirect(url_for('auth.login'))
    
    return render_template('auth/register.html')

@bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('main.dashboard'))
    
    if request.method == 'POST':
        email = request.form.get('email')
        password = request.form.get('password')
        remember = True if request.form.get('remember') else False
        
        user = User.query.filter_by(email=email).first()
        
        if user and user.verify_password(password):
            if not user.is_active:
                flash('Your account has been deactivated. Contact admin.', 'danger')
                return redirect(url_for('auth.login'))
            
            login_user(user, remember=remember)
            next_page = request.args.get('next')
            
            if not next_page or urlparse(next_page).netloc != '':
                next_page = url_for('main.dashboard')
            
            flash(f'Welcome back, {user.full_name}!', 'success')
            return redirect(next_page)
        else:
            flash('Invalid email or password!', 'danger')
    
    return render_template('auth/login.html')

@bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out.', 'info')
    return redirect(url_for('main.index'))

def allowed_file(filename, allowed_extensions):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in allowed_extensions

@bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    if request.method == 'POST':
        # Update basic info
        current_user.full_name = request.form.get('full_name')
        current_user.phone = request.form.get('phone')
        current_user.bio = request.form.get('bio')
        current_user.location = request.form.get('location')
        current_user.website = request.form.get('website')
        current_user.github = request.form.get('github')
        current_user.linkedin = request.form.get('linkedin')
        current_user.twitter = request.form.get('twitter')
        
        # Update Portfolio fields
        p = current_user.portfolio
        if not p:
            from app.models.portfolio import Portfolio
            p = Portfolio(user_id=current_user.id, title=f"{current_user.full_name or current_user.username}'s Portfolio")
            db.session.add(p)
            db.session.commit()

        # Update Skills in Portfolio
        new_skills = [s.strip() for s in request.form.get('skills', '').split(',') if s.strip()]
        if new_skills:
            from app.models.portfolio import PortfolioSkill
            # Clear old skills for this portfolio
            PortfolioSkill.query.filter_by(portfolio_id=p.id).delete()
            # Add new ones
            for s_name in new_skills:
                skill = PortfolioSkill(portfolio_id=p.id, skill_name=s_name)
                db.session.add(skill)
        
        current_user.industry = request.form.get('industry')
        current_user.company_size = request.form.get('company_size')
        # experience_years and education are now derived properties, so we don't set them directly here.
        # They should be managed via the detailed Portfolio editor.
        

        # --- BUG FIX: Safe profile picture upload ---
        # Save new file FIRST, then delete old one. If save fails, old pic stays safe.
        if 'profile_pic' in request.files:
            file = request.files['profile_pic']
            if file and file.filename != '' and allowed_file(file.filename, {'png', 'jpg', 'jpeg', 'gif'}):
                try:
                    old_pic = current_user.profile_pic  # Remember old pic BEFORE any change
                    new_filename = secure_filename(f"profile_{current_user.id}_{file.filename}")
                    new_file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], new_filename)
                    
                    # Step 1: Save the NEW file FIRST
                    file.save(new_file_path)
                    
                    # Step 2: Update DB record (only after file write succeeds)
                    current_user.profile_pic = new_filename
                    
                    # Step 3: NOW safely delete old pic (only if not default)
                    if old_pic and old_pic != 'default-avatar.png':
                        old_pic_path = os.path.join(current_app.config['UPLOAD_FOLDER'], old_pic)
                        if os.path.exists(old_pic_path):
                            os.remove(old_pic_path)
                except Exception as e:
                    flash(f'Profile picture upload failed. Your old picture was kept safe.', 'warning')
        
        # Handle resume upload
        if 'resume' in request.files:
            file = request.files['resume']
            if file and file.filename != '' and allowed_file(file.filename, {'pdf', 'doc', 'docx'}):
                # Delete old resume if exists
                if current_user.resume:
                    old_resume_path = os.path.join(current_app.config['UPLOAD_FOLDER'], current_user.resume)
                    if os.path.exists(old_resume_path):
                        os.remove(old_resume_path)
                
                # Save new resume
                filename = secure_filename(f"resume_{current_user.id}_{file.filename}")
                file_path = os.path.join(current_app.config['UPLOAD_FOLDER'], filename)
                file.save(file_path)
                current_user.resume = filename
        
        db.session.commit()
        flash('Profile updated successfully!', 'success')
        return redirect(url_for('auth.profile'))
    
    return render_template('auth/profile.html')


@bp.route('/delete-resume', methods=['POST'])
@login_required
def delete_resume():
    if current_user.resume:
        resume_path = os.path.join(current_app.config['UPLOAD_FOLDER'], current_user.resume)
        if os.path.exists(resume_path):
            os.remove(resume_path)
        current_user.resume = None
        db.session.commit()
        flash('Resume deleted successfully!', 'success')
    return redirect(url_for('auth.profile'))

@bp.route('/delete-profile-pic', methods=['POST'])
@login_required
def delete_profile_pic():
    if current_user.profile_pic != 'default-avatar.png':
        pic_path = os.path.join(current_app.config['UPLOAD_FOLDER'], current_user.profile_pic)
        if os.path.exists(pic_path):
            os.remove(pic_path)
        current_user.profile_pic = 'default-avatar.png'
        db.session.commit()
        flash('Profile picture reset to default!', 'success')
    return redirect(url_for('auth.profile'))


# =============================================================================
# AI RESUME PARSING ROUTE
# =============================================================================
@bp.route('/parse-resume', methods=['POST'])
@login_required
def parse_resume():
    """Parse uploaded resume PDF/DOCX to extract skills, experience, education."""
    from flask import jsonify
    import re

    if 'resume_file' not in request.files:
        return jsonify({'error': 'No file uploaded'}), 400

    file = request.files['resume_file']
    if not file or file.filename == '':
        return jsonify({'error': 'No file selected'}), 400

    if not allowed_file(file.filename, {'pdf', 'doc', 'docx'}):
        return jsonify({'error': 'Invalid file type. Please use PDF, DOC, or DOCX.'}), 400

    text = ''
    try:
        ext = file.filename.rsplit('.', 1)[1].lower()
        if ext == 'pdf':
            try:
                import PyPDF2
                import io
                file_bytes = file.read()
                reader = PyPDF2.PdfReader(io.BytesIO(file_bytes))
                for page in reader.pages:
                    extracted = page.extract_text()
                    if extracted:
                        text += extracted + '\n'
            except ImportError:
                return jsonify({'error': 'PyPDF2 not installed. Run: pip install PyPDF2'}), 500
        elif ext in ('doc', 'docx'):
            try:
                import docx2txt
                import tempfile
                with tempfile.NamedTemporaryFile(delete=False, suffix=f'.{ext}') as tmp:
                    file.save(tmp.name)
                    text = docx2txt.process(tmp.name)
                    os.unlink(tmp.name)
            except ImportError:
                return jsonify({'error': 'docx2txt not installed. Run: pip install docx2txt'}), 500
    except Exception as e:
        return jsonify({'error': f'Could not read file: {str(e)}'}), 500

    if not text.strip():
        return jsonify({'error': 'Could not extract text from this resume. Try a different file.'}), 400

    # Smart Skill Extraction using expanded tech skill database
    KNOWN_SKILLS = [
        'python', 'java', 'javascript', 'typescript', 'c++', 'c#', 'php', 'ruby', 'go', 'rust', 'swift', 'kotlin', 'r',
        'react', 'vue', 'angular', 'next.js', 'node.js', 'express', 'django', 'flask', 'fastapi', 'spring', 'laravel',
        'html', 'css', 'sass', 'tailwind', 'bootstrap', 'jquery',
        'sql', 'mysql', 'postgresql', 'mongodb', 'redis', 'sqlite', 'oracle', 'cassandra',
        'docker', 'kubernetes', 'aws', 'azure', 'gcp', 'linux', 'git', 'github', 'jenkins', 'terraform',
        'machine learning', 'deep learning', 'tensorflow', 'pytorch', 'scikit-learn', 'nlp', 'opencv',
        'data analysis', 'pandas', 'numpy', 'matplotlib', 'seaborn', 'power bi', 'tableau', 'excel',
        'rest api', 'graphql', 'microservices', 'agile', 'scrum', 'jira', 'confluence',
        'flutter', 'react native', 'android', 'ios', 'figma', 'photoshop', 'ui/ux', 'adobe xd', 'graphic design',
        'selenium', 'pytest', 'jest', 'unit testing', 'devops', 'blockchain', 'firebase', 'elasticsearch',
        'communication', 'leadership', 'problem solving', 'teamwork', 'project management', 'aws lambda'
    ]

    text_lower = text.lower()
    found_skills = []
    for skill in KNOWN_SKILLS:
        pattern = r'\b' + re.escape(skill) + r'\b'
        if re.search(pattern, text_lower):
            display = skill.title() if ' ' not in skill else skill
            found_skills.append(display)

    # Phone Number Extraction (More robust)
    phone_pattern = r'(\+?\d{1,3}[\s-]?)?\(?\d{3,4}\)?[\s-]?\d{3,4}[\s-]?\d{4,6}'
    phone_match = re.search(phone_pattern, text)
    phone = phone_match.group(0) if phone_match else None

    # Location Extraction (Improved)
    location_patterns = [
        r'(?:Location|Address|Lives in|Based in|Residence)[:\-]?\s*([^\n,]+,[^\n,]+(?:,[^\n,]+)?)',
        r'([A-Z][a-z]+(?:\s[A-Z][a-z]+)*,\s*[A-A][a-z]+(?:\s[A-Z][a-z]+)*)' # City, State/Country
    ]
    location = None
    for lp in location_patterns:
        lm = re.search(lp, text)
        if lm:
            location = lm.group(1).strip() if len(lm.groups()) > 0 else lm.group(0).strip()
            if 5 < len(location) < 60:
                break
            location = None

    # Social & Links Extraction
    github = re.search(r'(https?://)?(www\.)?github\.com/[\w\-\.]+', text_lower)
    linkedin = re.search(r'(https?://)?(www\.)?linkedin\.com/in/[\w\-\.]+', text_lower)
    twitter = re.search(r'(https?://)?(www\.)?(twitter|x)\.com/[\w\-\.]+', text_lower)
    website = re.search(r'(https?://)?(www\.)?[\w\-\.]+\.(com|org|net|io|me|github\.io|co|in|ai)', text_lower)
    
    if website and any(x in website.group(0) for x in ['github.com', 'linkedin.com', 'twitter.com', 'x.com']):
        website = None

    # Experience Years Extraction
    exp_patterns = [
        r'(\d+\.?\d*)\s*\+?\s*years?\s*(of\s*)?(experience|exp|work)',
        r'(experience|exp)\s*[:\-]?\s*(\d+\.?\d*)\s*\+?\s*years?',
        r'(\d+\.?\d*)\s*\+?\s*yrs?\s*(of\s*)?(experience|exp)',
    ]
    experience_years = None
    for pat in exp_patterns:
        m = re.search(pat, text_lower)
        if m:
            try:
                experience_years = float(m.group(1).strip() if ' ' in pat else m.group(2).strip() if m.group(1).isalpha() else m.group(1).strip())
                # Fix for index if pattern matches multiple groups
                if 'experience' in m.group(1).lower():
                    experience_years = float(m.group(2))
                else:
                    experience_years = float(m.group(1))
                break
            except: continue

    # Bio/Summary Extraction
    bio = None
    summary_headers = ['summary', 'professional summary', 'objective', 'about me', 'profile', 'biography']
    lines = [l.strip() for l in text.split('\n') if l.strip()]
    for i, line in enumerate(lines):
        if any(h == line.lower() or h + ':' == line.lower() for h in summary_headers) and i + 1 < len(lines):
            bio = lines[i+1]
            if i + 2 < len(lines) and len(lines[i+2]) > 20 and not any(h in lines[i+2].lower() for h in summary_headers):
                bio += " " + lines[i+2]
            break
    
    if not bio:
        for line in lines[1:8]:
            if len(line) > 60 and '@' not in line and not line.startswith('http'):
                bio = line
                break

    # Education Extraction (Enhanced)
    edu_keywords = [r'bachelor', r'master', r'b\.?tech', r'b\.?e\.?', r'm\.?tech', 
                    r'b\.?sc', r'm\.?sc', r'phd', r'mba', r'bca', r'mca', r'university', r'college', r'institute']
    edu_lines = []
    edu_started = False
    for line in text.split('\n'):
        l_low = line.lower()
        if 'education' in l_low:
            edu_started = True
            continue
        if edu_started and any(re.search(kw, l_low) for kw in edu_keywords):
            edu_lines.append(line.strip())
        elif any(re.search(r'\b' + kw + r'\b', l_low) for kw in edu_keywords[:5]): # Only top degrees if not in section
             edu_lines.append(line.strip())

    return jsonify({
        'success': True,
        'skills': ', '.join(found_skills),
        'skills_count': len(found_skills),
        'experience_years': experience_years, # Still returned for UI auto-fill
        'education': '\n'.join(list(dict.fromkeys(edu_lines))[:5]), # Still returned for UI auto-fill
        'phone': phone,
        'location': location,
        'bio': bio[:500] if bio else None,
        'github': github.group(0) if github else None,
        'linkedin': linkedin.group(0) if linkedin else None,
        'twitter': twitter.group(0) if twitter else None,
        'website': website.group(0) if website else None
    })
