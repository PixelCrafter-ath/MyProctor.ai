import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'  # Suppress TF logs
import logging
import tensorflow as tf
tf.get_logger().setLevel(logging.ERROR)

from flask import Flask, request, render_template, flash, redirect, url_for,session, logging, send_file, jsonify, Response, render_template_string
from flask_mysqldb import MySQL
from wtforms import Form, StringField, TextAreaField, PasswordField, validators, DateTimeField, BooleanField, IntegerField, DecimalField, HiddenField, SelectField, RadioField
from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileRequired, FileAllowed
from flask_mail import Mail, Message
from functools import wraps
from werkzeug.utils import secure_filename
from coolname import generate_slug
from datetime import timedelta, datetime
from objective import ObjectiveTest
from subjective import SubjectiveTest
from deepface import DeepFace
import pandas as pd
import stripe
import operator
import functools
import math, random 
import csv
import cv2
import numpy as np
import json
import base64
from wtforms_components import TimeField
from wtforms.fields import DateField
from wtforms.validators import ValidationError, NumberRange
from flask_session import Session
from flask_cors import CORS, cross_origin
import nltk
import os
from dotenv import load_dotenv
# FIXED: Force UTF-8 output on Windows to prevent UnicodeEncodeError with emoji
import sys
if sys.stdout.encoding != 'utf-8':
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except Exception:
        pass
try:
    from groq import Groq
except ImportError:
    Groq = None

# FIXED: Import ai_generator at module level so it loads once at startup
# (avoids using stale __pycache__ from previous runs)
try:
    import ai_generator as _ai_gen
    print("[app] ai_generator loaded successfully")
except Exception as _ai_import_err:
    _ai_gen = None
    print(f"[app] WARNING: ai_generator failed to load: {_ai_import_err}")

# FIXED: Download required NLTK data automatically
try:
    nltk.data.find('tokenizers/punkt')
    nltk.data.find('taggers/averaged_perceptron_tagger')
    nltk.data.find('taggers/averaged_perceptron_tagger_eng')
    nltk.data.find('corpora/wordnet')
except LookupError:
    print("\n[NLTK] Downloading required NLTK data...")
    nltk.download('punkt', quiet=True)
    nltk.download('averaged_perceptron_tagger', quiet=True)
    nltk.download('averaged_perceptron_tagger_eng', quiet=True)
    nltk.download('wordnet', quiet=True)
    print("[NLTK] NLTK data downloaded successfully!\n")

# import camera  # Lazy import - will be imported when needed

# Global Configuration
VOICE_ENABLED = False  # Voice detection is disabled by default
DEBUG_CSV = True  # Enable CSV debugging logs

# Load environment variables from .env file
import pathlib
dotenv_path = pathlib.Path(__file__).parent / '.env'
# FIXED: Removed emoji from print to avoid UnicodeEncodeError on Windows cp1252
print(f"\n[ENV] Loading .env from: {dotenv_path}")
print(f"[ENV] .env file exists: {dotenv_path.exists()}")
load_dotenv(dotenv_path=dotenv_path, override=True)
print(f"[ENV] GROQ_API_KEY loaded: {'YES' if os.getenv('GROQ_API_KEY') else 'NO'}\n")

app = Flask(__name__)
# Use environment variables so the app can work with the actual local MySQL setup.
# On this machine, MySQL is running on port 3306, not 3308.
app.config['MYSQL_HOST'] = os.getenv('MYSQL_HOST', 'localhost')
app.config['MYSQL_USER'] = os.getenv('MYSQL_USER', 'root')
app.config['MYSQL_PORT'] = int(os.getenv('MYSQL_PORT', '3306'))
app.config['MYSQL_PASSWORD'] = os.getenv('MYSQL_PASSWORD', '')
app.config['MYSQL_DB'] = os.getenv('MYSQL_DB', 'quizapp')
app.config['MYSQL_CURSORCLASS'] = 'DictCursor'

app.config['MAIL_SERVER']='smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME', '')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD', '')
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False

