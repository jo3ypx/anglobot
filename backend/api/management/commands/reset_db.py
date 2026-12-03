"""
Comando de gestão: reset_db

Apaga e recria vazia a base de dados PostgreSQL de settings.DATABASES["default"]
Apaga TODOS os dados.

Só corre com settings.DEBUG=True, para nunca apagar a base de dados de
produção por engano; --allow-without-debug ultrapassa essa protecção.

Depois de correr: python manage.py migrate

Uso:
    python manage.py reset_db
    python manage.py reset_db --confirm
"""
from __future__ import annotations

import re

import psycopg
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from psycopg import sql


class Command(BaseCommand):
    """
    Liga-se à base de dados de manutenção do PostgreSQL, larga a base de
    dados do projecto e cria-a outra vez vazia.
    """
    help = "Apaga e recria a base de dados configurada. Apaga TODOS os dados"

    def add_arguments(self, parser):
        """--confirm salta o prompt; --allow-without-debug permite correr com DEBUG=False."""
        parser.add_argument("--confirm", action="store_true", help="Salta o prompt de confirmação")
        parser.add_argument(
            "--allow-without-debug", action="store_true",
            help="Permite correr com DEBUG=False (perigoso: pode ser a base de dados de produção)",
        )

    def handle(self, *args, **options):
        """
        Valida o nome da BD, pede confirmação, apaga e recria a BD a partir
        da BD de manutenção "postgres". Não instala extensões: nenhum modelo
        do projecto precisa de alguma.
        """
        if not settings.DEBUG and not options["allow_without_debug"]:
            raise CommandError("DEBUG=False: recusado. Usa --allow-without-debug se tens mesmo a certeza.")

        db = settings.DATABASES["default"]
        db_name = db["NAME"]
        db_user = db["USER"]
        db_password = db["PASSWORD"]
        db_host = db["HOST"] or "localhost"
        db_port = db["PORT"] or "5432"

        if not db_name:
            raise CommandError("DB_NAME não está configurado em settings.")

        # Nomes de base de dados não podem ser parâmetros de query: o
        # formato é validado aqui e o nome entra no SQL via sql.Identifier.
        if not re.fullmatch(r"[A-Za-z0-9_]+", db_name):
            raise CommandError(
                f"Nome de base de dados inválido: '{db_name}'. "
                "Só são aceites letras, números e underscore."
            )

        if not options["confirm"]:
            self.stdout.write(
                self.style.WARNING(
                    f"Isto vai APAGAR PERMANENTEMENTE a base de dados '{db_name}' "
                    f"em {db_host}:{db_port} e recriá-la vazia."
                )
            )
            answer = input("Escreve 'yes' para confirmar: ").strip().lower()
            if answer != "yes":
                self.stdout.write(self.style.ERROR("Abortado."))
                return

        # Ligação à BD de manutenção 'postgres': não é possível apagar a BD a que se está ligado.
        try:
            conn = psycopg.connect(
                dbname="postgres",
                user=db_user,
                password=db_password,
                host=db_host,
                port=db_port,
                autocommit=True,
            )
        except Exception as exc:
            raise CommandError(f"Não foi possível ligar ao PostgreSQL: {exc}")

        try:
            with conn.cursor() as cur:
                # Termina as ligações activas à BD antes de a apagar.
                cur.execute(
                    """
                    SELECT pg_terminate_backend(pid)
                    FROM pg_stat_activity
                    WHERE datname = %s AND pid <> pg_backend_pid();
                    """,
                    (db_name,),
                )

                self.stdout.write(f"A apagar a base de dados '{db_name}'...")
                cur.execute(
                    sql.SQL("DROP DATABASE IF EXISTS {};").format(
                        sql.Identifier(db_name),
                    )
                )

                self.stdout.write(f"A criar a base de dados '{db_name}'...")
                cur.execute(
                    sql.SQL("CREATE DATABASE {};").format(
                        sql.Identifier(db_name),
                    )
                )
        finally:
            conn.close()

        self.stdout.write(self.style.SUCCESS(
            f"Base de dados '{db_name}' recriada com sucesso.\n"
            "Próximo passo: python manage.py migrate"
        ))
