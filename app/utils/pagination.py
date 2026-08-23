"""Pagination générique appliquée à toute collection SQLAlchemy."""
from flask import current_app, request


def paginate_query(query, default_per_page: int | None = None, max_per_page: int | None = None):
    """Pagine une requête SQLAlchemy à partir des query params `page`/`per_page`.

    Retourne (items, pagination_meta) où pagination_meta suit le schéma générique
    documenté dans docs/CONCEPTION.md (Question 4).
    """
    default_per_page = default_per_page or current_app.config["PAGINATION_DEFAULT_PER_PAGE"]
    max_per_page = max_per_page or current_app.config["PAGINATION_MAX_PER_PAGE"]

    try:
        page = max(1, int(request.args.get("page", 1)))
    except (TypeError, ValueError):
        page = 1
    try:
        per_page = int(request.args.get("per_page", default_per_page))
    except (TypeError, ValueError):
        per_page = default_per_page
    per_page = max(1, min(per_page, max_per_page))

    pagination = query.paginate(page=page, per_page=per_page, error_out=False)

    meta = {
        "page": pagination.page,
        "per_page": pagination.per_page,
        "total_items": pagination.total,
        "total_pages": pagination.pages,
        "has_next": pagination.has_next,
        "has_prev": pagination.has_prev,
    }
    return pagination.items, meta


def apply_sort(query, model, default_field: str = "id"):
    """Applique un tri à partir du query param `sort` (ex: `sort=-start_time`)."""
    sort_param = request.args.get("sort", default_field)
    descending = sort_param.startswith("-")
    field_name = sort_param.lstrip("-")
    column = getattr(model, field_name, None)
    if column is None:
        column = getattr(model, default_field)
    return query.order_by(column.desc() if descending else column.asc())