# Flask Session Configuration - CRITICAL for OTP persistence
app.config['SESSION_TYPE'] = 'filesystem'
app.config['SESSION_FILE_DIR'] = './flask_session'
app.config['SESSION_PERMANENT'] = False
app.config['SESSION_USE_SIGNER'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'  # Changed from None to Lax for better compatibility
app.config['SESSION_COOKIE_SECURE'] = False  # Set to True only with HTTPS
app.config["TEMPLATES_AUTO_RELOAD"] = True

# Stripe Configuration - IMPORTANT: Replace with your actual Stripe API keys for production
# Get your keys from: https://dashboard.stripe.com/apikeys
# For testing, you can use Stripe test mode keys
stripe_keys = {
    "secret_key": os.getenv('STRIPE_SECRET_KEY', ''),
    "publishable_key": os.getenv('STRIPE_PUBLISHABLE_KEY', ''),
}

stripe.api_key = stripe_keys["secret_key"]

# Set secret_key BEFORE initializing session - CRITICAL!
app.secret_key = os.getenv('FLASK_SECRET_KEY', '')

mysql = MySQL(app)

# Initialize Flask-Session AFTER secret_key is set
sess = Session()
sess.init_app(app)

# Initialize Mail
mail = Mail(app)

# Initialize CORS
cors = CORS(app)
app.config['CORS_HEADERS'] = 'Content-Type'

sender = 'atharvarandive28@gmail.com'

YOUR_DOMAIN = 'http://localhost:5000'

@app.before_request
def make_session_permanent():
	session.permanent = True

def user_role_professor(f):
	@wraps(f)
	def wrap(*args, **kwargs):
		if 'logged_in' in session:
			if session['user_role']=="teacher":
				return f(*args, **kwargs)
			else:
				flash('You dont have privilege to access this page!','danger')
				return render_template("404.html") 
		else:
			flash('Unauthorized, Please login!','danger')
			return redirect(url_for('login'))
	return wrap

def user_role_student(f):
	@wraps(f)
	def wrap(*args, **kwargs):
		if 'logged_in' in session:
			if session['user_role']=="student":
				return f(*args, **kwargs)
			else:
				flash('You dont have privilege to access this page!','danger')
				return render_template("404.html") 
		else:
			flash('Unauthorized, Please login!','danger')
			return redirect(url_for('login'))
	return wrap

@app.route("/config")
@user_role_professor
def get_publishable_key():
    stripe_config = {"publicKey": stripe_keys["publishable_key"]}
    return jsonify(stripe_config)

@app.route('/feed_frame', methods=['POST'])
@app.route('/video_feed', methods=['GET','POST'])
@user_role_student
def video_feed():
	if request.method == "POST":
		import camera  # Lazy import to avoid loading AI models at startup
		imgData = request.form['data[imgData]']
		testid = request.form['data[testid]']
		voice_db = request.form['data[voice_db]']
		
		# Get MediaPipe FaceMesh data (with defaults for backward compatibility)
		face_count = int(request.form.get('data[face_count]', 1))
		gaze_direction = request.form.get('data[gaze_direction]', 'forward')
		head_pose = request.form.get('data[head_pose]', 'straight')
		
		proctorData = camera.get_frame(imgData)
		jpg_as_text = proctorData['jpg_as_text']
		mob_status =proctorData['mob_status']
		person_status = proctorData['person_status']
		user_move1 = proctorData['user_move1']
		user_move2 = proctorData['user_move2']
		eye_movements = proctorData['eye_movements']
		
		cur = mysql.connection.cursor()
		
		# Check for violations based on face detection
		flag_type = None
		if face_count == 0:
			flag_type = "no_face"
			print(f"[PROCTORING ALERT] No face detected - Test: {testid}, User: {dict(session)['email']}")
		elif face_count >= 2:
			flag_type = "multiple_faces"
			print(f"[PROCTORING ALERT] Multiple faces detected ({face_count}) - Test: {testid}, User: {dict(session)['email']}")
		elif gaze_direction in ('left', 'right', 'up'):
			flag_type = "suspicious_gaze"
			print(f"[PROCTORING ALERT] Suspicious gaze: {gaze_direction} - Test: {testid}, User: {dict(session)['email']}")
		
		# Insert into proctoring_log with new columns
		results = cur.execute('''
			INSERT INTO proctoring_log (
				email, name, test_id, voice_db, img_log, 
				user_movements_updown, user_movements_lr, user_movements_eyes, 
				phone_detection, person_status, uid,
				face_count, gaze_direction, head_pose
			) VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
		''', (
			dict(session)['email'], 
			dict(session)['name'], 
			testid, 
			voice_db, 
			jpg_as_text, 
			user_move1, 
			user_move2, 
			eye_movements, 
			mob_status, 
			person_status,
			dict(session)['uid'],
			face_count,
			gaze_direction,
			head_pose
		))
		mysql.connection.commit()
		cur.close()
		
		if(results > 0):
			return "recorded image of video"
		else:
			return "error in video"

@app.route('/window_event', methods=['GET','POST'])
@user_role_student
def window_event():
	if request.method == "POST":
		testid = request.form['testid']
		cur = mysql.connection.cursor()
		results = cur.execute('INSERT INTO window_estimation_log (email, test_id, name, window_event, uid) values(%s,%s,%s,%s,%s)', (dict(session)['email'], testid, dict(session)['name'], 1, dict(session)['uid']))
		mysql.connection.commit()
		cur.close()
		if(results > 0):
			return "recorded window"
		else:
			return "error in window"

@app.route('/create-checkout-session', methods=['POST'])
def create_checkout_session():
    try:
        checkout_session = stripe.checkout.Session.create(
            payment_method_types=['card'],
            line_items=[
                {
                    'price_data': {
                        'currency': 'inr',
                        'unit_amount': 499*100,
                        'product_data': {
                            'name': 'Basic Exam Plan of 10 units',
                            'images': ['https://i.imgur.com/LsvO3kL_d.webp?maxwidth=760&fidelity=grand'],
                        },
                    },
                    'quantity': 1,
                },
            ],
            mode='payment',
            success_url=YOUR_DOMAIN + '/success',
            cancel_url=YOUR_DOMAIN + '/cancelled',
        )
        return jsonify({'id': checkout_session.id})
    except Exception as e:
        return jsonify(error=str(e)), 403

@app.route("/livemonitoringtid")
@user_role_professor
def livemonitoringtid():
	cur = mysql.connection.cursor()
	results = cur.execute('SELECT * from teachers where email = %s and uid = %s and proctoring_type = 1', (session['email'], session['uid']))
	if results > 0:
		cresults = cur.fetchall()
		now = datetime.now()
		now = now.strftime("%Y-%m-%d %H:%M:%S")
		now = datetime.strptime(now,"%Y-%m-%d %H:%M:%S")
		testids = []
		for a in cresults:
			if datetime.strptime(str(a['start']),"%Y-%m-%d %H:%M:%S") <= now and datetime.strptime(str(a['end']),"%Y-%m-%d %H:%M:%S") >= now:
				testids.append(a['test_id'])
		cur.close()
		return render_template("livemonitoringtid.html", cresults = testids)
	else:
		return render_template("livemonitoringtid.html", cresults = None)

@app.route('/live_monitoring', methods=['GET','POST'])
@user_role_professor
def live_monitoring():
	if request.method == 'POST':
		testid = request.form['choosetid']
		return render_template('live_monitoring.html',testid = testid)
	else:
		return render_template('live_monitoring.html',testid = None)	

@app.route("/success")
@user_role_professor
def success():
	cur = mysql.connection.cursor()
	cur.execute('UPDATE users set examcredits = examcredits+10 where email = %s and uid = %s', (session['email'], session['uid']))
	mysql.connection.commit()
	cur.close()
	return render_template("success.html")

@app.route("/cancelled")
@user_role_professor
def cancelled():
    return render_template("cancelled.html")

@app.route("/payment")
@user_role_professor
def payment():
	cur = mysql.connection.cursor()
	cur.execute('SELECT examcredits FROM USERS where email = %s and uid = %s', (session['email'], session['uid']))
	callresults = cur.fetchone()
	cur.close()
	return render_template("payment.html", key = stripe_keys['publishable_key'], callresults = callresults)

@app.route('/')
def index():
	return render_template('index.html')

@app.errorhandler(404) 
def not_found(e):
	return render_template("404.html") 

@app.errorhandler(500)
def internal_error(error):
    import traceback
    return jsonify({'error': str(error), 'trace': traceback.format_exc()}), 500

@app.route('/calc')
def calc():
	return render_template('calc.html')

@app.route('/report_professor')
@user_role_professor
def report_professor():
	return render_template('report_professor.html')

@app.route('/student_index')
@user_role_student
def student_index():
	return render_template('student_index.html')

@app.route('/professor_index')
@user_role_professor
def professor_index():
	return render_template('professor_index.html')

@app.route('/faq')
def faq():
	return render_template('faq.html')

@app.route('/report_student')
@user_role_student
def report_student():
	return render_template('report_student.html')

@app.route('/report_professor_email', methods=['GET','POST'])
@user_role_professor
def report_professor_email():
	if request.method == 'POST':
		careEmail = "narender.rk10@gmail.com"
		cname = session['name']
		cemail = session['email']
		ptype = request.form['prob_type']
		cquery = request.form['rquery']
		msg1 = Message('PROBLEM REPORTED', sender = sender, recipients = [careEmail])
		msg1.body = " ".join(["NAME:", cname, "PROBLEM TYPE:", ptype ,"EMAIL:", cemail, "", "QUERY:", cquery]) 
		mail.send(msg1)
		flash('Your Problem has been recorded.', 'success')
	return render_template('report_professor.html')

@app.route('/report_student_email', methods=['GET','POST'])
@user_role_student
def report_student_email():
	if request.method == 'POST':
		careEmail = "narender.rk10@gmail.com"
		cname = session['name']
		cemail = session['email']
		ptype = request.form['prob_type']
		cquery = request.form['rquery']
		msg1 = Message('PROBLEM REPORTED', sender = sender, recipients = [careEmail])
		msg1.body = " ".join(["NAME:", cname, "PROBLEM TYPE:", ptype ,"EMAIL:", cemail, "", "QUERY:", cquery]) 
		mail.send(msg1)
		flash('Your Problem has been recorded.', 'success')
	return render_template('report_student.html')

@app.route('/contact', methods=['GET','POST'])
def contact():
	if request.method == 'POST':
		careEmail = "narender.rk10@gmail.com"
		cname = request.form['cname']
		cemail = request.form['cemail']
		cquery = request.form['cquery']
		msg1 = Message('Hello', sender = sender, recipients = [cemail])
		msg2 = Message('Hello', sender = sender, recipients = [careEmail])
		msg1.body = "YOUR QUERY WILL BE PROCESSED! WITHIN 24 HOURS"
		msg2 = Message('Hello', sender = sender, recipients = [careEmail])
		msg2.body = " ".join(["NAME:", cname, "EMAIL:", cemail, "QUERY:", cquery]) 
		mail.send(msg1)
		mail.send(msg2)
		flash('Your Query has been recorded.', 'success')
	return render_template('contact.html')

@app.route('/lostpassword', methods=['GET','POST'])
def lostpassword():
	if request.method == 'POST':
		lpemail = request.form['lpemail']
		cur = mysql.connection.cursor()
		results = cur.execute('SELECT * from users where email = %s' , [lpemail])
		if results > 0:
			sesOTPfp = generateOTP()
			session['tempOTPfp'] = sesOTPfp
			session['seslpemail'] = lpemail
			msg1 = Message('MyProctor.ai - OTP Verification for Lost Password', sender = sender, recipients = [lpemail])
			msg1.body = "Your OTP Verfication code for reset password is "+sesOTPfp+"."
			mail.send(msg1)
			return redirect(url_for('verifyOTPfp')) 
		else:
			return render_template('lostpassword.html',error="Account not found.")
	return render_template('lostpassword.html')

@app.route('/verifyOTPfp', methods=['GET','POST'])
def verifyOTPfp():
	if request.method == 'POST':
		fpOTP = request.form['fpotp']
		fpsOTP = session['tempOTPfp']
		if(fpOTP == fpsOTP):
			return redirect(url_for('lpnewpwd')) 
	return render_template('verifyOTPfp.html')

@app.route('/lpnewpwd', methods=['GET','POST'])
def lpnewpwd():
	if request.method == 'POST':
		npwd = request.form['npwd']
		cpwd = request.form['cpwd']
		slpemail = session['seslpemail']
		if(npwd == cpwd ):
			cur = mysql.connection.cursor()
			cur.execute('UPDATE users set password = %s where email = %s', (npwd, slpemail))
			mysql.connection.commit()
			cur.close()
			session.clear()
			return render_template('login.html',success="Your password was successfully changed.")
		else:
			return render_template('login.html',error="Password doesn't matched.")
	return render_template('lpnewpwd.html')

@app.route('/generate_test')
@user_role_professor
def generate_test():
	return render_template('generatetest.html')

@app.route('/changepassword_professor')
@user_role_professor
def changepassword_professor():
	return render_template('changepassword_professor.html')

@app.route('/changepassword_student')
@user_role_student
def changepassword_student():
	return render_template('changepassword_student.html')

def generateOTP() : 
    digits = "0123456789"
    OTP = "" 
    for i in range(6) : 
        OTP += digits[math.floor(random.random() * 10)] 
    return OTP 

@app.route('/register', methods=['GET','POST'])
def register():
	if request.method == 'POST':
		name = request.form['name']
		email = request.form['email']
		password = request.form['password']
		user_type = request.form['user_type']
		imgdata = request.form['image_hidden']
		session['tempName'] = name
		session['tempEmail'] = email
		session['tempPassword'] = password
		session['tempUT'] = user_type
		session['tempImage'] = imgdata
		sesOTP = generateOTP()
		session['tempOTP'] = str(sesOTP)  # Store as string
		
		# Debug: Print complete session contents
		print(f"\n{'='*60}")
		print(f"REGISTER - Session Data Stored:")
		print(f"OTP GENERATED: {sesOTP}")
		print(f"Session ID: {session.sid if hasattr(session, 'sid') else 'N/A'}")
		print(f"Full Session: {dict(session)}")
		print(f"{'='*60}\n")
		
		# Try to send email, but continue even if it fails
		try:
			msg1 = Message('MyProctor.ai - OTP Verification', sender = sender, recipients = [email])
			msg1.body = "New Account opening - Your OTP Verfication code is "+sesOTP+"."
			mail.send(msg1)
			flash('OTP sent to your email! Please check your inbox and spam folder.', 'success')
			print(f"Email sent successfully to {email}")
		except Exception as e:
			# If email fails, show OTP on screen for testing
			print(f"EMAIL FAILED - Error: {str(e)}")
			print(f"OTP for {email}: {sesOTP}")
			flash(f'⚠️ Email service temporarily unavailable. Your OTP is: {sesOTP} (Please save this for testing)', 'warning')
		
		return redirect(url_for('verifyEmail')) 
	return render_template('register.html')

@app.route('/login', methods=['GET','POST'])
def login():
	if request.method == 'POST':
		email = request.form['email']
		password_candidate = request.form['password']
		user_type = request.form['user_type']
		imgdata1 = request.form['image_hidden']
		cur = mysql.connection.cursor()
		# FIX: Remove 'and user_login = 0' to prevent lockouts if session wasn't closed properly
		results1 = cur.execute('SELECT uid, name, email, password, user_type, user_image from users where email = %s and user_type = %s' , (email,user_type))
		if results1 > 0:
			cresults = cur.fetchone()
			imgdata2 = cresults['user_image']
			password = cresults['password']
			name = cresults['name']
			uid = cresults['uid']
			
			print(f"\n[LOGIN DEBUG] Checking credentials for: {email}")
			
			try:
				nparr1 = np.frombuffer(base64.b64decode(imgdata1), np.uint8)
				nparr2 = np.frombuffer(base64.b64decode(imgdata2), np.uint8)
				image1 = cv2.imdecode(nparr1, cv2.COLOR_BGR2GRAY)
				image2 = cv2.imdecode(nparr2, cv2.COLOR_BGR2GRAY)
				
				# Face Verification
				print("[LOGIN DEBUG] Starting Face Verification...")
				img_result = DeepFace.verify(image1, image2, enforce_detection=False)
				is_face_verified = img_result["verified"]
				print(f"[LOGIN DEBUG] Face Verified: {is_face_verified}")
			except Exception as e:
				print(f"[LOGIN DEBUG] Face Verification Error: {str(e)}")
				is_face_verified = False

			# Password Check
			is_password_correct = (password == password_candidate)
			print(f"[LOGIN DEBUG] Password Correct: {is_password_correct}")

			if is_face_verified and is_password_correct:
				# Force reset user_login to 1
				cur.execute('UPDATE users set user_login = 1 where email = %s' , [email])
				mysql.connection.commit()
				
				session['logged_in'] = True
				session['email'] = email
				session['name'] = name
				session['user_role'] = user_type
				session['uid'] = uid
				
				print(f"✅ Login successful for {email} as {user_type}")
				if user_type == "student":
					return redirect(url_for('student_index'))
				else:
					return redirect(url_for('professor_index'))
			else:
				error = 'Verification Failed: '
				if not is_face_verified: error += "Face not recognized. "
				if not is_password_correct: error += "Invalid password."
				print(f"❌ Login failed for {email}: {error}")
				return render_template('login.html', error=error)
			cur.close()
		else:
			print(f"❌ Login failed: Email {email} not found or role mismatch.")
			error = 'Email not found or incorrect User Type!'
			return render_template('login.html', error=error)
	return render_template('login.html')

@app.route('/verifyEmail', methods=['GET','POST'])
def verifyEmail():
	if request.method == 'POST':
		# Debug: Print FULL session at the start
		print(f"\n{'='*60}")
		print(f"VERIFY EMAIL - Session Check:")
		print(f"Full Session Contents: {dict(session)}")
		print(f"Session Keys: {list(session.keys())}")
		print(f"{'='*60}\n")
		
		theOTP = request.form['eotp']
		mOTP = session.get('tempOTP')
		
		# Debug: Print OTPs for comparison
		print(f"\n{'='*60}")
		print(f"OTP VERIFICATION DETAILS:")
		print(f"User entered OTP: '{theOTP}' (type: {type(theOTP).__name__})")
		print(f"Session OTP: '{mOTP}' (type: {type(mOTP).__name__ if mOTP else 'None'})")
		print(f"Match Result: {str(theOTP) == str(mOTP) if mOTP else 'SESSION IS NONE'}")
		print(f"{'='*60}\n")
		
		# Check if OTP exists in session
		if mOTP is None:
			print("❌ ERROR: Session expired or tempOTP not found in session!")
			print(f"Available session keys: {list(session.keys())}")
			return "Session expired, please register again"
		
		dbName = session.get('tempName')
		dbEmail = session.get('tempEmail')
		dbPassword = session.get('tempPassword')
		dbUser_type = session.get('tempUT')
		dbImgdata = session.get('tempImage')
		
		# Compare OTP as strings
		if str(theOTP) == str(mOTP):
			print("✅ OTP MATCHED - Proceeding with registration")
			cur = mysql.connection.cursor()
			
			# CHECK IF EMAIL ALREADY EXISTS - Prevent duplicate entry error
			existing_user = cur.execute('SELECT uid FROM users WHERE email = %s', (dbEmail,))
			if existing_user > 0:
				print(f"⚠️ Email {dbEmail} already registered")
				flash('Email already registered. Please login or use a different email.', 'warning')
				cur.close()
				session.clear()  # Clear registration session data
				return redirect(url_for('login'))
			
			# Proceed with INSERT only if email doesn't exist
			try:
				ar = cur.execute('INSERT INTO users(name, email, password, user_type, user_image, user_login) values(%s,%s,%s,%s,%s,%s)', (dbName, dbEmail, dbPassword, dbUser_type, dbImgdata,0))
				mysql.connection.commit()
				if ar > 0:
					print(f"✅ User {dbEmail} registered successfully")
					flash("Thanks for registering! You are successfully verified!", 'success')
					# Remove only OTP from session, keep other data
					session.pop('tempOTP', None)
					cur.close()
					return redirect(url_for('login'))
				else:
					print("❌ ERROR: Database insert failed")
					flash("Error occurred during registration!", 'danger')
					cur.close()
					return redirect(url_for('register'))
			except Exception as e:
				# Catch any duplicate entry or other database errors
				print(f"❌ Database Error: {str(e)}")
				flash('Registration failed. Email may already be registered.', 'danger')
				cur.close()
				return redirect(url_for('register'))
		else:
			print("❌ OTP MISMATCH - Invalid OTP entered")
			flash('Invalid OTP. Please try again.', 'danger')
			return render_template('verifyEmail.html', error="OTP is incorrect.")
	return render_template('verifyEmail.html')

@app.route('/changepassword', methods=["GET", "POST"])
def changePassword():
	if request.method == "POST":
		oldPassword = request.form['oldpassword']
		newPassword = request.form['newpassword']
		cur = mysql.connection.cursor()
		results = cur.execute('SELECT * from users where email = %s and uid = %s', (session['email'], session['uid']))
		if results > 0:
			data = cur.fetchone()
			password = data['password']
			usertype = data['user_type']
			if(password == oldPassword):
				cur.execute("UPDATE users SET password = %s WHERE email = %s", (newPassword, session['email']))
				mysql.connection.commit()
				msg="Changed successfully"
				flash('Changed successfully.', 'success')
				cur.close()
				if usertype == "student":
					return render_template("student_index.html", success=msg)
				else:
					return render_template("professor_index.html", success=msg)
			else:
				error = "Wrong password"
				if usertype == "student":
					return render_template("student_index.html", error=error)
				else:
					return render_template("professor_index.html", error=error)
		else:
			return redirect(url_for('/'))

@app.route('/logout', methods=["GET", "POST"])
def logout():
	cur = mysql.connection.cursor()
	lbr = cur.execute('UPDATE users set user_login = 0 where email = %s and uid = %s',(session['email'],session['uid']))
	mysql.connection.commit()
	if lbr > 0:
		session.clear()
		return "success"
	else:
		return "error"

def examcreditscheck():
	cur = mysql.connection.cursor()
	results = cur.execute('SELECT examcredits from users where examcredits >= 1 and email = %s and uid = %s', (session['email'], session['uid']))
	if results > 0:
		return True

class QAUploadForm(FlaskForm):
	subject = StringField('Subject')
	topic = StringField('Topic')
	# FIXED: FileRequired() removed - CSV is optional when using AI-generated questions
	doc = FileField('CSV Upload')
	start_date = DateField('Start Date')
	start_time = TimeField('Start Time', default=datetime.utcnow()+timedelta(hours=5.5))
	end_date = DateField('End Date')
	end_time = TimeField('End Time', default=datetime.utcnow()+timedelta(hours=5.5))
	duration = IntegerField('Duration(in min)')
	password = PasswordField('Exam Password', [validators.Length(min=3, max=6)])
	proctor_type = RadioField('Proctoring Type', choices=[('0','Automatic Monitoring'),('1','Live Monitoring')])

	def validate_end_date(form, field):
		if field.data < form.start_date.data:
			raise ValidationError("End date must not be earlier than start date.")
	
	def validate_end_time(form, field):
		start_date_time = datetime.strptime(str(form.start_date.data) + " " + str(form.start_time.data),"%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%d %H:%M")
		end_date_time = datetime.strptime(str(form.end_date.data) + " " + str(field.data),"%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%d %H:%M")
		if start_date_time >= end_date_time:
			raise ValidationError("End date time must not be earlier/equal than start date time")
	
	def validate_start_date(form, field):
		if datetime.strptime(str(form.start_date.data) + " " + str(form.start_time.data),"%Y-%m-%d %H:%M:%S") < datetime.now():
			raise ValidationError("Start date and time must not be earlier than current")

# FIXED: create_test_lqa now handles both CSV uploads AND AI-generated questions
@app.route('/create_test_lqa', methods = ['GET', 'POST'])
@user_role_professor
def create_test_lqa():
    try:
        form = QAUploadForm()
        if request.method == 'POST':
            ai_questions_data = request.form.get('ai_questions_data', '').strip()
            if not ai_questions_data and not (form.doc.data and form.doc.data.filename):
                flash('Please either upload a CSV file or generate questions with AI.', 'warning')
                return render_template('create_test_lqa.html', form=form)

            test_id = generate_slug(2)
            cur = mysql.connection.cursor()
            ecc = examcreditscheck()
            if not ecc:
                flash("No exam credits found! Please purchase credits.", 'danger')
                return redirect(url_for('professor_index'))

            inserted_count = 0
            if ai_questions_data:
                ai_questions = json.loads(ai_questions_data)
                for idx, q in enumerate(ai_questions, start=1):
                    question_text = str(q if isinstance(q, str) else q.get('question', '')).strip()
                    marks = int(5 if isinstance(q, str) else q.get('marks', 5))
                    if not question_text: continue
                    cur.execute('INSERT INTO longqa(test_id,qid,q,marks,uid) values(%s,%s,%s,%s,%s)', (test_id, idx, question_text, marks, session['uid']))
                    mysql.connection.commit()
                    inserted_count += 1
            else:
                filestream = form.doc.data
                filestream.seek(0)
                ef = pd.read_csv(filestream, on_bad_lines='skip')
                ef.columns = [c.strip().lower() for c in ef.columns]
                ef = ef.rename(columns={'question': 'q', 'qid': 'qid', 'marks': 'marks'})
                if 'q' not in ef.columns: raise ValueError("CSV must have a 'q' or 'question' column.")
                if 'qid' not in ef.columns: ef['qid'] = range(1, len(ef) + 1)
                if 'marks' not in ef.columns: ef['marks'] = 5
                for row in ef.index:
                    q_text = str(ef['q'][row]).strip()
                    if not q_text or q_text.lower() == 'nan': continue
                    cur.execute('INSERT INTO longqa(test_id,qid,q,marks,uid) values(%s,%s,%s,%s,%s)', (test_id, ef['qid'][row], q_text, ef['marks'][row], session['uid']))
                    mysql.connection.commit()
                    inserted_count += 1

            if inserted_count == 0: raise ValueError("No valid questions found.")

            start_date_time = str(form.start_date.data) + " " + str(form.start_time.data)
            end_date_time = str(form.end_date.data) + " " + str(form.end_time.data)
            duration = int(form.duration.data) * 60
            cur.execute('INSERT INTO teachers (email, test_id, test_type, start, end, duration, show_ans, password, subject, topic, neg_marks, calc, proctoring_type, uid) values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)', (session['email'], test_id, "subjective", start_date_time, end_date_time, duration, 0, form.password.data, form.subject.data, form.topic.data, 0, 0, form.proctor_type.data, session['uid']))
            mysql.connection.commit()
            cur.execute('UPDATE users SET examcredits = examcredits-1 where email = %s and uid = %s', (session['email'], session['uid']))
            mysql.connection.commit()
            cur.close()
            flash(f'Subjective Exam created! ID: {test_id}', 'success')
            return redirect(url_for('professor_index'))
        return render_template('create_test_lqa.html', form=form)
    except Exception as e:
        import traceback; traceback.print_exc()
        flash(f'Error: {str(e)}', 'danger')
        return render_template('create_test_lqa.html', form=form if 'form' in locals() else QAUploadForm())

class UploadForm(FlaskForm):
	subject = StringField('Subject')
	topic = StringField('Topic')
	doc = FileField('CSV Upload')  # Made optional to support AI-generated questions
	start_date = DateField('Start Date')
	start_time = TimeField('Start Time', default=datetime.utcnow()+timedelta(hours=5.5))
	end_date = DateField('End Date')
	end_time = TimeField('End Time', default=datetime.utcnow()+timedelta(hours=5.5))
	calc = BooleanField('Enable Calculator')
	neg_mark = DecimalField('Enable negative marking in % ', validators=[NumberRange(min=0, max=100)])
	duration = IntegerField('Duration(in min)')
	password = PasswordField('Exam Password', [validators.Length(min=3, max=6)])
	proctor_type = RadioField('Proctoring Type', choices=[('0','Automatic Monitoring'),('1','Live Monitoring')])

	def validate_end_date(form, field):
		if field.data < form.start_date.data:
			raise ValidationError("End date must not be earlier than start date.")
	
	def validate_end_time(form, field):
		start_date_time = datetime.strptime(str(form.start_date.data) + " " + str(form.start_time.data),"%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%d %H:%M")
		end_date_time = datetime.strptime(str(form.end_date.data) + " " + str(field.data),"%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%d %H:%M")
		if start_date_time >= end_date_time:
			raise ValidationError("End date time must not be earlier/equal than start date time")
	
	def validate_start_date(form, field):
		if datetime.strptime(str(form.start_date.data) + " " + str(form.start_time.data),"%Y-%m-%d %H:%M:%S") < datetime.now():
			raise ValidationError("Start date and time must not be earlier than current")

class TestForm(Form):
	test_id = StringField('Exam ID')
	password = PasswordField('Exam Password')
	img_hidden_form = HiddenField(label=(''))

@app.route('/create-test', methods = ['GET', 'POST'])
@user_role_professor
def create_test():
	form = UploadForm()
	
	if request.method == 'POST':
		# Check if AI-generated questions are provided
		ai_questions_data = request.form.get('ai_questions_data', '').strip()
		
		print(f"\n{'='*60}")
		print(f"FORM SUBMISSION DEBUG:")
		print(f"AI Questions Data: {'YES' if ai_questions_data else 'NO'} ({len(ai_questions_data)} bytes)")
		print(f"CSV File Uploaded: {'YES' if form.doc.data else 'NO'}")
		print(f"{'='*60}\n")
		
		# Validate form only if CSV file is provided
		if form.doc.data:
			if not form.validate_on_submit():
				return render_template('create_test.html', form=form)
		
		# Ensure at least one source of questions is provided
		if not ai_questions_data and not form.doc.data:
			flash('Please either upload a CSV file or generate questions with AI', 'warning')
			return render_template('create_test.html', form=form)
		
		test_id = generate_slug(2)
		
		if ai_questions_data:
			# Process AI-generated questions from hidden field
			print(f"\n{'='*60}")
			print(f"🤖 PROCESSING AI-GENERATED QUESTIONS")
			print(f"{'='*60}\n")
			
			try:
				# Parse CSV data from hidden field
				from io import StringIO
				csv_data = StringIO(ai_questions_data)
				ef = pd.read_csv(csv_data, on_bad_lines='skip', encoding='utf-8')
				
				print(f"AI Questions loaded: {ef.shape[0]} questions")
				print(f"Columns: {list(ef.columns)}")
				
			except Exception as e:
				print(f"AI CSV PARSE ERROR: {str(e)}")
				flash(f'Error processing AI-generated questions: {str(e)}', 'danger')
				return redirect(url_for('create_test'))
		else:
			# Process uploaded CSV file (existing flow)
			filename = secure_filename(form.doc.data.filename)
			filestream = form.doc.data
			filestream.seek(0)
			
			# Read CSV safely, skip bad lines
			try:
				ef = pd.read_csv(filestream, on_bad_lines='skip', encoding='utf-8')
				print(f"\n{'='*60}")
				print(f"CSV UPLOADED: {filename}")
				print(f"Raw shape: {ef.shape}")
				print(f"Columns found: {list(ef.columns)}")
				print(f"{'='*60}\n")
			except Exception as e:
				print(f"CSV READ ERROR: {str(e)}")
				flash(f'Error reading CSV file: {str(e)}', 'danger')
				return redirect(url_for('create_test'))
		
		try:
			# Normalize column names to standard format
			column_mapping = {
				'Question': 'q',
				'question': 'q',
				'Option A': 'a',
				'option a': 'a',
				'Option B': 'b',
				'option b': 'b',
				'Option C': 'c',
				'option c': 'c',
				'Option D': 'd',
				'option d': 'd',
				'Correct Answer': 'ans',
				'correct answer': 'ans',
				'Answer': 'ans',
				'answer': 'ans',
				'Marks': 'marks',
				'marks': 'marks',
				'QID': 'qid',
				'qid': 'qid',
				'ID': 'qid'
			}
			ef = ef.rename(columns=column_mapping)
			print(f"Columns after mapping: {list(ef.columns)}")
					
			# Ensure all required columns exist
			required_fields = ['q', 'a', 'b', 'c', 'd', 'ans']
			optional_fields = ['qid', 'marks']
					
			for field in required_fields:
				if field not in ef.columns:
					raise ValueError(f"Missing required column: {field}. Please check CSV format.")
					
			# Add optional fields if missing
			for field in optional_fields:
				if field not in ef.columns:
					ef[field] = None
					
			# Create dataframe with required columns
			df = ef[['q', 'a', 'b', 'c', 'd', 'ans']].copy()
					
			# Add qid if not present
			if 'qid' not in ef.columns or ef['qid'].isnull().all():
				df['qid'] = range(1, len(df) + 1)
			else:
				df['qid'] = ef['qid']
					
			# Add marks if not present
			if 'marks' not in ef.columns:
				df['marks'] = 1
			else:
				df['marks'] = ef['marks']
			
			# Debug: Show raw answer values before any processing
			print(f"\n{'='*60}")
			print("BEFORE CLEANING:")
			print(f"Shape: {df.shape}")
			print(f"Columns: {list(df.columns)}")
			print(f"Null values:\n{df.isnull().sum()}")
			print(f"Unique raw 'ans' values: {df['ans'].unique()}")
			print(f"First 3 rows:\n{df.head(3)}")
			print(f"{'='*60}\n")
			
			# STRIP WHITESPACE - Critical first step
			for col in ['q', 'a', 'b', 'c', 'd', 'ans']:
				df[col] = df[col].astype(str).str.strip()
				# Replace 'nan' strings with empty
				df[col] = df[col].replace('nan', '')
				df[col] = df[col].replace('None', '')
			
			# ENHANCED answer normalization with robust matching
			def normalize_answer(row):
				"""
				Robust answer normalization supporting all formats:
				- A, B, C, D (uppercase/lowercase)
				- Option A, Option B, etc.
				- Full text matching options
				- Partial word matching
				Returns: 'a', 'b', 'c', or 'd' (lowercase)
				"""
				try:
					# Get raw answer and clean it thoroughly
					raw_ans = str(row['ans']).strip()
					raw_lower = raw_ans.lower().strip()
					
					if DEBUG_CSV:
						print(f"  [Input] Raw answer: '{raw_ans}'")
					
					# 1. DIRECT LETTER MATCH (most common case)
					if raw_lower in ['a', 'b', 'c', 'd']:
						if DEBUG_CSV:
							print(f"  ✓ Match: '{raw_ans}' -> '{raw_lower}' (direct letter)")
						return raw_lower
					
					# 2. "OPTION X" FORMAT (handles "Option A", "OPTION B", "option c", etc.)
					if 'option' in raw_lower:
						# Extract the letter after "option"
						for letter in ['a', 'b', 'c', 'd']:
							if letter in raw_lower:
								if DEBUG_CSV:
									print(f"  ✓ Match: '{raw_ans}' -> '{letter}' (option format)")
								return letter
					
					# 3. Get options and clean them thoroughly
					option_a = str(row['a']).strip().lower()
					option_b = str(row['b']).strip().lower()
					option_c = str(row['c']).strip().lower()
					option_d = str(row['d']).strip().lower()
					
					# 4. EXACT TEXT MATCH (case-insensitive)
					if raw_lower == option_a:
						if DEBUG_CSV:
							print(f"  ✓ Match: '{raw_ans}' -> 'a' (exact text match)")
						return 'a'
					elif raw_lower == option_b:
						if DEBUG_CSV:
							print(f"  ✓ Match: '{raw_ans}' -> 'b' (exact text match)")
						return 'b'
					elif raw_lower == option_c:
						if DEBUG_CSV:
							print(f"  ✓ Match: '{raw_ans}' -> 'c' (exact text match)")
						return 'c'
					elif raw_lower == option_d:
						if DEBUG_CSV:
							print(f"  ✓ Match: '{raw_ans}' -> 'd' (exact text match)")
						return 'd'
					
					# 5. WORD-BASED MATCHING (for answers like "water" matching "Water")
					# Split into words and compare
					raw_words = set(raw_lower.split())
					opt_a_words = set(option_a.split())
					opt_b_words = set(option_b.split())
					opt_c_words = set(option_c.split())
					opt_d_words = set(option_d.split())
					
					# Check if answer words are subset of option words
					if raw_words and raw_words.issubset(opt_a_words):
						if DEBUG_CSV:
							print(f"  ✓ Match: '{raw_ans}' -> 'a' (word subset match)")
						return 'a'
					elif raw_words and raw_words.issubset(opt_b_words):
						if DEBUG_CSV:
							print(f"  ✓ Match: '{raw_ans}' -> 'b' (word subset match)")
						return 'b'
					elif raw_words and raw_words.issubset(opt_c_words):
						if DEBUG_CSV:
							print(f"  ✓ Match: '{raw_ans}' -> 'c' (word subset match)")
						return 'c'
					elif raw_words and raw_words.issubset(opt_d_words):
						if DEBUG_CSV:
							print(f"  ✓ Match: '{raw_ans}' -> 'd' (word subset match)")
						return 'd'
					
					# 6. CONTAINS MATCH (answer is contained in option or vice versa)
					if len(raw_lower) >= 2:  # At least 2 characters
						if raw_lower in option_a or option_a in raw_lower:
							if DEBUG_CSV:
								print(f"  ✓ Match: '{raw_ans}' -> 'a' (contains match)")
							return 'a'
						elif raw_lower in option_b or option_b in raw_lower:
							if DEBUG_CSV:
								print(f"  ✓ Match: '{raw_ans}' -> 'b' (contains match)")
							return 'b'
						elif raw_lower in option_c or option_c in raw_lower:
							if DEBUG_CSV:
								print(f"  ✓ Match: '{raw_ans}' -> 'c' (contains match)")
							return 'c'
						elif raw_lower in option_d or option_d in raw_lower:
							if DEBUG_CSV:
								print(f"  ✓ Match: '{raw_ans}' -> 'd' (contains match)")
							return 'd'
					
					# 7. PREFIX MATCH (first 3 characters match)
					if len(raw_lower) >= 3:
						if option_a.startswith(raw_lower[:3]) or raw_lower.startswith(option_a[:3]):
							if DEBUG_CSV:
								print(f"  ✓ Match: '{raw_ans}' -> 'a' (prefix match)")
							return 'a'
						elif option_b.startswith(raw_lower[:3]) or raw_lower.startswith(option_b[:3]):
							if DEBUG_CSV:
								print(f"  ✓ Match: '{raw_ans}' -> 'b' (prefix match)")
							return 'b'
						elif option_c.startswith(raw_lower[:3]) or raw_lower.startswith(option_c[:3]):
							if DEBUG_CSV:
								print(f"  ✓ Match: '{raw_ans}' -> 'c' (prefix match)")
							return 'c'
						elif option_d.startswith(raw_lower[:3]) or raw_lower.startswith(option_d[:3]):
							if DEBUG_CSV:
								print(f"  ✓ Match: '{raw_ans}' -> 'd' (prefix match)")
							return 'd'
					
					# 8. NO MATCH - Return original for debugging
					if DEBUG_CSV:
						print(f"  ✗ NO MATCH: '{raw_ans}' (will be filtered as invalid)")
						print(f"    Options were: A='{option_a}', B='{option_b}', C='{option_c}', D='{option_d}'")
					return raw_lower
					
				except Exception as e:
					print(f"  [ERROR] Normalization failed: {e}")
					return str(row['ans']).strip().lower()
			
			# Apply normalization with comprehensive logging
			print(f"\n{'='*60}")
			print("ANSWER NORMALIZATION PROCESS:")
			print(f"{'='*60}")
			df['ans'] = df.apply(normalize_answer, axis=1)
			print(f"{'='*60}\n")
			
			# CRITICAL: Validate answers - ONLY accept a, b, c, d
			valid_answers = ['a', 'b', 'c', 'd']
			invalid_mask = ~df['ans'].isin(valid_answers)
			if invalid_mask.any():
				invalid_count = invalid_mask.sum()
				print(f"\n{'='*60}")
				print(f"⚠️ WARNING: Found {invalid_count} rows with invalid answers")
				print(f"Invalid answer values: {df[invalid_mask]['ans'].unique().tolist()}")
				print(f"\nSample invalid rows:")
				for idx, row in df[invalid_mask].head(5).iterrows():
					print(f"  Row {idx}: Q='{str(row['q'])[:50]}...' | Ans='{row['ans']}'")
				print(f"{'='*60}\n")
				df = df[~invalid_mask].copy()
				print(f"✅ Rows after removing invalid answers: {len(df)}")
			
			# Drop rows where question is empty
			df = df[df['q'].notna() & (df['q'] != '')].copy()
			print(f"Rows after removing empty questions: {len(df)}")
			
			# Fill missing marks with default value 1
			df['marks'] = pd.to_numeric(df['marks'], errors='coerce')
			df['marks'] = df['marks'].fillna(1).astype(int)
			
			# Check if dataframe is empty after cleaning
			if df.empty:
				raise ValueError("All rows removed during cleaning - check 'Correct Answer' format. Supported formats: A/B/C/D, a/b/c/d, Option A/B/C/D, or full answer text matching one of the options")
			
			# Debug: Show cleaned state
			print(f"\n{'='*60}")
			print("AFTER CLEANING:")
			print(f"Final shape: {df.shape}")
			print(f"Null values:\n{df.isnull().sum()}")
			print(f"Marks range: {df['marks'].min()} - {df['marks'].max()}")
			print(f"Unique answers: {df['ans'].unique()}")
			print(f"First 3 rows:\n{df.head(3)}")
			print(f"{'='*60}\n")
			
		except ValueError as ve:
			print(f"❌ CSV VALIDATION ERROR: {str(ve)}")
			flash(str(ve), 'danger')
			return redirect(url_for('create_test'))
		except Exception as e:
			print(f"❌ CSV PROCESSING ERROR: {str(e)}")
			flash(f'Error processing CSV: {str(e)}', 'danger')
			return redirect(url_for('create_test'))
		
		# CRITICAL: Prevent empty dataframe insertion
		if df.empty:
			print(f"\n{'='*60}")
			print("❌ CRITICAL ERROR: No valid questions after CSV cleaning!")
			print(f"{'='*60}")
			print("Possible causes:")
			print("  1. All 'Correct Answer' values are in unsupported format")
			print("  2. All questions are empty")
			print("  3. CSV file is corrupted")
			print(f"{'='*60}\n")
			flash('CSV upload failed: No valid questions found. Please check your CSV format. Supported answer formats: A, B, C, D (or a, b, c, d, Option A, Option B, etc.)', 'danger')
			return redirect(url_for('create_test'))
		
		print(f"\n{'='*60}")
		print(f"✅ CSV VALIDATION PASSED")
		print(f"Final shape: {df.shape}")
		print(f"Unique answers: {sorted(df['ans'].unique().tolist())}")
		print(f"Marks range: {df['marks'].min()} - {df['marks'].max()}")
		print(f"{'='*60}\n")
		
		# Insert into database
		cur = mysql.connection.cursor()
		ecc = examcreditscheck()
		if ecc:
			inserted_count = 0
			failed_count = 0
			
			print(f"\n{'='*60}")
			print(f"📝 DATABASE INSERTION STARTED")
			print(f"Total rows to insert: {len(df)}")
			print(f"{'='*60}")
			
			for row in df.index:
				try:
					# Ensure no NaN values in any field
					qid = str(df['qid'][row]).strip() if pd.notna(df['qid'][row]) else f"Q{row+1}"
					q = str(df['q'][row]).strip() if pd.notna(df['q'][row]) else ''
					a = str(df['a'][row]).strip() if pd.notna(df['a'][row]) else ''
					b = str(df['b'][row]).strip() if pd.notna(df['b'][row]) else ''
					c = str(df['c'][row]).strip() if pd.notna(df['c'][row]) else ''
					d = str(df['d'][row]).strip() if pd.notna(df['d'][row]) else ''
					ans = str(df['ans'][row]).strip().lower() if pd.notna(df['ans'][row]) else 'a'
					marks = int(df['marks'][row]) if pd.notna(df['marks'][row]) else 1
								
					# Validate data before insertion
					if not q or not a or not b or not c or not d:
						print(f"  ⚠️ Skipping row {row}: Missing question or option data")
						failed_count += 1
						continue
					
					if ans not in ['a', 'b', 'c', 'd']:
						print(f"  ⚠️ Skipping row {row}: Invalid answer '{ans}'")
						failed_count += 1
						continue
								
					# Insert question
					cur.execute(
						'INSERT INTO questions(test_id,qid,q,a,b,c,d,ans,marks,uid) values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
						(test_id, qid, q, a, b, c, d, ans, marks, session['uid'])
					)
					inserted_count += 1
					
					# Log first 3 and last 1 insertion for verification
					if inserted_count <= 3 or inserted_count == len(df):
						print(f"  ✅ Inserted Q{qid}: Ans={ans}, Marks={marks}")
						
				except Exception as e:
					print(f"  ❌ Error inserting row {row}: {str(e)}")
					failed_count += 1
					continue
							
			mysql.connection.commit()
			print(f"{'='*60}")
			print(f"✅ DATABASE INSERTION COMPLETED")
			print(f"Successfully inserted: {inserted_count} questions")
			print(f"Failed/Skipped: {failed_count} questions")
			print(f"{'='*60}\n")
	
			start_date = form.start_date.data
			end_date = form.end_date.data
			start_time = form.start_time.data
			end_time = form.end_time.data
			start_date_time = str(start_date) + " " + str(start_time)
			end_date_time = str(end_date) + " " + str(end_time)
			neg_mark = int(form.neg_mark.data) if form.neg_mark.data else 0
			calc = int(form.calc.data) if form.calc.data else 0
			duration = int(form.duration.data)*60
			password = form.password.data
			subject = form.subject.data
			topic = form.topic.data
			proctor_type = form.proctor_type.data
			cur.execute('INSERT INTO teachers (email, test_id, test_type, start, end, duration, show_ans, password, subject, topic, neg_marks, calc,proctoring_type, uid) values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
			(dict(session)['email'], test_id, "objective", start_date_time, end_date_time, duration, 1, password, subject, topic, neg_mark, calc, proctor_type, session['uid']))
			mysql.connection.commit()
			cur.execute('UPDATE users SET examcredits = examcredits-1 where email = %s and uid = %s', (session['email'],session['uid']))
			mysql.connection.commit()
			cur.close()
			flash(f'Exam created successfully! Exam ID: {test_id} | Questions: {inserted_count}', 'success')
			return redirect(url_for('professor_index'))
		else:
			flash("No exam credits points are found! Please pay it!")
			return redirect(url_for('professor_index'))
	return render_template('create_test.html' , form = form)

class PracUploadForm(FlaskForm):
	subject = StringField('Subject')
	topic = StringField('Topic')
	questionprac = StringField('Question')
	marksprac = IntegerField('Marks')
	start_date = DateField('Start Date')
	start_time = TimeField('Start Time', default=datetime.utcnow()+timedelta(hours=5.5))
	end_date = DateField('End Date')
	end_time = TimeField('End Time', default=datetime.utcnow()+timedelta(hours=5.5))
	duration = IntegerField('Duration(in min)')
	compiler = SelectField(u'Compiler/Interpreter', choices=[('11', 'C'), ('27', 'C#'), ('1', 'C++'),('114', 'Go'),('10', 'Java'),('47', 'Kotlin'),('56', 'Node.js'),
	('43', 'Objective-C'),('29', 'PHP'),('54', 'Perl-6'),('116', 'Python 3x'),('117', 'R'),('17', 'Ruby'),('93', 'Rust'),('52', 'SQLite-queries'),('40', 'SQLite-schema'),
	('39', 'Scala'),('85', 'Swift'),('57', 'TypeScript')])
	password = PasswordField('Exam Password', [validators.Length(min=3, max=10)])
	proctor_type = RadioField('Proctoring Type', choices=[('0','Automatic Monitoring'),('1','Live Monitoring')])

	def validate_end_date(form, field):
		if field.data < form.start_date.data:
			raise ValidationError("End date must not be earlier than start date.")
	
	def validate_end_time(form, field):
		start_date_time = datetime.strptime(str(form.start_date.data) + " " + str(form.start_time.data),"%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%d %H:%M")
		end_date_time = datetime.strptime(str(form.end_date.data) + " " + str(field.data),"%Y-%m-%d %H:%M:%S").strftime("%Y-%m-%d %H:%M")
		if start_date_time >= end_date_time:
			raise ValidationError("End date time must not be earlier/equal than start date time")
	
	def validate_start_date(form, field):
		if datetime.strptime(str(form.start_date.data) + " " + str(form.start_time.data),"%Y-%m-%d %H:%M:%S") < datetime.now():
			raise ValidationError("Start date and time must not be earlier than current")

@app.route('/create_test_pqa', methods = ['GET', 'POST'])
@user_role_professor
def create_test_pqa():
	form = PracUploadForm()
	if request.method == 'POST' and form.validate_on_submit():
		test_id = generate_slug(2)
		ecc = examcreditscheck()
		print(ecc)
		if ecc:
			test_id = generate_slug(2)
			compiler = form.compiler.data
			
			cur = mysql.connection.cursor()
			
			# Handle AI-generated questions if present
			ai_data = request.form.get('ai_questions_data')
			if ai_data and ai_data.strip():
				import io
				import csv
				f = io.StringIO(ai_data.strip())
				reader = csv.DictReader(f)
				qid_counter = 1
				for row in reader:
					q_text = row.get('Question', '').strip()
					m_val = int(row.get('Marks', 10))
					if q_text:
						cur.execute('INSERT INTO practicalqa(test_id,qid,q,compiler,marks,uid) values(%s,%s,%s,%s,%s,%s)', 
									(test_id, qid_counter, q_text, compiler, m_val, session['uid']))
						qid_counter += 1
			else:
				# Single manual question fallback
				questionprac = form.questionprac.data
				marksprac = int(form.marksprac.data)
				cur.execute('INSERT INTO practicalqa(test_id,qid,q,compiler,marks,uid) values(%s,%s,%s,%s,%s,%s)', (test_id, 1, questionprac, compiler, marksprac, session['uid']))
			
			mysql.connection.commit()
			start_date = form.start_date.data
			end_date = form.end_date.data
			start_time = form.start_time.data
			end_time = form.end_time.data
			start_date_time = str(start_date) + " " + str(start_time)
			end_date_time = str(end_date) + " " + str(end_time)
			duration = int(form.duration.data)*60
			password = form.password.data
			subject = form.subject.data
			topic = form.topic.data
			proctor_type = form.proctor_type.data
			cur.execute('INSERT INTO teachers (email, test_id, test_type, start, end, duration, show_ans, password, subject, topic, neg_marks, calc, proctoring_type, uid) values(%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)',
				(dict(session)['email'], test_id, "practical", start_date_time, end_date_time, duration, 0, password, subject, topic, 0, 0, proctor_type, session['uid']))
			mysql.connection.commit()
			cur.execute('UPDATE users SET examcredits = examcredits-1 where email = %s and uid = %s', (session['email'],session['uid']))
			mysql.connection.commit()
			cur.close()
			flash(f'Exam ID: {test_id}', 'success')
			return redirect(url_for('professor_index'))
		else:
			flash("No exam credits points are found! Please pay it!")
			return redirect(url_for('professor_index'))	
	return render_template('create_prac_qa.html' , form = form)

@app.route('/deltidlist', methods=['GET'])
@user_role_professor
def deltidlist():
	cur = mysql.connection.cursor()
	results = cur.execute('SELECT * from teachers where email = %s and uid = %s', (session['email'], session['uid']))
	if results > 0:
		cresults = cur.fetchall()
		now = datetime.now()
		now = now.strftime("%Y-%m-%d %H:%M:%S")
		now = datetime.strptime(now,"%Y-%m-%d %H:%M:%S")
		testids = []
		for a in cresults:
			if datetime.strptime(str(a['start']),"%Y-%m-%d %H:%M:%S") > now:
				testids.append(a['test_id'])
		cur.close()
		return render_template("deltidlist.html", cresults = testids)
	else:
		return render_template("deltidlist.html", cresults = None)

@app.route('/deldispques', methods=['GET','POST'])
@user_role_professor
def deldispques():
	if request.method == 'POST':
		tidoption = request.form['choosetid']
		et = examtypecheck(tidoption)
		if et['test_type'] == "objective":
			cur = mysql.connection.cursor()
			cur.execute('SELECT * from questions where test_id = %s and uid = %s', (tidoption,session['uid']))
			callresults = cur.fetchall()
			cur.close()
			return render_template("deldispques.html", callresults = callresults, tid = tidoption)
		elif et['test_type'] == "subjective":
			cur = mysql.connection.cursor()
			cur.execute('SELECT * from longqa where test_id = %s and uid = %s', (tidoption,session['uid']))
			callresults = cur.fetchall()
			cur.close()
			return render_template("deldispquesLQA.html", callresults = callresults, tid = tidoption)
		elif et['test_type'] == "practical":
			cur = mysql.connection.cursor()
			cur.execute('SELECT * from practicalqa where test_id = %s and uid = %s', (tidoption,session['uid']))
			callresults = cur.fetchall()
			cur.close()
			return render_template("deldispquesPQA.html", callresults = callresults, tid = tidoption)
		else:
			flash("Some Error Occured!")
			return redirect(url_for('/deltidlist'))

@app.route('/delete_questions/<testid>', methods=['GET', 'POST'])
@user_role_professor
def delete_questions(testid):
	et = examtypecheck(testid)
	if et['test_type'] == "objective":
		cur = mysql.connection.cursor()
		msg = '' 
		if request.method == 'POST':
			testqdel = request.json['qids']
			if testqdel:
				if ',' in testqdel:
					testqdel = testqdel.split(',')
					for getid in testqdel:
						cur.execute('DELETE FROM questions WHERE test_id = %s and qid =%s and uid = %s', (testid,getid,session['uid']))
						mysql.connection.commit()
					resp = jsonify('<span style=\'color:green;\'>Questions deleted successfully</span>')
					resp.status_code = 200
					return resp
				else:
					cur.execute('DELETE FROM questions WHERE test_id = %s and qid =%s and uid = %s', (testid,testqdel,session['uid']))
					mysql.connection.commit()
					resp = jsonify('<span style=\'color:green;\'>Questions deleted successfully</span>')
					resp.status_code = 200
					return resp
	elif et['test_type'] == "subjective":
		cur = mysql.connection.cursor()
		msg = '' 
		if request.method == 'POST':
			testqdel = request.json['qids']
			if testqdel:
				if ',' in testqdel:
					testqdel = testqdel.split(',')
					for getid in testqdel:
						cur.execute('DELETE FROM longqa WHERE test_id = %s and qid =%s and uid = %s', (testid,getid,session['uid']))
						mysql.connection.commit()
					resp = jsonify('<span style=\'color:green;\'>Questions deleted successfully</span>')
					resp.status_code = 200
					return resp
				else:
					cur.execute('DELETE FROM longqa WHERE test_id = %s and qid =%s and uid = %s', (testid,testqdel,session['uid']))
					mysql.connection.commit()
					resp = jsonify('<span style=\'color:green;\'>Questions deleted successfully</span>')
					resp.status_code = 200
					return resp
	elif et['test_type'] == "practical":
		cur = mysql.connection.cursor()
		msg = '' 
		if request.method == 'POST':
			testqdel = request.json['qids']
			if testqdel:
				if ',' in testqdel:
					testqdel = testqdel.split(',')
					for getid in testqdel:
						cur.execute('DELETE FROM practicalqa WHERE test_id = %s and qid =%s and uid = %s', (testid,getid,session['uid']))
						mysql.connection.commit()
					resp = jsonify('<span style=\'color:green;\'>Questions deleted successfully</span>')
					resp.status_code = 200
					return resp
			else:
				cur.execute('DELETE FROM questions WHERE test_id = %s and qid =%s and uid = %s', (testid,testqdel,session['uid']))
				mysql.connection.commit()
				resp = jsonify('<span style=\'color:green;\'>Questions deleted successfully</span>')
				resp.status_code = 200
				return resp
	else:
		flash("Some Error Occured!")
		return redirect(url_for('/deltidlist'))

@app.route('/<testid>/<qid>')
@user_role_professor
def del_qid(testid, qid):
	cur = mysql.connection.cursor()
	results = cur.execute('DELETE FROM questions where test_id = %s and qid = %s and uid = %s', (testid,qid,session['uid']))
	mysql.connection.commit()
	if results>0:
		msg="Deleted successfully"
		flash('Deleted successfully.', 'success')
		cur.close()
		return render_template("deldispques.html", success=msg)
	else:
		return redirect(url_for('/deldispques'))

@app.route('/updatetidlist', methods=['GET'])
@user_role_professor
def updatetidlist():
	cur = mysql.connection.cursor()
	results = cur.execute('SELECT * from teachers where email = %s and uid = %s', (session['email'],session['uid']))
	if results > 0:
		cresults = cur.fetchall()
		now = datetime.now()
		now = now.strftime("%Y-%m-%d %H:%M:%S")
		now = datetime.strptime(now,"%Y-%m-%d %H:%M:%S")
		testids = []
		for a in cresults:
			if datetime.strptime(str(a['start']),"%Y-%m-%d %H:%M:%S") > now:
				testids.append(a['test_id'])
		cur.close()
		return render_template("updatetidlist.html", cresults = testids)
	else:
		return render_template("updatetidlist.html", cresults = None)

@app.route('/updatedispques', methods=['GET','POST'])
@user_role_professor
def updatedispques():
	if request.method == 'POST':
		tidoption = request.form['choosetid']
		et = examtypecheck(tidoption)
		if et['test_type'] == "objective":
			cur = mysql.connection.cursor()
			cur.execute('SELECT * from questions where test_id = %s and uid = %s', (tidoption,session['uid']))
			callresults = cur.fetchall()
			cur.close()
			return render_template("updatedispques.html", callresults = callresults)
		elif et['test_type'] == "subjective":
			cur = mysql.connection.cursor()
			cur.execute('SELECT * from longqa where test_id = %s and uid = %s', (tidoption,session['uid']))
			callresults = cur.fetchall()
			cur.close()
			return render_template("updatedispquesLQA.html", callresults = callresults)
		elif et['test_type'] == "practical":
			cur = mysql.connection.cursor()
			cur.execute('SELECT * from practicalqa where test_id = %s and uid = %s', (tidoption,session['uid']))
			callresults = cur.fetchall()
			cur.close()
			return render_template("updatedispquesPQA.html", callresults = callresults)
		else:
			flash('Error Occured!')
			return redirect(url_for('updatetidlist'))

@app.route('/update/<testid>/<qid>', methods=['GET','POST'])
@user_role_professor
def update_quiz(testid, qid):
	if request.method == 'GET':
		cur = mysql.connection.cursor()
		cur.execute('SELECT * FROM questions where test_id = %s and qid =%s and uid = %s', (testid,qid,session['uid']))
		uresults = cur.fetchall()
		mysql.connection.commit()
		return render_template("updateQuestions.html", uresults=uresults)
	if request.method == 'POST':
		ques = request.form['ques']
		ao = request.form['ao']
		bo = request.form['bo']
		co = request.form['co']
		do = request.form['do']
		anso = request.form['anso']
		markso = request.form['mko']
		cur = mysql.connection.cursor()
		cur.execute('UPDATE questions SET q = %s, a = %s, b = %s, c = %s, d = %s, ans = %s, marks = %s where test_id = %s and qid = %s and uid = %s', (ques,ao,bo,co,do,anso,markso,testid,qid,session['uid']))
		cur.connection.commit()
		flash('Updated successfully.', 'success')
		cur.close()
		return redirect(url_for('updatetidlist'))
	else:
		flash('ERROR  OCCURED.', 'error')
		return redirect(url_for('updatetidlist'))

@app.route('/updateLQA/<testid>/<qid>', methods=['GET','POST'])
@user_role_professor
def update_lqa(testid, qid):
	if request.method == 'GET':
		cur = mysql.connection.cursor()
		cur.execute('SELECT * FROM longqa where test_id = %s and qid =%s and uid = %s', (testid,qid,session['uid']))
		uresults = cur.fetchall()
		mysql.connection.commit()
		return render_template("updateQuestionsLQA.html", uresults=uresults)
	if request.method == 'POST':
		ques = request.form['ques']
		markso = request.form['mko']
		cur = mysql.connection.cursor()
		cur.execute('UPDATE longqa SET q = %s, marks = %s where test_id = %s and qid = %s and uid = %s', (ques,markso,testid,qid,session['uid']))
		cur.connection.commit()
		flash('Updated successfully.', 'success')
		cur.close()
		return redirect(url_for('updatetidlist'))
	else:
		flash('ERROR  OCCURED.', 'error')
		return redirect(url_for('updatetidlist'))

@app.route('/updatePQA/<testid>/<qid>', methods=['GET','POST'])
@user_role_professor
def update_PQA(testid, qid):
	if request.method == 'GET':
		cur = mysql.connection.cursor()
		cur.execute('SELECT * FROM practicalqa where test_id = %s and qid =%s and uid = %s', (testid,qid,session['uid']))
		uresults = cur.fetchall()
		mysql.connection.commit()
		return render_template("updateQuestionsPQA.html", uresults=uresults)
	if request.method == 'POST':
		ques = request.form['ques']
		markso = request.form['mko']
		cur = mysql.connection.cursor()
		cur.execute('UPDATE practicalqa SET q = %s, marks = %s where test_id = %s and qid = %s and uid = %s', (ques,markso,testid,qid,session['uid']))
		cur.connection.commit()
		flash('Updated successfully.', 'success')
		cur.close()
		return redirect(url_for('updatetidlist'))
	else:
		flash('ERROR  OCCURED.', 'error')
		return redirect(url_for('updatetidlist'))

@app.route('/viewquestions', methods=['GET'])
@user_role_professor
def viewquestions():
	cur = mysql.connection.cursor()
	results = cur.execute('SELECT test_id from teachers where email = %s and uid = %s', (session['email'],session['uid']))
	if results > 0:
		cresults = cur.fetchall()
		cur.close()
		return render_template("viewquestions.html", cresults = cresults)
	else:
		return render_template("viewquestions.html", cresults = None)

def examtypecheck(tidoption):
	cur = mysql.connection.cursor()
	cur.execute('SELECT test_type from teachers where test_id = %s and email = %s and uid = %s', (tidoption,session['email'],session['uid']))
	callresults = cur.fetchone()
	cur.close()
	return callresults

@app.route('/displayquestions', methods=['GET','POST'])
@user_role_professor
def displayquestions():
	if request.method == 'POST':
		tidoption = request.form['choosetid']
		et = examtypecheck(tidoption)
		if et['test_type'] == "objective":
			cur = mysql.connection.cursor()
			cur.execute('SELECT * from questions where test_id = %s and uid = %s', (tidoption,session['uid']))
			callresults = cur.fetchall()
			cur.close()
			return render_template("displayquestions.html", callresults = callresults)
		elif et['test_type'] == "subjective":
			cur = mysql.connection.cursor()
			cur.execute('SELECT * from longqa where test_id = %s and uid = %s', (tidoption,session['uid']))
			callresults = cur.fetchall()
			cur.close()
			return render_template("displayquestionslong.html", callresults = callresults)
		elif et['test_type'] == "practical":
			cur = mysql.connection.cursor()
			cur.execute('SELECT * from practicalqa where test_id = %s and uid = %s', (tidoption,session['uid']))
			callresults = cur.fetchall()
			cur.close()
			return render_template("displayquestionspractical.html", callresults = callresults)

@app.route('/viewstudentslogs', methods=['GET'])
@user_role_professor
def viewstudentslogs():
	cur = mysql.connection.cursor()
	results = cur.execute('SELECT test_id from teachers where email = %s and uid = %s and proctoring_type = 0', (session['email'], session['uid']))
	if results > 0:
		cresults = cur.fetchall()
		cur.close()
		return render_template("viewstudentslogs.html", cresults = cresults)
	else:
		return render_template("viewstudentslogs.html", cresults = None)

@app.route('/insertmarkstid', methods=['GET'])
@user_role_professor
def insertmarkstid():
	cur = mysql.connection.cursor()
	results = cur.execute('SELECT * from teachers where show_ans = 0 and email = %s and uid = %s and (test_type = %s or test_type = %s)', (session['email'], session['uid'],"subjective","practical"))
	if results > 0:
		cresults = cur.fetchall()
		now = datetime.now()
		now = now.strftime("%Y-%m-%d %H:%M:%S")
		now = datetime.strptime(now,"%Y-%m-%d %H:%M:%S")
		testids = []
		for a in cresults:
			if datetime.strptime(str(a['end']),"%Y-%m-%d %H:%M:%S") < now:
				testids.append(a['test_id'])
		cur.close()
		return render_template("insertmarkstid.html", cresults = testids)
	else:
		return render_template("insertmarkstid.html", cresults = None)

@app.route('/displaystudentsdetails', methods=['GET','POST'])
@user_role_professor
def displaystudentsdetails():
	if request.method == 'POST':
		tidoption = request.form['choosetid']
		cur = mysql.connection.cursor()
		cur.execute('SELECT DISTINCT email,test_id from proctoring_log where test_id = %s', [tidoption])
		callresults = cur.fetchall()
		cur.close()
		return render_template("displaystudentsdetails.html", callresults = callresults)

@app.route('/insertmarksdetails', methods=['GET','POST'])
@user_role_professor
def insertmarksdetails():
	if request.method == 'POST':
		tidoption = request.form['choosetid']
		et = examtypecheck(tidoption)
		if et['test_type'] == "subjective":
			cur = mysql.connection.cursor()
			cur.execute('SELECT DISTINCT email,test_id from longtest where test_id = %s', [tidoption])
			callresults = cur.fetchall()
			cur.close()
			return render_template("subdispstudentsdetails.html", callresults = callresults)
		elif et['test_type'] == "practical":
			cur = mysql.connection.cursor()
			cur.execute('SELECT DISTINCT email,test_id from practicaltest where test_id = %s', [tidoption])
			callresults = cur.fetchall()
			cur.close()
			return render_template("pracdispstudentsdetails.html", callresults = callresults)
		else:
			flash("Some Error was occured!",'error')
			return redirect(url_for('insertmarkstid'))

@app.route('/insertsubmarks/<testid>/<email>', methods=['GET','POST'])
@user_role_professor
def insertsubmarks(testid,email):
	if request.method == "GET":
		cur = mysql.connection.cursor()
		cur.execute('SELECT l.email as email, l.marks as inputmarks, l.test_id as test_id, l.qid as qid, l.ans as ans, lqa.marks as marks, l.uid as uid, lqa.q as q  from longtest l, longqa lqa where l.test_id = %s and l.email = %s and l.test_id = lqa.test_id and l.qid = lqa.qid ORDER BY qid ASC', (testid, email))
		callresults = cur.fetchall()
		cur.close()
		return render_template("insertsubmarks.html", callresults = callresults)
	if request.method == "POST":
		cur = mysql.connection.cursor()
		results1 = cur.execute('SELECT COUNT(qid) from longtest where test_id = %s and email = %s',(testid, email))
		results1 = cur.fetchone()
		cur.close()
		for sa in range(1,results1['COUNT(qid)']+1):
			marksByProfessor = request.form[str(sa)]
			cur = mysql.connection.cursor()
			cur.execute('UPDATE longtest SET marks = %s WHERE test_id = %s and email = %s and qid = %s', (marksByProfessor, testid, email, sa))
			mysql.connection.commit()
		cur.close()
		flash('Marks Entered Sucessfully!', 'success')
		return redirect(url_for('insertmarkstid'))

@app.route('/insertpracmarks/<testid>/<email>', methods=['GET','POST'])
@user_role_professor
def insertpracmarks(testid,email):
	if request.method == "GET":
		cur = mysql.connection.cursor()
		cur.execute('SELECT l.email as email, l.marks as inputmarks, l.test_id as test_id, l.qid as qid, l.code as code, l.input as input, l.executed as executed, lqa.marks as marks, l.uid as uid, lqa.q as q  from practicaltest l, practicalqa lqa where l.test_id = %s and l.email = %s and l.test_id = lqa.test_id and l.qid = lqa.qid ORDER BY qid ASC', (testid, email))
		callresults = cur.fetchall()
		cur.close()
		return render_template("insertpracmarks.html", callresults = callresults)
	if request.method == "POST":
		cur = mysql.connection.cursor()
		results1 = cur.execute('SELECT COUNT(qid) from practicaltest where test_id = %s and email = %s',(testid, email))
		results1 = cur.fetchone()
		cur.close()
		for sa in range(1,results1['COUNT(qid)']+1):
			marksByProfessor = request.form[str(sa)]
			cur = mysql.connection.cursor()
			cur.execute('UPDATE practicaltest SET marks = %s WHERE test_id = %s and email = %s and qid = %s', (marksByProfessor, testid, email, sa))
			mysql.connection.commit()
		cur.close()
		flash('Marks Entered Sucessfully!', 'success')
		return redirect(url_for('insertmarkstid'))

def displaywinstudentslogs(testid,email):
	cur = mysql.connection.cursor()
	cur.execute('SELECT * from window_estimation_log where test_id = %s and email = %s and window_event = 1', (testid, email))
	callresults = cur.fetchall()
	cur.close()
	return callresults

def countwinstudentslogs(testid,email):
	cur = mysql.connection.cursor()
	cur.execute('SELECT COUNT(*) as wincount from window_estimation_log where test_id = %s and email = %s and window_event = 1', (testid, email))
	callresults = cur.fetchall()
	cur.close()
	winc = [i['wincount'] for i in callresults]
	return winc

def countMobStudentslogs(testid,email):
	cur = mysql.connection.cursor()
	cur.execute('SELECT COUNT(*) as mobcount from proctoring_log where test_id = %s and email = %s and phone_detection = 1', (testid, email))
	callresults = cur.fetchall()
	cur.close()
	mobc = [i['mobcount'] for i in callresults]
	return mobc

def countMTOPstudentslogs(testid,email):
	cur = mysql.connection.cursor()
	cur.execute('SELECT COUNT(*) as percount from proctoring_log where test_id = %s and email = %s and person_status = 1', (testid, email))
	callresults = cur.fetchall()
	cur.close()
	perc = [i['percount'] for i in callresults]
	return perc

def countMTOPstudentslogs(testid,email):
	cur = mysql.connection.cursor()
	cur.execute('SELECT COUNT(*) as percount from proctoring_log where test_id = %s and email = %s and person_status = 1', (testid, email))
	callresults = cur.fetchall()
	cur.close()
	perc = [i['percount'] for i in callresults]
	return perc

def countTotalstudentslogs(testid,email):
	cur = mysql.connection.cursor()
	cur.execute('SELECT COUNT(*) as total from proctoring_log where test_id = %s and email = %s', (testid, email))
	callresults = cur.fetchall()
	cur.close()
	tot = [i['total'] for i in callresults]
	return tot

@app.route('/studentmonitoringstats/<testid>/<email>', methods=['GET','POST'])
@user_role_professor
def studentmonitoringstats(testid,email):
	return render_template("stat_student_monitoring.html", testid = testid, email = email)

@app.route('/ajaxstudentmonitoringstats/<testid>/<email>', methods=['GET','POST'])
@user_role_professor
def ajaxstudentmonitoringstats(testid,email):
	win = countwinstudentslogs(testid,email)
	mob = countMobStudentslogs(testid,email)
	per = countMTOPstudentslogs(testid,email)
	tot = countTotalstudentslogs(testid,email)
	return jsonify({"win":win,"mob":mob,"per":per,"tot":tot})

@app.route('/displaystudentslogs/<testid>/<email>', methods=['GET','POST'])
@user_role_professor
def displaystudentslogs(testid,email):
	cur = mysql.connection.cursor()
	cur.execute('SELECT * from proctoring_log where test_id = %s and email = %s', (testid, email))
	callresults = cur.fetchall()
	cur.close()
	return render_template("displaystudentslogs.html", testid = testid, email = email, callresults = callresults)

@app.route('/mobdisplaystudentslogs/<testid>/<email>', methods=['GET','POST'])
@user_role_professor
def mobdisplaystudentslogs(testid,email):
	cur = mysql.connection.cursor()
	cur.execute('SELECT * from proctoring_log where test_id = %s and email = %s and phone_detection = 1', (testid, email))
	callresults = cur.fetchall()
	cur.close()
	return render_template("mobdisplaystudentslogs.html", testid = testid, email = email, callresults = callresults)

@app.route('/persondisplaystudentslogs/<testid>/<email>', methods=['GET','POST'])
@user_role_professor
def persondisplaystudentslogs(testid,email):
	cur = mysql.connection.cursor()
	cur.execute('SELECT * from proctoring_log where test_id = %s and email = %s and person_status = 1', (testid, email))
	callresults = cur.fetchall()
	cur.close()
	return render_template("persondisplaystudentslogs.html",testid = testid, email = email, callresults = callresults)

@app.route('/audiodisplaystudentslogs/<testid>/<email>', methods=['GET','POST'])
@user_role_professor
def audiodisplaystudentslogs(testid,email):
	cur = mysql.connection.cursor()
	cur.execute('SELECT * from proctoring_log where test_id = %s and email = %s', (testid, email))
	callresults = cur.fetchall()
	cur.close()
	return render_template("audiodisplaystudentslogs.html", testid = testid, email = email, callresults = callresults)

@app.route('/wineventstudentslogs/<testid>/<email>', methods=['GET','POST'])
@user_role_professor
def wineventstudentslogs(testid,email):
	callresults = displaywinstudentslogs(testid,email)
	return render_template("wineventstudentlog.html", testid = testid, email = email, callresults = callresults)

@app.route('/<email>/<testid>/share_details', methods=['GET','POST'])
@user_role_professor
def share_details(testid,email):
	cur = mysql.connection.cursor()
	cur.execute('SELECT * from teachers where test_id = %s and email = %s', (testid, email))
	callresults = cur.fetchall()
	cur.close()
	return render_template("share_details.html", callresults = callresults)

@app.route('/share_details_emails', methods=['GET','POST'])
@user_role_professor
def share_details_emails():
	if request.method == 'POST':
		tid = request.form['tid']
		subject = request.form['subject']
		topic = request.form['topic']
		duration = request.form['duration']
		start = request.form['start']
		end = request.form['end']
		password = request.form['password']
		neg_marks = request.form['neg_marks']
		calc = request.form['calc']
		emailssharelist = request.form['emailssharelist']
		msg1 = Message('EXAM DETAILS - MyProctor.ai', sender = sender, recipients = [emailssharelist])
		msg1.body = " ".join(["EXAM-ID:", tid, "SUBJECT:", subject, "TOPIC:", topic, "DURATION:", duration, "START", start, "END", end, "PASSWORD", password, "NEGATIVE MARKS in %:", neg_marks,"CALCULATOR ALLOWED:",calc ]) 
		mail.send(msg1)
		flash('Emails sended sucessfully!', 'success')
	return render_template('share_details.html')

@app.route("/publish-results-testid", methods=['GET','POST'])
@user_role_professor
def publish_results_testid():
	cur = mysql.connection.cursor()
	results = cur.execute('SELECT * from teachers where test_type != %s AND show_ans = 0 AND email = %s AND uid = %s', ("objectve", session['email'], session['uid']))
	if results > 0:
		cresults = cur.fetchall()
		now = datetime.now()
		now = now.strftime("%Y-%m-%d %H:%M:%S")
		now = datetime.strptime(now,"%Y-%m-%d %H:%M:%S")
		testids = []
		for a in cresults:
			if datetime.strptime(str(a['end']),"%Y-%m-%d %H:%M:%S") < now:
				testids.append(a['test_id'])
		cur.close()
		return render_template("publish_results_testid.html", cresults = testids)
	else:
		return render_template("publish_results_testid.html", cresults = None)

@app.route('/viewresults', methods=['GET','POST'])
@user_role_professor
def viewresults():
	if request.method == 'POST':
		tidoption = request.form['choosetid']
		et = examtypecheck(tidoption)
		if et['test_type'] == "subjective":
			cur = mysql.connection.cursor()
			# FIXED: Use MAX() for email to comply with ONLY_FULL_GROUP_BY
			cur.execute('SELECT SUM(marks) as marks, MAX(email) as email from longtest where test_id = %s group by email', ([tidoption]))
			callresults = cur.fetchall()
			cur.close()
			return render_template("publish_viewresults.html", callresults = callresults, tid = tidoption)
		elif et['test_type'] == "practical":
			cur = mysql.connection.cursor()
			# FIXED: Use MAX() for email to comply with ONLY_FULL_GROUP_BY
			cur.execute('SELECT SUM(marks) as marks, MAX(email) as email from practicaltest where test_id = %s group by email', ([tidoption]))
			callresults = cur.fetchall()
			cur.close()
			return render_template("publish_viewresults.html", callresults = callresults, tid = tidoption)
		else:
			flash("Some Error Occured!")
			return redirect(url_for('publish-results-testid'))

@app.route('/publish_results', methods=['GET','POST'])
@user_role_professor
def publish_results():
	if request.method == 'POST':
		tidoption = request.form['testidsp']
		cur = mysql.connection.cursor()
		cur.execute('UPDATE teachers set show_ans = 1 where test_id = %s', ([tidoption]))
		mysql.connection.commit()
		cur.close()
		flash("Results published sucessfully!")
		return redirect(url_for('professor_index'))

@app.route('/test_update_time', methods=['GET','POST'])
@user_role_student
def test_update_time():
	if request.method == 'POST':
		cur = mysql.connection.cursor()
		time_left = request.form['time']
		testid = request.form['testid']
		cur.execute('UPDATE studentTestInfo set time_left=SEC_TO_TIME(%s) where test_id = %s and email = %s and uid = %s and completed=0', (time_left, testid, session['email'], session['uid']))
		mysql.connection.commit()
		t1 = cur.rowcount
		cur.close()
		if t1 > 0:
			return "time recorded updated"
		else:
			cur = mysql.connection.cursor()
			cur.execute('INSERT into studentTestInfo (email, test_id,time_left,uid) values(%s,%s,SEC_TO_TIME(%s),%s)', (session['email'], testid, time_left, session['uid']))
			t2 = mysql.connection.commit()
			t2 = cur.rowcount
			cur.close()
			if t2 > 0:
				return "time recorded inserted"
			else:
				return "time error"

@app.route("/give-test", methods = ['GET', 'POST'])
@user_role_student
def give_test():
	global duration, marked_ans, calc, subject, topic, proctortype
	form = TestForm(request.form)
	if request.method == 'POST' and form.validate():
		test_id = form.test_id.data
		password_candidate = form.password.data
		imgdata1 = form.img_hidden_form.data
		cur1 = mysql.connection.cursor()
		results1 = cur1.execute('SELECT user_image from users where email = %s and user_type = %s ', (session['email'],'student'))
		if results1 > 0:
			cresults = cur1.fetchone()
			imgdata2 = cresults['user_image']
			cur1.close()
			nparr1 = np.frombuffer(base64.b64decode(imgdata1), np.uint8)
			nparr2 = np.frombuffer(base64.b64decode(imgdata2), np.uint8)
			image1 = cv2.imdecode(nparr1, cv2.COLOR_BGR2GRAY)
			image2 = cv2.imdecode(nparr2, cv2.COLOR_BGR2GRAY)
			img_result  = DeepFace.verify(image1, image2, enforce_detection = False)
			if img_result["verified"] == True:
				cur = mysql.connection.cursor()
				results = cur.execute('SELECT * from teachers where test_id = %s', [test_id])
				if results > 0:
					data = cur.fetchone()
					password = data['password']
					duration = data['duration']
					calc = data['calc']
					subject = data['subject']
					topic = data['topic']
					start = data['start']
					start = str(start)
					end = data['end']
					end = str(end)
					proctortype = data['proctoring_type']
					if password == password_candidate:
						now = datetime.now()
						now = now.strftime("%Y-%m-%d %H:%M:%S")
						now = datetime.strptime(now,"%Y-%m-%d %H:%M:%S")
						if datetime.strptime(start,"%Y-%m-%d %H:%M:%S") < now and datetime.strptime(end,"%Y-%m-%d %H:%M:%S") > now:
							results = cur.execute('SELECT time_to_sec(time_left) as time_left,completed from studentTestInfo where email = %s and test_id = %s', (session['email'], test_id))
							if results > 0:
								results = cur.fetchone()
								is_completed = results['completed']
								if is_completed == 0:
									time_left = results['time_left']
									if time_left <= duration:
										duration = time_left
										results = cur.execute('SELECT qid , ans from students where email = %s and test_id = %s and uid = %s', (session['email'], test_id, session['uid']))
										marked_ans = {}
										if results > 0:
											results = cur.fetchall()
											for row in results:
												print(row['qid'])
												qiddb = ""+row['qid']
												print(qiddb)
												marked_ans[qiddb] = row['ans']
											marked_ans = json.dumps(marked_ans)
								else:
									flash('Exam already given', 'success')
									return redirect(url_for('give_test'))
							else:
								cur.execute('INSERT into studentTestInfo (email, test_id,time_left,uid) values(%s,%s,SEC_TO_TIME(%s),%s)', (session['email'], test_id, duration, session['uid']))
								mysql.connection.commit()
								results = cur.execute('SELECT time_to_sec(time_left) as time_left,completed from studentTestInfo where email = %s and test_id = %s and uid = %s', (session['email'], test_id, session['uid']))
								if results > 0:
									results = cur.fetchone()
									is_completed = results['completed']
									if is_completed == 0:
										time_left = results['time_left']
										if time_left <= duration:
											duration = time_left
											results = cur.execute('SELECT * from students where email = %s and test_id = %s and uid = %s', (session['email'], test_id, session['uid']))
											marked_ans = {}
											if results > 0:
												results = cur.fetchall()
												for row in results:
													marked_ans[row['qid']] = row['ans']
												marked_ans = json.dumps(marked_ans)
						else:
							if datetime.strptime(start,"%Y-%m-%d %H:%M:%S") > now:
								flash(f'Exam start time is {start}', 'danger')
							else:
								flash(f'Exam has ended', 'danger')
							return redirect(url_for('give_test'))
						return redirect(url_for('test' , testid = test_id))
					else:
						flash('Invalid password', 'danger')
						return redirect(url_for('give_test'))
				flash('Invalid testid', 'danger')
				return redirect(url_for('give_test'))
				cur.close()
			else:
				flash('Image not Verified', 'danger')
				return redirect(url_for('give_test'))
	return render_template('give_test.html', form = form)

@app.route('/give-test/<testid>', methods=['GET','POST'])
@user_role_student
def test(testid):
	cur = mysql.connection.cursor()
	cur.execute('SELECT test_type from teachers where test_id = %s ', [testid])
	callresults = cur.fetchone()
	cur.close()
	if callresults['test_type'] == "objective":
		global duration, marked_ans, calc, subject, topic, proctortype
		if request.method == 'GET':
			try:
				data = {'duration': duration, 'marks': '', 'q': '', 'a': '', 'b':'','c':'','d':'' }
				return render_template('testquiz.html' ,**data, answers=marked_ans, calc=calc, subject=subject, topic=topic, tid=testid, proctortype=proctortype)
			except:
				return redirect(url_for('give_test'))
		else:
			cur = mysql.connection.cursor()
			flag = request.form['flag']
			if flag == 'get':
				num = request.form['no']
				results = cur.execute('SELECT test_id,qid,q,a,b,c,d,ans,marks from questions where test_id = %s and qid =%s',(testid, num))
				if results > 0:
					data = cur.fetchone()
					del data['ans']
					cur.close()
					return json.dumps(data)
			elif flag=='mark':
				qid = request.form['qid']
				ans = request.form['ans']
				cur = mysql.connection.cursor()
				results = cur.execute('SELECT * from students where test_id =%s and qid = %s and email = %s', (testid, qid, session['email']))
				if results > 0:
					cur.execute('UPDATE students set ans = %s where test_id = %s and qid = %s and email = %s', (ans, testid, qid, session['email']))
					mysql.connection.commit()
					cur.close()
				else:
					cur.execute('INSERT INTO students(email,test_id,qid,ans,uid) values(%s,%s,%s,%s,%s)', (session['email'], testid, qid, ans, session['uid']))
					mysql.connection.commit()
					cur.close()
				return json.dumps({'status': 'success'})
			elif flag=='time':
				cur = mysql.connection.cursor()
				time_left = request.form['time']
				try:
					cur.execute('UPDATE studentTestInfo set time_left=SEC_TO_TIME(%s) where test_id = %s and email = %s and uid = %s and completed=0', (time_left, testid, session['email'], session['uid']))
					mysql.connection.commit()
					cur.close()
					return json.dumps({'time':'fired'})
				except:
					cur.close()
					return json.dumps({'time':'error'})
			else:
				cur = mysql.connection.cursor()
				cur.execute('UPDATE studentTestInfo set completed=1,time_left=sec_to_time(0) where test_id = %s and email = %s and uid = %s', (testid, session['email'],session['uid']))
				mysql.connection.commit()
				cur.close()
				flash("Exam submitted successfully", 'info')
				return json.dumps({'sql':'fired'})

	elif callresults['test_type'] == "subjective":
		if request.method == 'GET':
			cur = mysql.connection.cursor()
			cur.execute('SELECT test_id, qid, q, marks from longqa where test_id = %s ORDER BY RAND()',[testid])
			callresults1 = cur.fetchall()
			cur.execute('SELECT time_to_sec(time_left) as duration from studentTestInfo where completed = 0 and test_id = %s and email = %s and uid = %s', (testid, session['email'], session['uid']))
			studentTestInfo = cur.fetchone()
			if studentTestInfo != None:
				duration = studentTestInfo['duration']
				cur.execute('SELECT test_id, subject, topic, proctoring_type from teachers where test_id = %s',[testid])
				testDetails = cur.fetchone()
				subject = testDetails['subject']
				test_id = testDetails['test_id']
				topic = testDetails['topic']
				proctortypes = testDetails['proctoring_type']
				cur.close()
				return render_template("testsubjective.html", callresults = callresults1, subject = subject, duration = duration, test_id = test_id, topic = topic, proctortypes = proctortypes )
			else:
				cur = mysql.connection.cursor()
				cur.execute('SELECT test_id, duration, subject, topic from teachers where test_id = %s',[testid])
				testDetails = cur.fetchone()
				subject = testDetails['subject']
				duration = testDetails['duration']
				test_id = testDetails['test_id']
				topic = testDetails['topic']
				cur.close()
				return render_template("testsubjective.html", callresults = callresults1, subject = subject, duration = duration, test_id = test_id, topic = topic )
		elif request.method == 'POST':
			cur = mysql.connection.cursor()
			test_id = request.form["test_id"]
			cur = mysql.connection.cursor()
			results1 = cur.execute('SELECT COUNT(qid) from longqa where test_id = %s',[testid])
			results1 = cur.fetchone()
			cur.close()
			insertStudentData = None
			for sa in range(1,results1['COUNT(qid)']+1):
				answerByStudent = request.form[str(sa)]
				cur = mysql.connection.cursor()
				insertStudentData = cur.execute('INSERT INTO longtest(email,test_id,qid,ans,uid) values(%s,%s,%s,%s,%s)', (session['email'], testid, sa, answerByStudent, session['uid']))
				mysql.connection.commit()
			else:
				if insertStudentData > 0:
					insertStudentTestInfoData = cur.execute('UPDATE studentTestInfo set completed = 1 where test_id = %s and email = %s and uid = %s', (test_id, session['email'], session['uid']))
					mysql.connection.commit()
					cur.close()
					if insertStudentTestInfoData > 0:
						flash('Successfully Exam Submitted', 'success')
						return redirect(url_for('student_index'))
					else:
						cur.close()
						flash('Some Error was occured!', 'error')
						return redirect(url_for('student_index'))	
				else:
					cur.close()
					flash('Some Error was occured!', 'error')
					return redirect(url_for('student_index'))

	elif callresults['test_type'] == "practical":
		if request.method == 'GET':
			cur = mysql.connection.cursor()
			cur.execute('SELECT test_id, qid, q, marks, compiler from practicalqa where test_id = %s ORDER BY RAND()',[testid])
			callresults1 = cur.fetchall()
			cur.execute('SELECT time_to_sec(time_left) as duration from studentTestInfo where completed = 0 and test_id = %s and email = %s and uid = %s', (testid, session['email'], session['uid']))
			studentTestInfo = cur.fetchone()
			if studentTestInfo != None:
				duration = studentTestInfo['duration']
				cur.execute('SELECT test_id, subject, topic, proctoring_type from teachers where test_id = %s',[testid])
				testDetails = cur.fetchone()
				subject = testDetails['subject']
				test_id = testDetails['test_id']
				topic = testDetails['topic']
				proctortypep = testDetails['proctoring_type']
				cur.close()
				return render_template("practical_ide.html", callresults = callresults1, subject = subject, duration = duration, test_id = test_id, topic = topic, proctortypep = proctortypep )
			else:
				cur = mysql.connection.cursor()
				cur.execute('SELECT test_id, duration, subject, topic from teachers where test_id = %s',[testid])
				testDetails = cur.fetchone()
				subject = testDetails['subject']
				duration = testDetails['duration']
				test_id = testDetails['test_id']
				topic = testDetails['topic']
				cur.close()
				return render_template("practical_ide.html", callresults = callresults1, subject = subject, duration = duration, test_id = test_id, topic = topic )
		elif request.method == 'POST':
			test_id = request.form["test_id"]
			codeByStudent = request.form["codeByStudent"]
			inputByStudent = request.form["inputByStudent"]
			executedByStudent = request.form["executedByStudent"]
			cur = mysql.connection.cursor()
			insertStudentData = cur.execute('INSERT INTO practicaltest(email,test_id,qid,code,input,executed,uid) values(%s,%s,%s,%s,%s,%s,%s)', (session['email'], testid, "1", codeByStudent, inputByStudent, executedByStudent, session['uid']))
			mysql.connection.commit()
			if insertStudentData > 0:
				insertStudentTestInfoData = cur.execute('UPDATE studentTestInfo set completed = 1 where test_id = %s and email = %s and uid = %s', (test_id, session['email'], session['uid']))
				mysql.connection.commit()
				cur.close()
				if insertStudentTestInfoData > 0:
					flash('Successfully Exam Submitted', 'success')
					return redirect(url_for('student_index'))
				else:
					cur.close()
					flash('Some Error was occured!', 'error')
					return redirect(url_for('student_index'))	
			else:
				cur.close()
				flash('Some Error was occured!', 'error')
				return redirect(url_for('student_index'))

@app.route('/randomize', methods = ['POST'])
def random_gen():
	if request.method == "POST":
		id = request.form['id']
		cur = mysql.connection.cursor()
		results = cur.execute('SELECT count(*) from questions where test_id = %s', [id])
		if results > 0:
			data = cur.fetchone()
			total = data['count(*)']
			nos = list(range(1,int(total)+1))
			random.Random(id).shuffle(nos)
			cur.close()
			return json.dumps(nos)

@app.route('/student/result/<testid>')
@user_role_student
def check_result(testid):
	"""Secure result viewing - email from session only, prevents URL tampering"""
	if 'email' not in session:
		print(f"[Result] Access denied: No email in session")
		flash('Please login to view your results', 'warning')
		return redirect(url_for('login'))
	
	email = session['email']
	print(f"\n{'='*60}")
	print(f"[Result] Student '{email}' viewing result for test '{testid}'")
	print(f"{'='*60}")
	
	try:
		cur = mysql.connection.cursor()
		
		# Verify test exists and get test info
		results = cur.execute('''
			SELECT t.*, 
				   COALESCE(s.test_attended, 0) as test_attended,
				   (SELECT COUNT(*) FROM questions WHERE test_id = %s) as total_questions
			FROM teachers t
			LEFT JOIN students s ON s.test_id = t.test_id 
				AND s.email = %s 
				AND s.uid = %s
			WHERE t.test_id = %s
		''', (testid, email, session.get('uid', 0), testid))
		
		if results == 0:
			cur.close()
			print(f"[Result] Test '{testid}' not found for student '{email}'")
			flash('Test not found or you did not take this test', 'danger')
			return redirect(url_for('tests_given', email=email))
		
		test_info = cur.fetchone()
		print(f"[Result] Test found: {test_info.get('subject', 'N/A')} - {test_info.get('topic', 'N/A')}")
		
		# Check if results are published
		if test_info.get('show_ans') != 1:
			cur.close()
			print(f"[Result] Results not published for test '{testid}'")
			flash('Results are not yet published for this test', 'warning')
			return redirect(url_for('tests_given', email=email))
		
		# Check if student attended the test
		if test_info.get('test_attended', 0) == 0:
			cur.close()
			print(f"[Result] Student '{email}' has not attended test '{testid}'")
			flash('You have not attended this test', 'warning')
			return redirect(url_for('tests_given', email=email))
		
		# Get questions with student answers
		results = cur.execute('''
			SELECT q.qid, q.q, q.a, q.b, q.c, q.d, q.marks,
				   q.ans as correct_answer,
				   COALESCE(s.ans, 'Not Attempted') as student_answer,
				   q.topic
			FROM questions q
			LEFT JOIN students s ON s.test_id = q.test_id
				AND s.email = %s
				AND s.uid = %s
				AND s.qid = q.qid
			WHERE q.test_id = %s
			ORDER BY CAST(q.qid AS UNSIGNED)
		''', (email, session.get('uid', 0), testid))
		
		if results == 0:
			cur.close()
			print(f"[Result] No questions found for test '{testid}'")
			flash('No questions found for this test', 'danger')
			return redirect(url_for('tests_given', email=email))
		
		question_data = cur.fetchall()
		cur.close()
		
		print(f"[Result] Found {len(question_data)} questions")
		
		# Calculate marks
		total_marks = 0
		obtained_marks = 0
		correct_count = 0
		wrong_count = 0
		not_attempted = 0
		
		for q in question_data:
			q_marks = float(q.get('marks', 0))
			total_marks += q_marks
			
			student_ans = str(q.get('student_answer', '')).strip().lower()
			correct_ans = str(q.get('correct_answer', '')).strip().lower()
			
			if student_ans == 'not attempted':
				not_attempted += 1
			elif student_ans == correct_ans:
				obtained_marks += q_marks
				correct_count += 1
			else:
				wrong_count += 1
		
		print(f"[Result] Marks: {obtained_marks}/{total_marks}")
		print(f"[Result] Correct: {correct_count}, Wrong: {wrong_count}, Not Attempted: {not_attempted}")
		print(f"{'='*60}\n")
		
		return render_template('tests_result.html', 
							   results=question_data, 
							   total_marks=total_marks,
							   obtained_marks=obtained_marks,
							   test_id=testid,
							   test_subject=test_info.get('subject', 'N/A'),
							   test_topic=test_info.get('topic', 'N/A'),
							   correct_count=correct_count,
							   wrong_count=wrong_count,
							   not_attempted=not_attempted)
		
	except Exception as e:
		print(f"[Result ERROR] Exception: {str(e)}")
		import traceback
		traceback.print_exc()
		flash('Error loading results. Please try again.', 'danger')
		return redirect(url_for('tests_given', email=email))

def neg_marks(email,testid,negm):
	"""
	Calculate marks with negative marking for wrong answers.
	Fixed for ONLY_FULL_GROUP_BY compliance.
	"""
	cur=mysql.connection.cursor()
	
	# FIXED: Use MAX() for non-aggregated columns to comply with ONLY_FULL_GROUP_BY
	# Since qid is unique per question, MAX() will return the same value
	results = cur.execute("""
		SELECT 
			MAX(q.marks) as marks,
			q.qid as qid, 
			MAX(q.ans) as correct, 
			MAX(IFNULL(s.ans, 0)) as marked 
		FROM questions q 
		INNER JOIN students s ON s.test_id = q.test_id 
			AND s.test_id = %s 
			AND s.email = %s 
			AND s.qid = q.qid 
		GROUP BY q.qid 
		ORDER BY CAST(q.qid AS UNSIGNED) ASC
	""", (testid, email))
	
	data=cur.fetchall()
	cur.close()

	total_marks=0.0
	for i in range(results):
		marked_ans = str(data[i]['marked']).upper()
		correct_ans = str(data[i]['correct']).upper()
		question_marks = int(data[i]['marks'])
		
		# Only process if student attempted the question
		if marked_ans != '0' and marked_ans != 'NOT ATTEMPTED' and marked_ans != 'NONE':
			if marked_ans != correct_ans:
				# Wrong answer - apply negative marking
				penalty = (negm/100) * question_marks
				total_marks = total_marks - penalty
				print(f"[NegMarks] Q{data[i]['qid']}: Wrong | Marked={marked_ans} | Correct={correct_ans} | Penalty=-{penalty}")
			elif marked_ans == correct_ans:
				# Correct answer - add full marks
				total_marks += question_marks
				print(f"[NegMarks] Q{data[i]['qid']}: Correct | Marked={marked_ans} | Marks=+{question_marks}")
			else:
				print(f"[NegMarks] Q{data[i]['qid']}: Not attempted | Skipped")
	
	print(f"[NegMarks] Test {testid} | Total Marks: {total_marks}")
	return total_marks

def totmarks(email,tests): 
	cur = mysql.connection.cursor()
	for test in tests:
		testid = test['test_id']
		results=cur.execute("select neg_marks from teachers where test_id=%s",[testid])
		results=cur.fetchone()
		negm = results['neg_marks']
		data = neg_marks(email,testid,negm)
		return data

def marks_calc(email,testid):
		cur = mysql.connection.cursor()
		results=cur.execute("select neg_marks from teachers where test_id=%s",[testid])
		results=cur.fetchone()
		negm = results['neg_marks']
		return neg_marks(email,testid,negm) 
		
@app.route('/<email>/tests-given', methods = ['POST','GET'])
@user_role_student
def tests_given(email):
	if request.method == "GET":
		if email == session['email']:
			cur = mysql.connection.cursor()
			resultsTestids = cur.execute('select studenttestinfo.test_id as test_id from studenttestinfo,teachers where studenttestinfo.email = %s and studenttestinfo.uid = %s and studenttestinfo.completed=1 and teachers.test_id = studenttestinfo.test_id and teachers.show_ans = 1 ', (session['email'], session['uid']))
			resultsTestids = cur.fetchall()
			cur.close()
			return render_template('tests_given.html', cresults = resultsTestids)
		else:
			flash('You are not authorized', 'danger')
			return redirect(url_for('student_index'))
	if request.method == "POST":
		tidoption = request.form['choosetid']
		cur = mysql.connection.cursor()
		cur.execute('SELECT test_type from teachers where test_id = %s',[tidoption])
		callresults = cur.fetchone()
		cur.close()
		if callresults['test_type'] == "objective":
			cur = mysql.connection.cursor()
			results = cur.execute('select distinct(students.test_id) as test_id, students.email as email, subject,topic,neg_marks from students,studenttestinfo,teachers where students.email = %s and teachers.test_type = %s and students.test_id = %s and students.test_id=teachers.test_id and students.test_id=studenttestinfo.test_id and studenttestinfo.completed=1', (email, "objective", tidoption))
			results = cur.fetchall()
			cur.close()
			results1 = []
			studentResults = None
			for a in results:
				results1.append(neg_marks(a['email'],a['test_id'],a['neg_marks']))
				studentResults = zip(results,results1)
			return render_template('obj_result_student.html', tests=studentResults)
		elif callresults['test_type'] == "subjective":
			cur = mysql.connection.cursor()
			# FIXED: Use MAX() for non-aggregated columns to comply with ONLY_FULL_GROUP_BY
			studentResults = cur.execute('''
				SELECT 
					SUM(longtest.marks) as marks, 
					longtest.test_id as test_id, 
					MAX(teachers.subject) as subject, 
					MAX(teachers.topic) as topic 
				FROM longtest, teachers, studenttestinfo 
				WHERE longtest.email = %s 
					AND longtest.test_id = %s 
					AND longtest.test_id = teachers.test_id 
					AND studenttestinfo.test_id = teachers.test_id 
					AND longtest.email = studenttestinfo.email 
					AND studenttestinfo.completed = 1 
					AND teachers.show_ans = 1 
				GROUP BY longtest.test_id
			''', (email, tidoption))
			studentResults = cur.fetchall()
			cur.close()
			return render_template('sub_result_student.html', tests=studentResults)
		elif callresults['test_type'] == "practical":
			cur = mysql.connection.cursor()
			# FIXED: Use MAX() for non-aggregated columns to comply with ONLY_FULL_GROUP_BY
			studentResults = cur.execute('''
				SELECT 
					SUM(practicaltest.marks) as marks, 
					practicaltest.test_id as test_id, 
					MAX(teachers.subject) as subject, 
					MAX(teachers.topic) as topic 
				FROM practicaltest, teachers, studenttestinfo 
				WHERE practicaltest.email = %s 
					AND practicaltest.test_id = %s 
					AND practicaltest.test_id = teachers.test_id 
					AND studenttestinfo.test_id = teachers.test_id 
					AND practicaltest.email = studenttestinfo.email 
					AND studenttestinfo.completed = 1 
					AND teachers.show_ans = 1 
				GROUP BY practicaltest.test_id
			''', (email, tidoption))
			studentResults = cur.fetchall()
			cur.close()
			return render_template('prac_result_student.html', tests=studentResults)
	else:
		flash('You are not authorized', 'danger')
		return redirect(url_for('student_index'))

@app.route('/<email>/tests-created')
@user_role_professor
def tests_created(email):
	if email == session['email']:
		cur = mysql.connection.cursor()
		results = cur.execute('select * from teachers where email = %s and uid = %s and show_ans = 1', (email,session['uid']))
		results = cur.fetchall()
		return render_template('tests_created.html', tests=results)
	else:
		flash('You are not authorized', 'danger')
		return redirect(url_for('professor_index'))

@app.route('/<email>/tests-created/<testid>', methods = ['POST','GET'])
@user_role_professor
def student_results(email, testid):
	if email == session['email']:
		et = examtypecheck(testid)
		if request.method =='GET':
			if et['test_type'] == "objective":
				cur = mysql.connection.cursor()
				results = cur.execute('select users.name as name,users.email as email, studentTestInfo.test_id as test_id from studentTestInfo, users where test_id = %s and completed = 1 and  users.user_type = %s and studentTestInfo.email=users.email ', (testid,'student'))
				results = cur.fetchall()
				cur.close()
				final = []
				names = []
				scores = []
				count = 1
				for user in results:
					score = marks_calc(user['email'], user['test_id'])
					user['srno'] = count
					user['marks'] = score
					final.append([count, user['name'], score])
					names.append(user['name'])
					scores.append(score)
					count+=1
				return render_template('student_results.html', data=final, labels=names, values=scores)
			elif et['test_type'] == "subjective":
				cur = mysql.connection.cursor()
				results = cur.execute('select users.name as name,users.email as email, longtest.test_id as test_id, SUM(longtest.marks) AS marks from longtest, users where longtest.test_id = %s  and  users.user_type = %s and longtest.email=users.email', (testid,'student'))
				results = cur.fetchall()
				cur.close()
				names = []
				scores = []
				for user in results:
					names.append(user['name'])
					scores.append(user['marks'])
				return render_template('student_results_lqa.html', data=results, labels=names, values=scores)
			elif et['test_type'] == "practical":
				cur = mysql.connection.cursor()
				results = cur.execute('select users.name as name,users.email as email, practicaltest.test_id as test_id, SUM(practicaltest.marks) AS marks from practicaltest, users where practicaltest.test_id = %s  and  users.user_type = %s and practicaltest.email=users.email', (testid,'student'))
				results = cur.fetchall()
				cur.close()
				names = []
				scores = []
				for user in results:
					names.append(user['name'])
					scores.append(user['marks'])
				return render_template('student_results_pqa.html', data=results, labels=names, values=scores)

@app.route('/<email>/disptests')
@user_role_professor
def disptests(email):
	if email == session['email']:
		cur = mysql.connection.cursor()
		results = cur.execute('select * from teachers where email = %s and uid = %s', (email,session['uid']))
		results = cur.fetchall()
		return render_template('disptests.html', tests=results)
	else:
		flash('You are not authorized', 'danger')
		return redirect(url_for('professor_index'))

@app.route('/<email>/student_test_history')
@user_role_student
def student_test_history(email):
	if email == session['email']:
		cur = mysql.connection.cursor()
		results = cur.execute('SELECT a.test_id, b.subject, b.topic \
			from studenttestinfo a, teachers b where a.test_id = b.test_id and a.email=%s  \
			and a.completed=1', [email])
		results = cur.fetchall()
		return render_template('student_test_history.html', tests=results)
	else:
		flash('You are not authorized', 'danger')
		return redirect(url_for('student_index'))

@app.route('/test_generate', methods=["GET", "POST"])
@user_role_professor
def test_generate():
	if request.method == "POST":
		inputText = request.form["itext"]
		testType = request.form["test_type"]
		noOfQues = request.form["noq"]
		if testType == "objective":
			objective_generator = ObjectiveTest(inputText,noOfQues)
			question_list, answer_list = objective_generator.generate_test()
			testgenerate = zip(question_list, answer_list)
			return render_template('generatedtestdata.html', cresults = testgenerate)
		elif testType == "subjective":
			subjective_generator = SubjectiveTest(inputText,noOfQues)
			question_list, answer_list = subjective_generator.generate_test()
			testgenerate = zip(question_list, answer_list)
			return render_template('generatedtestdata.html', cresults = testgenerate)
		else:
			return None






@app.route('/api/log_violation', methods=['POST'])
@user_role_student
def log_violation():
	"""Log anti-screenshot/screen recording violations to proctoring_log"""
	try:
		if 'email' not in session:
			return jsonify({'error': 'Not authenticated'}), 401
		
		data = request.get_json()
		if not data:
			return jsonify({'error': 'No JSON data provided'}), 400
		
		testid = data.get('testid', '')
		violation_type = data.get('violation_type', '')
		violation_detail = data.get('detail', '')
		
		if not violation_type:
			return jsonify({'error': 'violation_type is required'}), 400
		
		cur = mysql.connection.cursor()
		
		# Insert violation into proctoring_log
		cur.execute('''
			INSERT INTO proctoring_log (
				email, name, test_id, voice_db, img_log,
				user_movements_updown, user_movements_lr, user_movements_eyes,
				phone_detection, person_status, uid,
				face_count, gaze_direction, head_pose,
				violation_type, violation_detail
			) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
		''', (
			session['email'],
			session.get('name', ''),
			testid,
			'',  # voice_db
			'',  # img_log (no image for violations)
			0,   # user_movements_updown
			0,   # user_movements_lr
			0,   # user_movements_eyes
			0,   # phone_detection
			0,   # person_status
			session.get('uid', ''),
			0,   # face_count
			'',  # gaze_direction
			'',  # head_pose
			violation_type,
			violation_detail
		))
		
		mysql.connection.commit()
		cur.close()
		
		print(f"[VIOLATION LOGGED] Type: {violation_type}, User: {session['email']}, Test: {testid}, Detail: {violation_detail}")
		
		return jsonify({
			'status': 'logged',
			'violation_type': violation_type,
			'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S')
		})
		
	except Exception as e:
		print(f"[ERROR] Failed to log violation: {str(e)}")
		import traceback
		traceback.print_exc()
		return jsonify({'error': f'Failed to log violation: {str(e)}'}), 500

