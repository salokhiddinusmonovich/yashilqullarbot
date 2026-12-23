"""
🗺 Разовая починка (23.12.2026): у 23 волонтёров, записанных весной и летом, регион вписан от руки
(«Toshkent», «Samarqand», «Marg'ilon shahar»), а не кодом из TGUser.Region, — мероприятия своего региона они не видели.
Меняем только точно известные написания. Старое значение остаётся в Redis: region:fix:20261223 {id: как было}.
"""
from .models import TGUser

_R = TGUser.Region
KNOWN = {
    "toshkent": _R.TASHKENT_S, "toshkent shahar": _R.TASHKENT_S, "toshkent shahri": _R.TASHKENT_S, "tashkent shahar": _R.TASHKENT_S,
    "samarqand": _R.SAMARKAND, "jizzax": _R.JIZZAKH, "marg'ilon shahar": _R.FARGONA,
}


def _norm(s: str) -> str:
    for ch in "ʻʼ‘’`":
        s = s.replace(ch, "'")
    return " ".join(s.lower().split())


def fix_handwritten() -> int:
    """Возвращает, скольким исправили. Повторный запуск ничего не меняет."""
    from tgbot.services.lang import _sclient
    fixed = 0
    for uid, old in TGUser.objects.exclude(region__isnull=True).exclude(region__in=["", *_R.values]).values_list("id", "region"):
        code = KNOWN.get(_norm(old))
        if not code:
            continue
        _sclient().hsetnx("region:fix:20261223", uid, old)
        fixed += TGUser.objects.filter(id=uid, region=old).update(region=code.value)
    return fixed
