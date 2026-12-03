"""
Comando de gestão: load_interests

Carrega o catálogo de interesses do onboarding (Interest) a partir de
api/fixtures/onboarding/interests.json.

O ficheiro usa o formato de fixture do Django: uma lista de objectos
{"model": "api.interest", "pk": ..., "fields": {"slug", "label", "icon",
"order", "active"}}. Cada interesse é identificado pelo slug; o "pk" do
ficheiro é ignorado, para não colidir com ids já existentes na BD.

O comando é idempotente: interesses existentes são actualizados, os novos
são criados, e interesses da BD que não estão no ficheiro não são tocados.

Uso:
    python manage.py load_interests
"""
from __future__ import annotations

import json
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.db import transaction

# Ficheiro com o catálogo de interesses.
INTERESTS_FILE = Path(settings.BASE_DIR) / "api" / "fixtures" / "onboarding" / "interests.json"

# Campos de "fields" lidos do ficheiro e o valor usado quando faltam.
FIELD_DEFAULTS = {"label": None, "icon": "", "order": 0, "active": True}


def _read_interests(path: Path) -> list[dict]:
    """
    Lê e valida o ficheiro de interesses.

    Returns:
        Lista de {"slug", "label", "icon", "order", "active"}, pela ordem do ficheiro.

    Raises:
        CommandError: ficheiro em falta ou inválido, entrada sem slug ou
        label, ou slug repetido.
    """
    if not path.exists():
        raise CommandError(f"Ficheiro não encontrado: {path}")
    try:
        raw = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError) as exc:
        raise CommandError(f"Erro a ler {path}: {exc}") from exc
    if not isinstance(raw, list):
        raise CommandError(f"{path} tem de conter uma lista de fixtures")

    interests: list[dict] = []
    seen: set[str] = set()
    for index, item in enumerate(raw, start=1):
        fields = item.get("fields") if isinstance(item, dict) else None
        if not isinstance(fields, dict) or not fields.get("slug") or not fields.get("label"):
            raise CommandError(f"Entrada {index} sem fields.slug ou fields.label")
        if fields["slug"] in seen:
            raise CommandError(f"Slug repetido: {fields['slug']}")
        seen.add(fields["slug"])
        interests.append({
            "slug": fields["slug"],
            **{name: fields.get(name, default) for name, default in FIELD_DEFAULTS.items()},
        })
    return interests


class Command(BaseCommand):
    """
    Carrega o catálogo de Interest do onboarding a partir da fixture JSON,
    criando ou actualizando cada entrada pelo slug.
    """
    help = "Carrega o catálogo de interesses de fixtures/onboarding/interests.json (idempotente)"

    def handle(self, *args, **options):
        """Valida o ficheiro inteiro e grava todos os interesses numa transacção."""
        from api.models import Interest

        interests = _read_interests(INTERESTS_FILE)
        created = updated = 0
        with transaction.atomic():
            for interest in interests:
                _, was_created = Interest.objects.update_or_create(
                    slug=interest["slug"],
                    defaults={k: v for k, v in interest.items() if k != "slug"},
                )
                if was_created:
                    created += 1
                    self.stdout.write(self.style.SUCCESS(f" + criado: {interest['slug']}"))
                else:
                    updated += 1
                    self.stdout.write(f" ~ actualizado: {interest['slug']}")

        self.stdout.write(self.style.SUCCESS(f"\nConcluído — {created} criados, {updated} actualizados."))
