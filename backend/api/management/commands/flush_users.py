"""
Comando de gestão: flush_users

Apaga todas as contas que não são superuser e tudo o que lhes pertence.
Irreversível.

Os dados na BD são apagados por CASCADE a partir do User (perfil,
progresso, vocabulário, conversas, sessões, tentativas, tokens). Os
ficheiros em storage não têm CASCADE e são apagados explicitamente, com a
mesma lógica usada ao apagar uma conta a pedido do utilizador
(services/account/gdpr.py:_delete_user_files): avatar, ficheiros de
AudioRecording e gravações de Speaking do exame e do Progress Check.

Os Exam/ProgressCheckExam gerados para as sessões apagadas ficam órfãos;
flush_orphan_exams remove-os.

Uso:
    python manage.py flush_users
    python manage.py flush_users --dry-run
    python manage.py flush_users --confirm
"""
from django.contrib.auth import get_user_model
from django.core.management.base import BaseCommand

from ._data_commands_shared import add_confirm_and_dry_run, ask_confirmation

User = get_user_model()


class Command(BaseCommand):
    """
    Apaga todas as contas que não são superuser, os dados que delas
    dependem por CASCADE e os ficheiros que lhes pertencem em storage.
    """
    help = "Apaga todas as contas não-superuser, os seus dados e os seus ficheiros"

    def add_arguments(self, parser):
        """--dry-run e --confirm."""
        add_confirm_and_dry_run(parser)

    def handle(self, *args, **options):
        """Conta, pede confirmação, apaga os ficheiros de cada utilizador e depois as contas."""
        from api.services.account.gdpr import _delete_user_files

        users = User.objects.filter(is_superuser=False)
        count = users.count()
        if count == 0:
            self.stdout.write(self.style.WARNING("Nenhuma conta não-superuser encontrada."))
            return

        summary = [
            f"Contas a apagar: {count} (todas as não-superuser)",
            "Inclui progresso, vocabulário, conversas, sessões, gravações e ficheiros.",
        ]
        if options["dry_run"]:
            self.stdout.write(f"[dry-run] {summary[0]}")
            return
        if not ask_confirmation(self, summary_lines=summary, options=options):
            return

        for user in users.iterator():
            _delete_user_files(user)
        User.objects.filter(is_superuser=False).delete()
        self.stdout.write(self.style.SUCCESS(f"✓ {count} conta(s) apagada(s)."))
        self.stdout.write("Exames gerados que ficaram sem sessão: python manage.py flush_orphan_exams")
