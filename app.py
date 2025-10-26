import os
import threading
from datetime import datetime
from flask import Flask, render_template, redirect, url_for, flash, request
from flask_socketio import SocketIO, emit
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager, login_user, login_required, logout_user, current_user
from flask_mail import Mail, Message
from werkzeug.security import generate_password_hash, check_password_hash
from dotenv import load_dotenv
from sqlalchemy.exc import IntegrityError
from models import db, User, Alert
from forms import LoginForm, RegisterForm, PostForm

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config['SECRET_KEY'] = os.getenv('SECRET_KEY', 'devkey')
app.config['SQLALCHEMY_DATABASE_URI'] = os.getenv('DATABASE_URL', 'sqlite:///app.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False

# Mail configuration
app.config['MAIL_SERVER'] = os.getenv('MAIL_SERVER')
app.config['MAIL_PORT'] = int(os.getenv('MAIL_PORT', 587))
app.config['MAIL_USE_TLS'] = os.getenv('MAIL_USE_TLS', 'True') == 'True'
app.config['MAIL_USERNAME'] = os.getenv('MAIL_USERNAME')
app.config['MAIL_PASSWORD'] = os.getenv('MAIL_PASSWORD')

db.init_app(app)
mail = Mail(app)
socketio = SocketIO(app, async_mode='eventlet')
login_manager = LoginManager(app)
login_manager.login_view = 'login'

@login_manager.user_loader
def load_user(user_id):
    return User.query.get(int(user_id))


# Create tables immediately
with app.app_context():
    db.create_all()


def send_critical_email(subject, body):
    """Sends email to all opted-in users asynchronously."""
    with app.app_context():
        recipients = [u.email for u in User.query.filter_by(opt_in_email=True).all()]
        if not recipients:
            return
        msg = Message(subject=subject, body=body,
                      sender=app.config.get('MAIL_USERNAME'),
                      recipients=recipients)
        try:
            mail.send(msg)
        except Exception as e:
            app.logger.error("Failed to send email: %s", e)


@app.route('/')
def index():
    alerts = Alert.query.order_by(Alert.timestamp.desc()).limit(20).all()
    return render_template('index.html', alerts=alerts)


@app.route('/register', methods=['GET', 'POST'])
def register():
    form = RegisterForm()
    if form.validate_on_submit():
        hashed = generate_password_hash(form.password.data)
        user = User(
            username=form.username.data,
            email=form.email.data,
            password_hash=hashed,
            role='Public',
            opt_in_email=form.opt_in_email.data
        )
        db.session.add(user)

        try:
            db.session.commit()

            # Send registration email safely inside app context
            def send_welcome_email():
                with app.app_context():
                    try:
                        msg = Message(
                            subject="Registration Successful - Emergency Communication Hub",
                            body=f"Hi {form.username.data},\n\nYour account has been successfully created.\n\nThank you for registering!\n\n— Real-Time Emergency Communication Hub",
                            sender=app.config['MAIL_USERNAME'],
                            recipients=[form.email.data]
                        )
                        mail.send(msg)
                    except Exception as e:
                        app.logger.error(f"Failed to send registration email: {e}")

            threading.Thread(target=send_welcome_email).start()

            flash('Registration successful. Please check your email.', 'success')
            return redirect(url_for('login'))

        except IntegrityError:
            db.session.rollback()
            flash('That email address is already registered. Please use a different one.', 'danger')
            return redirect(url_for('register'))

    return render_template('register.html', form=form)


# Updated login route (records last login time)
@app.route('/login', methods=['GET', 'POST'])
def login():
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user and check_password_hash(user.password_hash, form.password.data):
            # Update last login timestamp
            user.last_login = datetime.utcnow()
            db.session.commit()

            login_user(user)
            flash('Logged in successfully.', 'success')
            next_page = request.args.get('next') or url_for('index')
            return redirect(next_page)
        flash('Invalid credentials', 'danger')
    return render_template('login.html', form=form)


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out successfully.', 'info')
    return redirect(url_for('login'))


@app.route('/profile')
@login_required
def profile():
    return render_template('profile.html', user=current_user)


# Delete Account Route with JS redirect
@app.route('/delete_account', methods=['POST'])
@login_required
def delete_account():
    user_email = current_user.email
    username = current_user.username

    try:
        # Delete user and logout
        db.session.delete(current_user)
        db.session.commit()
        logout_user()

        # Send deletion email asynchronously
        def send_deletion_email():
            with app.app_context():
                try:
                    msg = Message(
                        subject="Account Deleted - Emergency Communication Hub",
                        body=f"Hi {username},\n\nYour account ({user_email}) has been permanently deleted.\n\n— Emergency Communication Hub",
                        sender=app.config['MAIL_USERNAME'],
                        recipients=[user_email]
                    )
                    mail.send(msg)
                except Exception as e:
                    app.logger.error(f"Failed to send deletion email: {e}")

        threading.Thread(target=send_deletion_email).start()

        # Return JS to redirect immediately to login page
        return (
            "<script>"
            "alert('Your account has been deleted successfully.');"
            "window.location.href = '/login';"
            "</script>"
        )

    except Exception as e:
        db.session.rollback()
        app.logger.error(f"Account deletion failed: {e}")
        flash('Failed to delete account. Please try again.', 'danger')
        return redirect(url_for('profile'))


@app.route('/update_profile', methods=['POST'])
@login_required
def update_profile():
    email = request.form.get('email')
    phone = request.form.get('phone')

    # Ensure unique email
    if email != current_user.email and User.query.filter_by(email=email).first():
        flash('Email already in use. Please choose another.', 'danger')
        return redirect(url_for('profile'))

    current_user.email = email
    current_user.phone = phone

    try:
        db.session.commit()
        flash('Profile updated successfully.', 'success')
    except Exception:
        db.session.rollback()
        flash('Failed to update profile. Please try again.', 'danger')

    return redirect(url_for('profile'))


@app.route('/post', methods=['GET', 'POST'])
@login_required
def post():
    if current_user.role != 'Official':
        flash('Access denied: Official role required.', 'danger')
        return redirect(url_for('index'))

    form = PostForm()
    if form.validate_on_submit():
        alert = Alert(
            title=form.title.data,
            body=form.body.data,
            priority=form.priority.data,
            timestamp=datetime.utcnow()
        )
        db.session.add(alert)
        db.session.commit()

        data = {
            'id': alert.id,
            'title': alert.title,
            'body': alert.body,
            'priority': alert.priority,
            'timestamp': alert.timestamp.isoformat()
        }

        # Emit to all clients in real time
        socketio.emit('new_alert', data)

        if alert.priority == 'CRITICAL':
            subject = f"[CRITICAL] {alert.title}"
            body = f"{alert.body}\n\nPosted at {alert.timestamp} UTC"
            threading.Thread(target=send_critical_email, args=(subject, body)).start()

        flash('Alert posted and broadcasted successfully.', 'success')
        return redirect(url_for('post'))

    # Fetch all alerts for management/deletion
    alerts = Alert.query.order_by(Alert.timestamp.desc()).all()
    return render_template('post.html', form=form, alerts=alerts)


# Delete Alert Route
@app.route('/delete_alert/<int:alert_id>', methods=['POST'])
@login_required
def delete_alert(alert_id):
    if current_user.role != 'Official':
        flash('Access denied: Official role required.', 'danger')
        return redirect(url_for('index'))

    alert = Alert.query.get_or_404(alert_id)
    try:
        db.session.delete(alert)
        db.session.commit()
        flash(f'Alert "{alert.title}" deleted successfully.', 'success')

        # Notify clients to remove the alert in real-time
        socketio.emit('delete_alert', {'id': alert.id})

    except Exception as e:
        db.session.rollback()
        flash('Failed to delete alert. Please try again.', 'danger')

    return redirect(url_for('post'))


@socketio.on('connect')
def handle_connect():
    emit('connected', {'msg': 'connected'})


if __name__ == '__main__':
    socketio.run(app, host='127.0.0.1', port=5000, debug=True)
