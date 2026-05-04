"""
REST API для новостного сайта.
Эндпоинты:
  GET  /api/articles          — список статей (пагинация: ?page=1&per_page=10)
  GET  /api/articles/<id>     — одна статья
  GET  /api/categories        — список категорий
  GET  /api/search?q=...      — поиск по заголовку и тексту
  GET  /api/external          — новости из стороннего API (NewsAPI)
"""
import requests
from flask import Blueprint, jsonify, request, current_app
from models.models import Article, Category

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _paginate(query):
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 10, type=int)
    per_page = min(per_page, 50)  # не больше 50 за раз
    pagination = query.paginate(page=page, per_page=per_page, error_out=False)
    return pagination


@api_bp.route("/articles")
def get_articles():
    """Список опубликованных статей с пагинацией."""
    query = Article.query.filter_by(is_published=True).order_by(Article.created_at.desc())
    pag = _paginate(query)
    return jsonify({
        "total": pag.total,
        "page": pag.page,
        "pages": pag.pages,
        "articles": [a.to_dict() for a in pag.items],
    })


@api_bp.route("/articles/<int:article_id>")
def get_article(article_id: int):
    """Одна статья по id."""
    article = Article.query.get_or_404(article_id)
    data = article.to_dict()
    data["body"] = article.body
    data["tags"] = [t.name for t in article.tags]
    data["comments_count"] = article.comments.count()
    return jsonify(data)


@api_bp.route("/categories")
def get_categories():
    """Все категории."""
    cats = Category.query.all()
    return jsonify([{"id": c.id, "name": c.name, "slug": c.slug} for c in cats])


@api_bp.route("/search")
def search():
    """Поиск статей по заголовку и тексту."""
    q = request.args.get("q", "").strip()
    if not q:
        return jsonify({"error": "Параметр q обязателен"}), 400
    like = f"%{q}%"
    query = Article.query.filter(
        Article.is_published.is_(True),
        (Article.title.ilike(like) | Article.body.ilike(like)),
    ).order_by(Article.created_at.desc())
    pag = _paginate(query)
    return jsonify({
        "query": q,
        "total": pag.total,
        "articles": [a.to_dict() for a in pag.items],
    })


@api_bp.route("/external")
def external_news():
    """Получение новостей из NewsAPI (сторонний API)."""
    api_key = current_app.config.get("NEWS_API_KEY", "")
    if not api_key:
        return jsonify({"error": "NEWS_API_KEY не настроен"}), 503

    topic = request.args.get("topic", "technology")
    try:
        resp = requests.get(
            "https://newsapi.org/v2/everything",
            params={"q": topic, "pageSize": 10, "language": "ru", "apiKey": api_key},
            timeout=5,
        )
        data = resp.json()
        articles = [
            {
                "title": a.get("title"),
                "description": a.get("description"),
                "url": a.get("url"),
                "image": a.get("urlToImage"),
                "published_at": a.get("publishedAt"),
                "source": a.get("source", {}).get("name"),
            }
            for a in data.get("articles", [])
        ]
        return jsonify({"topic": topic, "articles": articles})
    except requests.RequestException as exc:
        return jsonify({"error": str(exc)}), 502
