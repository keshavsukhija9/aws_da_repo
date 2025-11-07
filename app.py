"""
Fake and Real Medicine Detector - Flask Web Application
A web application that uses AI/ML to detect counterfeit medicines through image analysis.
"""

import os
import uuid
from datetime import datetime
from flask import Flask, request, jsonify, render_template, flash, redirect, url_for, session
from werkzeug.utils import secure_filename
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import generate_password_hash, check_password_hash
import boto3
from botocore.exceptions import ClientError
from PIL import Image
import numpy as np
import logging
from flask_cors import CORS
from flask_login import LoginManager, UserMixin, login_user, login_required, logout_user, current_user
from flask_wtf import FlaskForm
from flask_wtf.csrf import CSRFProtect
from wtforms import StringField, PasswordField, SubmitField, DateField, SelectField
from wtforms.validators import DataRequired, Email, EqualTo, Length
import qrcode
import json
import io

# Import our custom modules
from db_connect import get_db_connection, run_migrations
from s3_upload import upload_scan_image, S3Manager
from flask_s3_config import configure_static_files

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize Flask app
app = Flask(__name__)
CORS(app)

# Configure app
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')

# Initialize CSRF protection
csrf = CSRFProtect(app)
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size
app.config['UPLOAD_FOLDER'] = 'static/uploads'
app.config['ALLOWED_EXTENSIONS'] = {'png', 'jpg', 'jpeg', 'gif'}

# Ensure upload directory exists
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# Configure for proxy (important for HTTPS behind load balancer)
app.wsgi_app = ProxyFix(app.wsgi_app, x_proto=1, x_host=1)

# Configure static files (S3 or local)
configure_static_files(app, use_s3=True)

# Initialize Flask-Login
login_manager = LoginManager()
login_manager.init_app(app)
login_manager.login_view = 'login'

# User class for Flask-Login
class User(UserMixin):
    def __init__(self, id, username, email, role):
        self.id = id
        self.username = username
        self.email = email
        self.role = role

@login_manager.user_loader
def load_user(user_id):
    # Handle demo manufacturer
    if user_id == 'demo-manu1':
        return User('demo-manu1', 'manu1', 'keshav09.sukhija@gmail.com', 'manufacturer')
    # Handle demo customer
    if user_id == 'demo-customer1':
        return User('demo-customer1', 'customer1', 'keshavsukhija.k7@gmail.com', 'customer')
    # Normal DB user
    conn = get_db_connection()
    if conn:
        with conn.cursor() as cursor:
            cursor.execute("SELECT id, username, email, role FROM users WHERE id = %s", (user_id,))
            user_data = cursor.fetchone()
        conn.close()
        if user_data:
            return User(user_data['id'], user_data['username'], user_data['email'], user_data['role'])
    return None

# WTForms classes
class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])
    submit = SubmitField('Sign In')

class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    confirm_password = PasswordField('Confirm Password', validators=[DataRequired(), EqualTo('password')])
    role = SelectField('Role', choices=[('customer', 'Customer'), ('manufacturer', 'Manufacturer')], validators=[DataRequired()])
    submit = SubmitField('Register')

class MedicineBatchForm(FlaskForm):
    batch_number = StringField('Batch Number', validators=[DataRequired()])
    medicine_name = StringField('Medicine Name', validators=[DataRequired()])
    manufacturing_date = DateField('Manufacturing Date', validators=[DataRequired()])
    expiry_date = DateField('Expiry Date', validators=[DataRequired()])
    submit = SubmitField('Create Batch & Generate QR Code')

def allowed_file(filename):
    """Check if file extension is allowed"""
    return '.' in filename and \
           filename.rsplit('.', 1)[1].lower() in app.config['ALLOWED_EXTENSIONS']

