"""
Comando de gestão: reset_onboarding

Repõe uma conta para a configuração inicial poder ser corrida outra vez: apaga
o percurso e volta a marcar a configuração como por fazer. A conta mantém o
endereço confirmado, por isso o portão deixa-a entrar.

A configuração inicial corre uma vez por conta. Sem isto, testá-la obriga a
criar uma conta nova de cada vez, e a criação está limitada a cinco por hora.

O pedido de verificação em dois passos fica sempre num estado conhecido: sem a
flag é limpo, com --two-factor-requested fica pendente, que é o que faz
aparecer o passo do I3 antes da configuração. Nos dois casos o segredo e os
códigos de recuperação anteriores são apagados.

Depois de correr este comando, **limpar o Session Storage do browser**
(F12 → Application → Session Storage): as chaves `anglobot_onboarding` e
`anglobot_onboarding_active` sobrevivem à reposição e fazem o passo dos
interesses e o aviso de conflito entre separadores comportarem-se como se
houvesse uma configuração a meio.

Uso:
    python manage.py reset_onboarding --user testuser
    python manage.py reset_onboarding --user testuser --two-factor-requested
    python manage.py reset_onboarding --user testuser --keep-progress
"""
from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand, CommandError

User = get_user_model()


class Command(BaseCommand):
    """Repõe uma conta para a configuração inicial poder ser corrida de novo."""

    help = "Repõe uma conta para voltar a correr a configuração inicial"

    def add_arguments(self, parser):
        """A conta, o que fazer ao percurso e o pedido de dois passos."""
        parser.add_argument("--user", required=True, help="Username da conta a repor")
        parser.add_argument(
            "--two-factor-requested", action="store_true",
            help=(
                "Deixa o pedido de verificação em dois passos pendente, para o passo do I3 "
                "aparecer. Sem esta flag o pedido é limpo"
            ),
        )
        parser.add_argument(
            "--keep-progress", action="store_true",
            help="Não apaga o percurso; só marca a configuração como por fazer",
        )

    def handle(self, *args, **options):
        """Marca a configuração como por fazer, apaga o percurso e fixa o 2FA."""
        if not settings.DEBUG:
            raise CommandError("Este comando só corre com DEBUG=True.")

        from api.models import UserProfile, UserProgress

        username = options["user"]
        user = User.objects.filter(username=username).first()
        if not user:
            raise CommandError(f"Não existe nenhuma conta com o username '{username}'.")

        profile = UserProfile.objects.filter(user=user).first()
        if not profile:
            raise CommandError(f"A conta '{username}' não tem perfil.")

        # O pedido de verificação em dois passos fica sempre num estado
        # conhecido, ligado ou desligado conforme a flag. Sem o escrever, o
        # comando ficava assimétrico — ligava e não desligava — e uma conta
        # preparada para o passo da verificação em dois passos voltava a
        # mostrá-lo à frente da configuração na corrida seguinte.
        profile.onboarding_completed = False
        profile.two_factor_requested = options["two_factor_requested"]
        profile.two_factor_enabled = False
        profile.totp_secret = ""
        profile.totp_backup_codes = []
        # A língua da interface volta ao inglês, que é o valor com que uma
        # conta nasce. Sem isto, uma corrida anterior que tivesse escolhido
        # *mudar a interface* deixava-a na língua escolhida, e a corrida
        # seguinte começava a configuração já traduzida — o primeiro passo é
        # em inglês de propósito, porque ainda não se sabe que língua a
        # pessoa fala. A língua materna fica como está: é um dado da conta,
        # e o passo 1 escreve-a por cima.
        profile.ui_language = "en"
        profile.save(update_fields=[
            "onboarding_completed", "two_factor_requested",
            "two_factor_enabled", "totp_secret", "totp_backup_codes",
            "ui_language",
        ])

        apagados = 0
        if not options["keep_progress"]:
            apagados, _ = UserProgress.objects.filter(user=user).delete()

        self.stdout.write(self.style.SUCCESS(f"✓ Conta '{username}' reposta"))
        self.stdout.write("  Configuração      : por fazer")
        self.stdout.write(f"  Endereço          : {'confirmado' if profile.email_verified else 'POR CONFIRMAR'}")
        self.stdout.write(f"  Percurso          : {'mantido' if options['keep_progress'] else f'apagado ({apagados} linhas)'}")
        self.stdout.write(f"  Pedido de 2 passos: {'pendente' if profile.two_factor_requested else 'sem pedido'}")
        self.stdout.write(f"  Língua da interface: en (a materna fica {profile.native_language})")
        if not profile.email_verified:
            self.stdout.write(self.style.WARNING(
                "  O endereço está por confirmar: o portão mostra o aviso e não a configuração."
            ))
        self.stdout.write(self.style.WARNING(
            "  Limpa o Session Storage do browser antes de entrar "
            "(anglobot_onboarding e anglobot_onboarding_active)."
        ))
