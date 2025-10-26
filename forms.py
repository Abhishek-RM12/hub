from flask_wtf import FlaskForm # type: ignore
from wtforms import StringField, PasswordField, BooleanField, TextAreaField, SelectField # type: ignore
from wtforms.validators import DataRequired, Length, Email # type: ignore

class RegisterForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired(), Length(min=3, max=80)])
    email = StringField('Email', validators=[DataRequired(), Email()])
    password = PasswordField('Password', validators=[DataRequired(), Length(min=6)])
    opt_in_email = BooleanField('Opt in for email alerts', default=True)

class LoginForm(FlaskForm):
    username = StringField('Username', validators=[DataRequired()])
    password = PasswordField('Password', validators=[DataRequired()])

class PostForm(FlaskForm):
    title = StringField('Title', validators=[DataRequired(), Length(max=200)])
    body = TextAreaField('Message', validators=[DataRequired(), Length(max=2000)])
    priority = SelectField('Priority', choices=[('CRITICAL','CRITICAL'), ('ADVISORY','ADVISORY'), ('INFO','INFO')], default='INFO')