def analyze_medicine_image(image_path):
    """
    Analyze medicine image using basic image processing
    This is a placeholder for actual AI/ML analysis
    """
    try:
        # Read image using PIL
        image = Image.open(image_path)
        if image is None:
            return {'error': 'Could not read image'}

        # Basic image analysis (placeholder for real AI model)
        width, height = image.size

        # Convert to grayscale for analysis
        gray = image.convert('L')

        # Simple analysis based on image size and mode
        # Mock analysis result (replace with real AI model)
        if width > 500 and height > 500:  # Larger images might indicate better quality
            result = 'real'
            confidence = 0.85
        else:
            result = 'fake'
            confidence = 0.65

        return {
            'result': result,
            'confidence': confidence,
            'features_detected': ['packaging', 'text'] if width > 500 else ['unclear'],
            'image_analysis': {
                'width': width,
                'height': height,
                'mode': image.mode
            }
        }

    except Exception as e:
        logger.error(f"Error analyzing image: {e}")
        return {'error': str(e)}

@app.route('/')
def index():
    """Home page"""
    if current_user.is_authenticated:
        if current_user.role == 'manufacturer':
            return redirect(url_for('manufacturer_dashboard'))
        else:
            return redirect(url_for('customer_dashboard'))
    return render_template('index.html')

@app.route('/login', methods=['GET', 'POST'])
def login():
    """Login page"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    form = LoginForm()
    if form.validate_on_submit():
        # Demo manufacturer - works without database dependency
        if form.username.data == 'manu1' and form.password.data == '123456':
            # Create demo manufacturer user (database-independent)
            user = User('demo-manu1', 'manu1', 'keshav09.sukhija@gmail.com', 'manufacturer')
            login_user(user)
            flash('Logged in as demo manufacturer!', 'success')
            return redirect(url_for('manufacturer_dashboard'))
        # Demo customer - works without database dependency
        elif form.username.data == 'customer1' and form.password.data == '1234567':
            # Create demo customer user (database-independent)
            user = User('demo-customer1', 'customer1', 'keshavsukhija.k7@gmail.com', 'customer')
            login_user(user)
            flash('Logged in as demo customer!', 'success')
            return redirect(url_for('customer_dashboard'))
        # Normal DB login
        else:
            conn = get_db_connection()
            if conn:
                with conn.cursor() as cursor:
                    cursor.execute("SELECT id, username, email, password_hash, role FROM users WHERE username = %s",
                                  (form.username.data,))
                    user_data = cursor.fetchone()
                conn.close()

                if user_data and check_password_hash(user_data['password_hash'], form.password.data):
                    user = User(user_data['id'], user_data['username'], user_data['email'], user_data['role'])
                    login_user(user)
                    flash('Logged in successfully!', 'success')
                    return redirect(url_for('index'))
                else:
                    flash('Invalid username or password', 'error')
            else:
                flash('Database connection failed', 'error')

    return render_template('login.html', form=form)

@app.route('/register', methods=['GET', 'POST'])
def register():
    """Registration page"""
    if current_user.is_authenticated:
        return redirect(url_for('index'))

    form = RegisterForm()
    if form.validate_on_submit():
        conn = get_db_connection()
        if conn:
            try:
                hashed_password = generate_password_hash(form.password.data)
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO users (username, email, password_hash, role)
                        VALUES (%s, %s, %s, %s)
                    """, (form.username.data, form.email.data, hashed_password, form.role.data))
                conn.commit()
                conn.close()
                flash('Account created successfully! Please log in.', 'success')
                return redirect(url_for('login'))
            except Exception as e:
                conn.close()
                flash('Username or email already exists', 'error')
                logger.error(f"Registration error: {e}")

    return render_template('register.html', form=form)

@app.route('/logout')
@login_required
def logout():
    """Logout"""
    logout_user()
    flash('Logged out successfully!', 'success')
    return redirect(url_for('index'))

@app.route('/demo/manufacturer')
def demo_manufacturer_login():
    """Direct demo manufacturer login - bypasses login form"""
    # Create demo manufacturer user
    user = User('demo-manu1', 'manu1', 'keshav09.sukhija@gmail.com', 'manufacturer')
    login_user(user)
    flash('Welcome to the demo! You are logged in as a manufacturer.', 'success')
    return redirect(url_for('manufacturer_dashboard'))

