"""Template context processors for this project."""
from django.templatetags.static import static

from .season import get_season, is_festive


def season_branding(request):
    """Время года для шаблонов: знак в шапке, снег и гирлянда меняются сами, как на сайте.
    yq_mark — знак без новогодних украшений (их админка рисует поверх сама)."""
    season, festive = get_season(), is_festive()
    mark = static(f"brand/season-{season}.svg")
    return {"yq_season": season, "yq_festive": festive, "yq_mark": mark,
            "yq_season_logo": static("brand/season-newyear.svg") if festive else mark}
