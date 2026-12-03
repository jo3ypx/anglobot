"""
Comando de gestão: expire_token

Recua a data de criação da última ligação por usar para além do prazo dela, e
imprime o token. Serve os testes das ligações expiradas, que de outra forma
obrigavam a esperar o prazo inteiro.

Os dois prazos são diferentes, e o comando usa o de cada tipo:
  email     confirmação do endereço, 24 horas
  password  reposição da password, 30 minutos

Uso:
    python manage.py expire_token --kind email
    python manage.py expire_token --kind password --user testuser
"""
from datetime import timedelta

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError
from django.utils import timezone

User = get_user_model()

# Margem para lá do prazo, para a ligação ficar claramente expirada.
_MARGEM = timedelta(minutes=1)


class Command(BaseCommand):
    """Envelhece a última ligação por usar para além do seu prazo."""

    help = "Envelhece uma ligação de confirmação ou de reposição e imprime o token"

    def add_arguments(self, parser):
        """O tipo de ligação e, em opção, a conta."""
        parser.add_argument(
            "--kind", required=True, choices=["email", "password"],
            help="email (confirmação do endereço) ou password (reposição)",
        )
        parser.add_argument(
            "--user", default=None,
            help="Username da conta; sem ele, usa a ligação por usar mais recente",
        )

    def handle(self, *args, **options):
        """Recua a data de criação da ligação e imprime o token e o link."""
        if not settings.DEBUG:
            raise CommandError("Este comando só corre com DEBUG=True.")

        from api.models import EmailVerificationToken, PasswordResetToken

        if options["kind"] == "email":
            modelo, prazo, rota = EmailVerificationToken, timedelta(hours=24), "email-verify"
        else:
            modelo, prazo, rota = PasswordResetToken, timedelta(minutes=30), "password-reset"

        tokens = modelo.objects.filter(used=False)
        if options["user"]:
            user = User.objects.filter(username=options["user"]).first()
            if not user:
                raise CommandError(f"Não existe nenhuma conta com o username '{options['user']}'.")
            tokens = tokens.filter(user=user)

        token_obj = tokens.order_by("-created_at").first()
        if not token_obj:
            raise CommandError(
                "Não há nenhuma ligação por usar deste tipo. "
                "Pede uma primeiro pela interface e volta a correr o comando."
            )

        nova_data = timezone.now() - prazo - _MARGEM
        modelo.objects.filter(pk=token_obj.pk).update(created_at=nova_data)

        self.stdout.write(self.style.SUCCESS("✓ Ligação envelhecida"))
        self.stdout.write(f"  Tipo       : {options['kind']}")
        self.stdout.write(f"  Conta      : {token_obj.user.username}")
        self.stdout.write(f"  Prazo      : {prazo}")
        self.stdout.write(f"  Criada em  : {nova_data:%Y-%m-%d %H:%M:%S} (recuada)")
        self.stdout.write(f"  Token      : {token_obj.token}")
        self.stdout.write(f"  Link       : http://localhost:5173/{rota}/{token_obj.token}")
        self.stdout.write(
            "  Ao abrir, espera-se 400 com code 'link_expired' — e não 'link_used'."
        )
