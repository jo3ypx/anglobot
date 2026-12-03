"""
Comando de gestão: show_session

Mostra o estado das sessões de uma conta: os refresh tokens em circulação,
quais estão na lista negra, e a data a partir da qual os access tokens deixaram
de servir.

Serve para responder à pergunta "porque é que esta sessão caiu": um token na
lista negra com outro válido ao lado é uma renovação normal; todos na lista
negra com uma data de corte é um fim de sessão deliberado; nenhum token é uma
conta que nunca entrou.

Uso:
    python manage.py show_session --user testuser
    python manage.py show_session --user testuser --all
"""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

User = get_user_model()


class Command(BaseCommand):
    """Mostra o estado das sessões de uma conta."""

    help = "Mostra os refresh tokens de uma conta e o estado de cada um"

    def add_arguments(self, parser):
        """A conta e quantas linhas mostrar."""
        parser.add_argument("--user", required=True, help="Username da conta")
        parser.add_argument(
            "--all", action="store_true",
            help="Mostra todos os tokens, incluindo os já expirados",
        )

    def handle(self, *args, **options):
        """Lista os tokens em circulação e diz o estado de cada um."""
        if not settings.DEBUG:
            raise CommandError("Este comando só corre com DEBUG=True.")

        from rest_framework_simplejwt.token_blacklist.models import (
            BlacklistedToken, OutstandingToken,
        )

        from api.models import UserProfile

        user = User.objects.filter(username=options["user"]).first()
        if not user:
            raise CommandError(f"Não existe nenhuma conta com o username '{options['user']}'.")

        agora = timezone.now()
        profile = UserProfile.objects.filter(user=user).first()
        corte = getattr(profile, "sessions_valid_from", None)

        self.stdout.write(self.style.SUCCESS(f"Sessões de '{user.username}'"))
        self.stdout.write(
            f"  Corte dos acessos: {corte:%Y-%m-%d %H:%M:%S}" if corte
            else "  Corte dos acessos: nenhum"
        )

        tokens = OutstandingToken.objects.filter(user=user).order_by("-created_at")
        if not options["all"]:
            tokens = tokens.filter(expires_at__gt=agora)

        na_lista_negra = set(
            BlacklistedToken.objects.filter(token__user=user).values_list("token_id", flat=True)
        )

        linhas = list(tokens)
        if not linhas:
            self.stdout.write("  Sem refresh tokens em circulação.")
            return

        validos = 0
        self.stdout.write("")
        self.stdout.write(f"  {'CRIADO EM':<21} {'EXPIRA EM':<21} ESTADO")
        for t in linhas:
            if t.id in na_lista_negra:
                estado = "na lista negra"
            elif t.expires_at <= agora:
                estado = "expirado"
            else:
                estado = "válido"
                validos += 1
            self.stdout.write(
                f"  {t.created_at:%Y-%m-%d %H:%M:%S}   {t.expires_at:%Y-%m-%d %H:%M:%S}   {estado}"
            )

        self.stdout.write("")
        self.stdout.write(f"  Em circulação: {len(linhas)}  |  válidos: {validos}")
        if validos == 0:
            self.stdout.write(self.style.WARNING(
                "  Nenhum token válido: a próxima renovação devolve 401 e a sessão termina."
            ))