@app.route('/api/generate_subjective_questions', methods=['POST'])
def api_generate_subjective_questions():
    try:
        data = request.get_json()
        topic = (data.get('topic') or data.get('subject') or "").strip()
        subject = (data.get('subject') or topic or "").strip()
        count = min(int(data.get('num_questions', 5)), 5)
        if not topic:
            return jsonify({'success': False, 'error': 'Topic or Subject is required'}), 400
        from ai_generator import generate_subjective_questions
        result = generate_subjective_questions(subject, topic, count)
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

@app.route('/api/generate_objective_questions', methods=['POST'])
def api_generate_objective_questions():
    try:
        data = request.get_json()
        topic = (data.get('topic') or data.get('subject') or "").strip()
        subject = (data.get('subject') or topic or "").strip()
        count = min(int(data.get('num_questions', 10)), 20)
        difficulty = data.get('difficulty', 'medium')
        if not topic:
            return jsonify({'success': False, 'error': 'Topic or Subject is required'}), 400
        from ai_generator import generate_mcq_questions
        result = generate_mcq_questions(subject, topic, count, difficulty)
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500



@app.route('/api/generate_practical_questions', methods=['POST'])
def api_generate_practical_questions():
    try:
        data = request.get_json()
        topic = (data.get('topic') or data.get('subject') or "").strip()
        subject = (data.get('subject') or topic or "").strip()
        count = min(int(data.get('num_questions', 3)), 5)
        if not topic:
            return jsonify({'success': False, 'error': 'Topic or Subject is required'}), 400
        from ai_generator import generate_practical_questions
        result = generate_practical_questions(subject, topic, count)
        return jsonify(result)
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


