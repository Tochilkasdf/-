from flask_wtf import FlaskForm
from flask_wtf.file import FileField, FileAllowed
from wtforms import StringField, PasswordField, TextAreaField, BooleanField, SelectField, SubmitField
from wtforms.validators import DataRequired, Email, EqualTo, Length, Optional, ValidationError
from models.models import User


class RegistrationForm(FlaskForm):
    username = StringField("Имя пользователя", validators=[DataRequired(), Length(3, 64)])
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Пароль", validators=[DataRequired(), Length(6)])
    password2 = PasswordField("Повторите пароль", validators=[DataRequired(), EqualTo("password")])
    submit = SubmitField("Зарегистрироваться")

    def validate_username(self, field):
        if User.query.filter_by(username=field.data).first():
            raise ValidationError("Это имя уже занято.")

    def validate_email(self, field):
        if User.query.filter_by(email=field.data).first():
            raise ValidationError("Этот email уже зарегистрирован.")


class LoginForm(FlaskForm):
    email = StringField("Email", validators=[DataRequired(), Email()])
    password = PasswordField("Пароль", validators=[DataRequired()])
    remember_me = BooleanField("Запомнить меня")
    submit = SubmitField("Войти")


class ArticleForm(FlaskForm):
    title = StringField("Заголовок", validators=[DataRequired(), Length(5, 256)])
    summary = TextAreaField("Краткое описание", validators=[DataRequired(), Length(10, 500)])
    body = TextAreaField("Текст статьи", validators=[DataRequired()])
    category = SelectField("Категория", coerce=int, validators=[Optional()])
    tags = StringField("Теги (через запятую)", validators=[Optional()])
    image = FileField("Обложка", validators=[FileAllowed(["jpg", "jpeg", "png", "gif", "webp"])])
    is_published = BooleanField("Опубликовать", default=True)
    submit = SubmitField("Сохранить")


class CommentForm(FlaskForm):
    body = TextAreaField("Комментарий", validators=[DataRequired(), Length(2, 1000)])
    submit = SubmitField("Отправить")


class ProfileForm(FlaskForm):
    username = StringField("Имя пользователя", validators=[DataRequired(), Length(3, 64)])
    avatar = FileField("Аватар", validators=[FileAllowed(["jpg", "jpeg", "png", "gif", "webp"])])
    submit = SubmitField("Сохранить")
