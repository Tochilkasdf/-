"""Фабрика Flask-приложения."""
import os
from flask import Flask
from config import Config
from extensions import db, login_manager


def create_app(config_class=Config) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    # Инициализация расширений
    db.init_app(app)
    login_manager.init_app(app)

    # Загрузчик пользователя для Flask-Login
    from models.models import User

    @login_manager.user_loader
    def load_user(user_id: str):
        return User.query.get(int(user_id))

    # Регистрация blueprint-ов
    from auth import auth_bp
    from news import news_bp
    from api.routes import api_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(news_bp)
    app.register_blueprint(api_bp)

    # Создание таблиц и начальных данных
    with app.app_context():
        db.create_all()
        _seed(app)

    os.makedirs(app.config["UPLOAD_FOLDER"], exist_ok=True)
    return app


def _seed(app: Flask) -> None:
    """Заполняет БД начальными данными (только если пусто)."""
    from models.models import Category, User, Article
    from utils import slugify

    if Category.query.first():
        return  # уже засеяно

    categories = ["Технологии", "Политика", "Спорт", "Наука", "Культура", "Экономика"]
    for name in categories:
        db.session.add(Category(name=name, slug=slugify(name)))

    admin = User(username="admin", email="admin@news.local", is_admin=True)
    admin.set_password("admin123")
    db.session.add(admin)
    db.session.flush()

    cat_tech = Category.query.filter_by(slug="tekhnologii").first()
    sample = Article(
        title="Добро пожаловать на новостной сайт!",
        slug="dobro-pozhalovat",
        summary="Это демо-статья. Вы можете редактировать её или создать новую.",
        body=(
            "Это полноценный новостной сайт на Flask.\n\n"
            "Возможности:\n"
            "- Регистрация и авторизация\n"
            "- Публикация статей с изображениями\n"
            "- Категории и теги\n"
            "- Комментарии\n"
            "- REST API\n"
            "- Внешние новости через NewsAPI\n"
        ),
        author=admin,
        category=cat_tech,
        is_published=True,
    )
    db.session.add(sample)
    db.session.commit()


if __name__ == "__main__":
    application = create_app()
    application.run(debug=True)