# --- PROFESSIONAL IDE & AI ANALYSIS APIs ---

@app.route('/api/ide/execute', methods=['POST'])
def api_ide_execute():
    """Proxies code execution to Judge0 API with performance metrics."""
    try:
        data = request.get_json()
        source_code = data.get('source_code')
        language_id = data.get('language_id', 63) # Default to Python 3
        stdin = data.get('stdin', '')

        import requests
        url = "https://judge0-ce.p.rapidapi.com/submissions"
        querystring = {"base64_encoded": "false", "wait": "true"}
        payload = {
            "source_code": source_code,
            "language_id": language_id,
            "stdin": stdin
        }
        headers = {
            "content-type": "application/json",
            "X-RapidAPI-Key": os.getenv("RAPID_API_KEY", "FREE_TIER_KEY"),
            "X-RapidAPI-Host": "judge0-ce.p.rapidapi.com"
        }

        response = requests.post(url, json=payload, headers=headers, params=querystring)
        return jsonify(response.json())
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/ide/check_plagiarism', methods=['POST'])
@user_role_professor
def api_ide_check_plagiarism():
    """AI-based similarity detection between student submissions."""
    try:
        data = request.get_json()
        testid = data.get('test_id')
        
        cur = mysql.connection.cursor()
        cur.execute("SELECT email, code FROM practicaltest WHERE test_id = %s", [testid])
        submissions = cur.fetchall()
        
        results = []
        from difflib import SequenceMatcher
        
        for i in range(len(submissions)):
            for j in range(i + 1, len(submissions)):
                s1 = submissions[i]
                s2 = submissions[j]
                ratio = SequenceMatcher(None, s1['code'], s2['code']).ratio()
                
                if ratio > 0.7:
                    results.append({
                        'student1': s1['email'], 'student2': s2['email'],
                        'similarity': round(ratio * 100, 2),
                        'status': 'Suspicious' if ratio > 0.85 else 'Review Needed'
                    })
        return jsonify({'success': True, 'plagiarism_report': results})
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500


