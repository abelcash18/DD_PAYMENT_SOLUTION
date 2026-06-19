from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, TextAreaField, DecimalField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, NumberRange


class SignupForm(FlaskForm):
    business_name = StringField("Business Name", validators=[DataRequired(), Length(min=2, max=100)])
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField("Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField("Confirm Password", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Sign Up")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    password = PasswordField("Password", validators=[DataRequired()])
    submit = SubmitField("Login")


class CreateLinkForm(FlaskForm):
    title = StringField("Title", validators=[DataRequired(), Length(min=2, max=100)])
    description = TextAreaField("Description", validators=[DataRequired(), Length(min=2, max=255)])
    amount = DecimalField("Amount", validators=[DataRequired(), NumberRange(min=1)], places=2)
    submit = SubmitField("Create Link")


class PaymentForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    submit = SubmitField("Pay")


class ForgotPasswordForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email(), Length(max=120)])
    submit = SubmitField("Send Reset Link")


class ResetPasswordForm(FlaskForm):
    password = PasswordField("New Password", validators=[DataRequired(), Length(min=8)])
    confirm_password = PasswordField("Confirm New Password", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Reset Password")


class AdminFeeForm(FlaskForm):
    platform_fee_percent = DecimalField(
        "Platform Fee (%)",
        validators=[DataRequired(), NumberRange(min=0, max=100)],
        places=2
    )
    submit = SubmitField("Save Fee")