@app.route('/demo/customer')
def demo_customer_login():
    """Direct demo customer login - bypasses login form"""
    # Create demo customer user
    user = User('demo-customer1', 'customer1', 'keshavsukhija.k7@gmail.com', 'customer')
    login_user(user)
    flash('Welcome to the demo! You are logged in as a customer.', 'success')
    return redirect(url_for('customer_dashboard'))

@app.route('/manufacturer')
@login_required
def manufacturer_dashboard():
    """Manufacturer dashboard"""
    if current_user.role != 'manufacturer':
        flash('Access denied', 'error')
        return redirect(url_for('index'))

    conn = get_db_connection()
    batches = []
    if conn:
        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT id, batch_number, medicine_name, manufacturing_date, expiry_date,
                       qr_code_data, qr_code_image_url, created_at
                FROM medicine_batches
                WHERE manufacturer_id = %s
                ORDER BY created_at DESC
            """, (current_user.id,))
            batches = cursor.fetchall()
        conn.close()

    return render_template('manufacturer.html', batches=batches)

@app.route('/customer')
@login_required
def customer_dashboard():
    """Customer dashboard"""
    if current_user.role != 'customer':
        flash('Access denied', 'error')
        return redirect(url_for('index'))

    return render_template('customer.html')

@app.route('/create_batch', methods=['GET', 'POST'])
@login_required
def create_batch():
    """Create medicine batch and generate QR code"""
    if current_user.role != 'manufacturer':
        flash('Access denied', 'error')
        return redirect(url_for('index'))

    form = MedicineBatchForm()
    
    # Debug logging for form submission
    if request.method == 'POST':
        print(f"DEBUG: Form submitted by user {current_user.username} (ID: {current_user.id})")
        print(f"DEBUG: Form data received: {request.form}")
        print(f"DEBUG: Form validation result: {form.validate()}")
        if form.errors:
            print(f"DEBUG: Form errors: {form.errors}")
    
    if form.validate_on_submit():
        try:
            # Generate QR code data
            batch_data = {
                'batch_number': form.batch_number.data,
                'medicine_name': form.medicine_name.data,
                'manufacturer_id': current_user.id,
                'manufacturing_date': form.manufacturing_date.data.isoformat(),
                'expiry_date': form.expiry_date.data.isoformat(),
                'created_at': datetime.utcnow().isoformat()
            }
            qr_data = json.dumps(batch_data)

            # Generate QR code image
            qr = qrcode.QRCode(version=1, box_size=10, border=5)
            qr.add_data(qr_data)
            qr.make(fit=True)
            qr_image = qr.make_image(fill_color="black", back_color="white")

            # Save QR code to bytes
            img_byte_arr = io.BytesIO()
            qr_image.save(img_byte_arr, format='PNG')
            img_byte_arr.seek(0)
            
            # Get the QR code data as base64 for reliable display
            import base64
            qr_image_data = img_byte_arr.getvalue()
            qr_base64 = base64.b64encode(qr_image_data).decode('utf-8')
            
            # Try S3 upload but don't depend on it
            qr_filename = f"qr_{form.batch_number.data}_{uuid.uuid4()}.png"
            img_byte_arr.seek(0)
            qr_s3_url = upload_scan_image(img_byte_arr, qr_filename, content_type='image/png')
            
            # Use base64 data URL as primary method (always works)
            qr_display_url = f"data:image/png;base64,{qr_base64}"

            # Store batch in database
            conn = get_db_connection()
            if conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO medicine_batches
                        (batch_number, manufacturer_id, medicine_name, manufacturing_date,
                         expiry_date, qr_code_data, qr_code_image_url)
                        VALUES (%s, %s, %s, %s, %s, %s, %s)
                    """, (
                        form.batch_number.data,
                        current_user.id,
                        form.medicine_name.data,
                        form.manufacturing_date.data,
                        form.expiry_date.data,
                        qr_base64,  # Store base64 data for reliable display
                        qr_display_url  # Store full data URL as fallback
                    ))
                conn.commit()
                conn.close()

            flash('Medicine batch created and QR code generated successfully!', 'success')
            return redirect(url_for('manufacturer_dashboard'))

        except Exception as e:
            logger.error(f"Error creating batch: {e}")
            flash('Error creating batch. Please try again.', 'error')
    
    return render_template('create_batch.html', form=form)