@app.route('/api/ide/detect_ai', methods=['POST'])
def api_ide_detect_ai():
    """Detects if code was likely generated by LLMs using behavioral + linguistic forensic analysis."""
    try:
        data = request.get_json()
        code = data.get('code')
        telemetry = data.get('telemetry', {}) # {pasteCount, keystrokeCount, timeSpentSeconds}
        
        from ai_generator import get_client
        client = get_client()
        
        # 1. Linguistic Analysis (Prompting LLM)
        prompt = f"""
        Perform a forensic analysis on this code to detect AI generation.
        CODE:
        {code}
        
        TELEMETRY DATA:
        - Pastes: {telemetry.get('pasteCount', 'Unknown')}
        - Keystrokes: {telemetry.get('keystrokeCount', 'Unknown')}
        - Time Spent: {telemetry.get('timeSpentSeconds', 'Unknown')} seconds
        
        Consider:
        - Burstiness: Did a large block appear instantly? (indicated by high pasteCount)
        - Complexity vs Time: Is the code too complex for the time spent?
        - Variable Naming: Does it follow 'too-perfect' GPT-style naming?
        
        Return JSON: {{'ai_probability': 0-100, 'reason': 'detailed explanation', 'forensic_flags': []}}
        """
        
        response = client.chat.completions.create(
            model="llama-3.3-70b-versatile",
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"}
        )
        
        return jsonify(json.loads(response.choices[0].message.content))
    except Exception as e:
        return jsonify({'success': False, 'error': str(e)}), 500

