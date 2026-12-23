from flask_mail import Mail, Message
from flask import Flask

app = Flask(__name__)

# Email configuration
app.config['MAIL_SERVER'] = 'smtp.gmail.com'
app.config['MAIL_PORT'] = 587
app.config['MAIL_USERNAME'] = 'atharvarandive28@gmail.com'
app.config['MAIL_PASSWORD'] = 'osljsbasfsufimaw'
app.config['MAIL_USE_TLS'] = True
app.config['MAIL_USE_SSL'] = False

mail = Mail(app)

with app.app_context():
    try:
        msg = Message(
            subject='Test Email from MyProctor.ai',
            sender='atharvarandive28@gmail.com',
            recipients=['atharvarandive28@gmail.com'],  # Send to yourself for testing
            body='This is a test email. If you received this, email is working!'
        )
        mail.send(msg)
        print("✅ SUCCESS! Email sent successfully!")
        print("Check your inbox (and spam folder) for the test email.")
    except Exception as e:
        print(f"❌ FAILED! Email error: {str(e)}")
        print("\nTroubleshooting:")
        print("1. Check if your App Password is correct")
        print("2. Make sure 2-Step Verification is enabled on your Google Account")
        print("3. Verify the App Password was generated for 'Mail'")
        print("4. Try generating a new App Password")