@app.route('/verify_qr_data', methods=['POST'])
@login_required
def verify_qr_data():
    """Verify QR code data from customer scan"""
    try:
        data = request.get_json()
        qr_data = data.get('qr_data')
        
        if not qr_data:
            return jsonify({'success': False, 'message': 'No QR data provided'})
        
        # Parse QR data (should be JSON)
        try:
            batch_info = json.loads(qr_data)
        except json.JSONDecodeError:
            return jsonify({'success': False, 'message': 'Invalid QR code format'})
        
        # Verify batch exists in database
        conn = get_db_connection()
        if conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT mb.*, u.username as manufacturer_name
                    FROM medicine_batches mb
                    JOIN users u ON mb.manufacturer_id = u.id
                    WHERE mb.batch_number = %s
                """, (batch_info.get('batch_number'),))
                batch_record = cursor.fetchone()
            conn.close()
            
            if batch_record:
                # Check expiry date
                from datetime import datetime
                expiry_date = datetime.fromisoformat(batch_info.get('expiry_date'))
                current_date = datetime.now()
                
                if expiry_date < current_date:
                    status = 'EXPIRED'
                    message = f"⚠️ Medicine is EXPIRED!\n\nBatch: {batch_info.get('batch_number')}\nMedicine: {batch_info.get('medicine_name')}\nExpired on: {expiry_date.strftime('%Y-%m-%d')}\n\n❌ DO NOT USE"
                else:
                    status = 'AUTHENTIC'
                    message = f"✅ Medicine is AUTHENTIC!\n\nBatch: {batch_info.get('batch_number')}\nMedicine: {batch_info.get('medicine_name')}\nManufacturer: {batch_record['manufacturer_name']}\nMfg Date: {batch_info.get('manufacturing_date')}\nExpiry: {batch_info.get('expiry_date')}\n\n✅ Safe to use"
                
                return jsonify({'success': True, 'message': message, 'status': status})
            else:
                return jsonify({'success': False, 'message': '❌ Medicine batch not found in our records!\n\nThis may be a counterfeit medicine. Please verify with the manufacturer.'})
        else:
            return jsonify({'success': False, 'message': 'Database connection failed'})
            
    except Exception as e:
        logger.error(f"QR verification error: {e}")
        return jsonify({'success': False, 'message': 'Verification system error'})

@app.route('/verify_medicine', methods=['POST'])
@login_required
def verify_medicine():
    """Handle medicine image upload and verification"""
    try:
        if 'medicine_image' not in request.files:
            flash('No image file provided', 'error')
            return redirect(url_for('customer_dashboard'))
        
        file = request.files['medicine_image']
        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(url_for('customer_dashboard'))
        
        # Here you would implement image processing and QR code detection
        # For now, return a simple message
        flash('Image upload functionality will be implemented soon', 'info')
        return redirect(url_for('customer_dashboard'))
        
    except Exception as e:
        logger.error(f"Medicine verification error: {e}")
        flash('Error processing image', 'error')
        return redirect(url_for('customer_dashboard'))

@app.route('/scan_qr', methods=['POST'])
@login_required
def scan_qr():
    """Scan QR code and display medicine details"""
    if current_user.role != 'customer':
        return jsonify({'error': 'Access denied'}), 403

    try:
        qr_data = request.json.get('qr_data')
        if not qr_data:
            return jsonify({'error': 'No QR data provided'}), 400

        # Parse QR data
        batch_info = json.loads(qr_data)

        # Verify batch exists in database
        conn = get_db_connection()
        batch_details = None
        if conn:
            with conn.cursor() as cursor:
                cursor.execute("""
                    SELECT mb.*, u.username as manufacturer_name
                    FROM medicine_batches mb
                    JOIN users u ON mb.manufacturer_id = u.id
                    WHERE mb.batch_number = %s
                """, (batch_info['batch_number'],))
                batch_details = cursor.fetchone()
            conn.close()

        if not batch_details:
            return jsonify({'error': 'Invalid or expired batch'}), 404

        # Calculate expiry status
        expiry_date = batch_details['expiry_date']
        today = datetime.utcnow().date()
        days_until_expiry = (expiry_date - today).days

        status = 'valid'
        if days_until_expiry < 0:
            status = 'expired'
        elif days_until_expiry <= 30:
            status = 'expiring_soon'

        return jsonify({
            'batch_number': batch_details['batch_number'],
            'medicine_name': batch_details['medicine_name'],
            'manufacturer': batch_details['manufacturer_name'],
            'manufacturing_date': batch_details['manufacturing_date'].isoformat(),
            'expiry_date': batch_details['expiry_date'].isoformat(),
            'days_until_expiry': max(0, days_until_expiry),
            'status': status,
            'qr_code_url': batch_details['qr_code_image_url']
        })

    except json.JSONDecodeError:
        return jsonify({'error': 'Invalid QR code format'}), 400
    except Exception as e:
        logger.error(f"Error scanning QR: {e}")
        return jsonify({'error': 'Internal server error'}), 500

@app.route('/scan', methods=['POST'])
def scan_medicine():
    """Handle medicine scan requests"""
    try:
        # Check if file was uploaded
        if 'medicine_image' not in request.files:
            flash('No file uploaded', 'error')
            return redirect(url_for('index'))

        file = request.files['medicine_image']

        if file.filename == '':
            flash('No file selected', 'error')
            return redirect(url_for('index'))

        if not allowed_file(file.filename):
            flash('Invalid file type. Please upload an image.', 'error')
            return redirect(url_for('index'))

        # Generate unique scan ID
        scan_id = str(uuid.uuid4())

        # Save file temporarily for processing
        filename = secure_filename(file.filename)
        temp_path = os.path.join(app.config['UPLOAD_FOLDER'], f"{scan_id}_{filename}")
        file.save(temp_path)

        try:
            # Analyze the image
            analysis_result = analyze_medicine_image(temp_path)

            if 'error' in analysis_result:
                flash(f'Analysis failed: {analysis_result["error"]}', 'error')
                return redirect(url_for('index'))

            # Upload to S3
            s3_url = upload_scan_image(file, scan_id)

            # Store result in database
            conn = get_db_connection()
            if conn:
                with conn.cursor() as cursor:
                    cursor.execute("""
                        INSERT INTO medicine_scans
                        (id, image_filename, s3_image_url, scan_result, confidence_score,
                         ai_model_version, scan_metadata, created_at, processing_time_seconds)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        scan_id,
                        filename,
                        s3_url,
                        analysis_result['result'],
                        analysis_result['confidence'],
                        '1.0.0',
                        analysis_result,
                        datetime.utcnow(),
                        1.5  # Mock processing time
                    ))
                conn.commit()
                conn.close()

            # Return result
            return render_template('result.html',
                                scan_id=scan_id,
                                result=analysis_result['result'],
                                confidence=analysis_result['confidence'],
                                image_url=s3_url)

        finally:
            # Clean up temp file
            if os.path.exists(temp_path):
                os.remove(temp_path)

    except Exception as e:
        logger.error(f"Error in scan_medicine: {e}")
        flash('An error occurred during scanning. Please try again.', 'error')
        return redirect(url_for('index'))

