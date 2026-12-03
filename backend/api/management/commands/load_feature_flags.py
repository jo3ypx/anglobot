"""
Comando de gestão: load_feature_flags

Cria na BD as linhas de FeatureFlag de todas as flags conhecidas
(selectors/system/feature_flags.py:KNOWN_FLAGS), desligadas, para ficarem
visíveis no admin antes de algum pedido ao endpoint de feature flags.

Nunca altera "enabled" nem "enabled_until" de flags existentes.
--update-descriptions actualiza a descrição das existentes para o texto
actual do código.

Uso:
    python manage.py load_feature_flags
    python manage.py load_feature_flags --update-descriptions
"""
from django.core.management.base import BaseCommand


class Command(BaseCommand):
    """
    Cria na base de dados as linhas de FeatureFlag que faltam, desligadas,
    sem alterar as que já existem.
    """
    help = "Cria as linhas de FeatureFlag das flags conhecidas (desligadas)"

    def add_arguments(self, parser):
        """--update-descriptions."""
        parser.add_argument(
            "--update-descriptions", action="store_true",
            help="Actualiza a descrição das flags existentes para o texto do código",
        )

    def handle(self, *args, **options):
        """Cria as flags em falta, actualiza descrições se pedido e avisa sobre flags na BD que o código não conhece."""
        from api.models import FeatureFlag
        from api.selectors.system.feature_flags import KNOWN_FLAGS

        created = updated = 0
        for key, description in KNOWN_FLAGS.items():
            flag, was_created = FeatureFlag.objects.get_or_create(
                key=key, defaults={"description": description, "enabled": False},
            )
            if was_created:
                created += 1
                self.stdout.write(self.style.SUCCESS(f" + {key}"))
            elif options["update_descriptions"] and flag.description != description:
                flag.description = description
                flag.save(update_fields=["description", "updated_at"])
                updated += 1
                self.stdout.write(f" ~ {key} (descrição)")

        unknown = list(FeatureFlag.objects.exclude(key__in=list(KNOWN_FLAGS)).values_list("key", flat=True))
        if unknown:
            self.stderr.write(self.style.WARNING(
                f"Flags na BD que o código já não usa: {', '.join(unknown)} (podem ser apagadas no admin)"
            ))
        self.stdout.write(self.style.SUCCESS(f"Concluído — {created} criadas, {updated} descrições actualizadas."))