# -------------------------------------------


@app.route('/trust_score_dashboard/<testid>/<email>')
@user_role_professor
def trust_score_dashboard(testid, email):
    return render_template('trust_score_dashboard.html', testid=testid, email=email)


@app.route('/api/student_trust_score/<testid>/<email>')
@user_role_professor
def api_student_trust_score(testid, email):
    try:
        cur = mysql.connection.cursor()
        # Fetch logs for this student
        cur.execute("SELECT * FROM proctoring_log WHERE test_id = %s AND email = %s ORDER BY id ASC", (testid, email))
        logs = cur.fetchall()
        
        counts = {'tab_switch': 0, 'noise': 0, 'looking_away': 0, 'phone': 0, 'multiple_persons': 0}
        timeline = []
        running_risk = 0
        
        for log in logs:
            step_risk = 0
            v_type = log.get('violation_type', '')
            
            if v_type == 'tab_switch':
                counts['tab_switch'] += 1
                step_risk += 15
            
            # Check voice levels or noise violations
            if v_type == 'noise' or (log.get('voice_db') and float(log['voice_db']) > 60):
                counts['noise'] += 1
                step_risk += 10
                
            # Looking Away (Eyes or Head)
            if (log.get('user_movements_eyes') and log.get('user_movements_eyes') != 0) or log.get('head_pose') == 'looking_away':
                counts['looking_away'] += 1
                step_risk += 10
                
            # Mobile Phone
            if log.get('phone_detection') == 1:
                counts['phone'] += 1
                step_risk += 50
                
            # Multiple Persons
            if log.get('person_status') and log.get('person_status') > 1:
                counts['multiple_persons'] += 1
                step_risk += 70
                
            # AI Liveness Check (Spoofing)
            if log.get('is_spoof') == 1 or 'spoof' in str(log.get('violation_detail', '')).lower():
                counts['spoof_attempts'] = counts.get('spoof_attempts', 0) + 1
                step_risk += 80

            running_risk += step_risk
            timeline.append({
                'time': str(log.get('id')),
                'risk_score': running_risk
            })

        integrity_score = max(0, 100 - running_risk)
        risk_level = "Low"
        if integrity_score < 40: risk_level = "High"
        elif integrity_score < 75: risk_level = "Medium"
        
        cur.close()
        return jsonify({
            'success': True,
            'integrity_score': integrity_score,
            'risk_level': risk_level,
            'counts': counts,
            'timeline': timeline[-30:] # Last 30 events for the graph
        })
    except Exception as e:
        import traceback
        traceback.print_exc()
        return jsonify({'success': False, 'error': str(e)}), 500


if __name__ == "__main__":
    from waitress import serve
    print("Starting MyProctor.ai Production Server on http://0.0.0.0:5000")
    serve(app, host="0.0.0.0", port=5000, threads=6)