@app.route('/scan/<scan_id>')
def scan_result(scan_id):
    """View scan result by ID"""
    try:
        conn = get_db_connection()
        if not conn:
            flash('Database connection failed', 'error')
            return redirect(url_for('index'))

        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT * FROM medicine_scans WHERE id = %s
            """, (scan_id,))

            scan = cursor.fetchone()

        conn.close()

        if not scan:
            flash('Scan not found', 'error')
            return redirect(url_for('index'))

        return render_template('result.html',
                            scan_id=scan_id,
                            result=scan['scan_result'],
                            confidence=scan['confidence_score'],
                            image_url=scan['s3_image_url'])

    except Exception as e:
        logger.error(f"Error retrieving scan {scan_id}: {e}")
        flash('Error retrieving scan result', 'error')
        return redirect(url_for('index'))

@app.route('/api/health')
def health_check():
    """Health check endpoint"""
    return jsonify({'status': 'healthy', 'timestamp': datetime.utcnow().isoformat()})

@app.route('/health')
def health_check_aws():
    """Health check for AWS"""
    return "OK", 200

@app.route('/api/scans')
def get_scans():
    """Get recent scans (API endpoint)"""
    try:
        limit = int(request.args.get('limit', 10))
        conn = get_db_connection()

        if not conn:
            return jsonify({'error': 'Database connection failed'}), 500

        with conn.cursor() as cursor:
            cursor.execute("""
                SELECT id, scan_result, confidence_score, created_at
                FROM medicine_scans
                ORDER BY created_at DESC
                LIMIT %s
            """, (limit,))

            scans = cursor.fetchall()

        conn.close()

        return jsonify({
            'scans': [{
                'id': scan['id'],
                'result': scan['scan_result'],
                'confidence': float(scan['confidence_score']),
                'created_at': scan['created_at'].isoformat()
            } for scan in scans]
        })

    except Exception as e:
        logger.error(f"Error getting scans: {e}")
        return jsonify({'error': 'Internal server error'}), 500

# Demo user for quick login without DB
class DemoUser(UserMixin):
    def __init__(self):
        self.id = 'demo'
        self.username = 'demouser'
        self.email = 'demo@example.com'
        self.role = 'customer'

@app.route('/demo-login')
def demo_login():
    user = DemoUser()
    login_user(user)
    flash('Logged in as demo user!', 'success')
    return redirect(url_for('customer_dashboard'))

@app.route('/demo-logout')
def demo_logout():
    logout_user()
    flash('Logged out from demo user.', 'success')
    return redirect(url_for('index'))

with app.app_context():
    def create_demo_users():
        conn = get_db_connection()
        if conn:
            try:
                with conn.cursor() as cursor:
                    # Manufacturer demo user
                    cursor.execute("SELECT id FROM users WHERE username=%s", ('manu1',))
                    if not cursor.fetchone():
                        from werkzeug.security import generate_password_hash
                        cursor.execute("""
                            INSERT INTO users (username, email, password_hash, role)
                            VALUES (%s, %s, %s, %s)
                        """, (
                            'manu1',
                            'keshav09.sukhija@gmail.com',
                            generate_password_hash('123456'),
                            'manufacturer'
                        ))
                    # Customer demo user
                    cursor.execute("SELECT id FROM users WHERE username=%s", ('customer1',))
                    if not cursor.fetchone():
                        cursor.execute("""
                            INSERT INTO users (username, email, password_hash, role)
                            VALUES (%s, %s, %s, %s)
                        """, (
                            'customer1',
                            'keshavsukhija.k7@gmail.com',
                            generate_password_hash('1234567'),
                            'customer'
                        ))
                conn.commit()
            except Exception as e:
                conn.rollback()
                logger.error(f"Demo user creation error: {e}")
            finally:
                conn.close()

    create_demo_users()

# @app.before_request
# def before_request():
#     """Handle HTTPS redirects in production"""
#     if not request.is_secure and os.getenv('FLASK_ENV') == "production":
#         url = request.url.replace("http://", "https://", 1)
#         return redirect(url, code=301)

if __name__ == '__main__':
    # Run database migrations on startup
    logger.info("Running database migrations...")
    run_migrations()

    # Run the app
    port = int(os.getenv('PORT', 8000))
    debug = os.getenv('FLASK_ENV') == 'development'

    app.run(host='0.0.0.0', port=port, debug=debug)