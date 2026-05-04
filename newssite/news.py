"""Основные маршруты новостного сайта."""
from flask import Blueprint, render_template, redirect, url_for, flash, request, abort
from flask_login import login_required, current_user
from extensions import db
from models.models import Article, Category, Tag, Comment
from forms import ArticleForm, CommentForm, ProfileForm
from utils import slugify, allowed_file, save_image

news_bp = Blueprint("news", __name__)


# ── Главная страница ────────────────────────────────────────────────────────

@news_bp.route("/")
def index():
    page = request.args.get("page", 1, type=int)
    category_slug = request.args.get("category")
    query = Article.query.filter_by(is_published=True)
    active_category = None
    if category_slug:
        active_category = Category.query.filter_by(slug=category_slug).first_or_404()
        query = query.filter_by(category=active_category)
    articles = query.order_by(Article.created_at.desc()).paginate(
        page=page, per_page=10, error_out=False
    )
    categories = Category.query.all()
    popular = (
        Article.query.filter_by(is_published=True)
        .order_by(Article.views.desc())
        .limit(5)
        .all()
    )
    return render_template(
        "news/index.html",
        articles=articles,
        categories=categories,
        popular=popular,
        active_category=active_category,
    )


# ── Поиск ───────────────────────────────────────────────────────────────────

@news_bp.route("/search")
def search():
    q = request.args.get("q", "").strip()
    results = []
    if q:
        like = f"%{q}%"
        results = (
            Article.query.filter(
                Article.is_published.is_(True),
                (Article.title.ilike(like) | Article.body.ilike(like)),
            )
            .order_by(Article.created_at.desc())
            .all()
        )
    return render_template("news/search.html", query=q, results=results)


# ── Статья ──────────────────────────────────────────────────────────────────

@news_bp.route("/article/<slug>", methods=["GET", "POST"])
def article_detail(slug: str):
    article = Article.query.filter_by(slug=slug, is_published=True).first_or_404()
    article.increment_views()
    form = CommentForm()
    if form.validate_on_submit():
        if not current_user.is_authenticated:
            flash("Войдите, чтобы оставить комментарий.", "warning")
            return redirect(url_for("auth.login"))
        comment = Comment(body=form.body.data, author=current_user, article=article)
        db.session.add(comment)
        db.session.commit()
        flash("Комментарий добавлен!", "success")
        return redirect(url_for("news.article_detail", slug=slug))
    comments = article.comments.order_by(Comment.created_at.asc()).all()
    related = (
        Article.query.filter(
            Article.category_id == article.category_id,
            Article.id != article.id,
            Article.is_published.is_(True),
        )
        .limit(3)
        .all()
    )
    return render_template(
        "news/detail.html",
        article=article,
        form=form,
        comments=comments,
        related=related,
    )


# ── Создание / редактирование статьи ────────────────────────────────────────

@news_bp.route("/article/new", methods=["GET", "POST"])
@login_required
def article_create():
    form = ArticleForm()
    form.category.choices = [(0, "— без категории —")] + [
        (c.id, c.name) for c in Category.query.order_by(Category.name).all()
    ]
    if form.validate_on_submit():
        base_slug = slugify(form.title.data)
        slug = base_slug
        counter = 1
        while Article.query.filter_by(slug=slug).first():
            slug = f"{base_slug}-{counter}"
            counter += 1

        article = Article(
            title=form.title.data,
            slug=slug,
            summary=form.summary.data,
            body=form.body.data,
            is_published=form.is_published.data,
            author=current_user,
        )
        if form.category.data:
            article.category_id = form.category.data or None

        # Теги
        raw_tags = [t.strip().lower() for t in form.tags.data.split(",") if t.strip()]
        for tag_name in raw_tags:
            tag = Tag.query.filter_by(name=tag_name).first() or Tag(name=tag_name)
            article.tags.append(tag)

        # Изображение
        if form.image.data:
            article.image = save_image(form.image.data)

        db.session.add(article)
        db.session.commit()
        flash("Статья опубликована!", "success")
        return redirect(url_for("news.article_detail", slug=article.slug))
    return render_template("news/article_form.html", form=form, title="Новая статья")


@news_bp.route("/article/<slug>/edit", methods=["GET", "POST"])
@login_required
def article_edit(slug: str):
    article = Article.query.filter_by(slug=slug).first_or_404()
    if article.author != current_user and not current_user.is_admin:
        abort(403)
    form = ArticleForm(obj=article)
    form.category.choices = [(0, "— без категории —")] + [
        (c.id, c.name) for c in Category.query.order_by(Category.name).all()
    ]
    if form.validate_on_submit():
        article.title = form.title.data
        article.summary = form.summary.data
        article.body = form.body.data
        article.is_published = form.is_published.data
        article.category_id = form.category.data or None

        # Теги — заменяем
        article.tags.clear()
        raw_tags = [t.strip().lower() for t in form.tags.data.split(",") if t.strip()]
        for tag_name in raw_tags:
            tag = Tag.query.filter_by(name=tag_name).first() or Tag(name=tag_name)
            article.tags.append(tag)

        if form.image.data:
            article.image = save_image(form.image.data)

        db.session.commit()
        flash("Статья обновлена.", "success")
        return redirect(url_for("news.article_detail", slug=article.slug))

    # Pre-fill tags
    form.tags.data = ", ".join(t.name for t in article.tags)
    if article.category_id:
        form.category.data = article.category_id
    return render_template("news/article_form.html", form=form, title="Редактировать", article=article)


@news_bp.route("/article/<slug>/delete", methods=["POST"])
@login_required
def article_delete(slug: str):
    article = Article.query.filter_by(slug=slug).first_or_404()
    if article.author != current_user and not current_user.is_admin:
        abort(403)
    db.session.delete(article)
    db.session.commit()
    flash("Статья удалена.", "info")
    return redirect(url_for("news.index"))


# ── Профиль ─────────────────────────────────────────────────────────────────

@news_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ProfileForm(obj=current_user)
    if form.validate_on_submit():
        current_user.username = form.username.data
        if form.avatar.data:
            current_user.avatar = save_image(form.avatar.data, folder="avatars")
        db.session.commit()
        flash("Профиль обновлён.", "success")
        return redirect(url_for("news.profile"))
    my_articles = (
        Article.query.filter_by(author=current_user)
        .order_by(Article.created_at.desc())
        .all()
    )
    return render_template("news/profile.html", form=form, my_articles=my_articles)


# ── Внешние новости (через API) ──────────────────────────────────────────────

@news_bp.route("/external")
def external():
    return render_template("news/external.html")
