"""
Comando de gestão: list_lesson_blocks

Lista os blocos de um guião de lição (LessonStepContent com "engine": 2), pela
ordem em que o motor os percorre, com o `id` de cada um. O `id` é o `block_id`
que o `POST /api/lesson/script/` recebe nas acções `continue`, `grade`,
`answer` e `writing`.

Uso:
    python manage.py list_lesson_blocks --unit A1_U1 --step vocabulary
    python manage.py list_lesson_blocks --unit A1_U1 --variant us
    python manage.py list_lesson_blocks --level A1 --output blocos.txt

Sem --step, mostra todos os steps da unidade. Sem --variant, mostra as duas
variantes. Filtros largos enchem o terminal com mais tabelas do que ele guarda:
--output grava-as num ficheiro em vez de as imprimir.
"""
from io import StringIO
from pathlib import Path

from django.core.management.base import BaseCommand, OutputWrapper
from django.core.management.color import no_style

from ._data_commands_shared import (
    normalize_level, normalize_variant, print_table, unit_lookup,
)
from .load_lessons import _order_steps

# Quantos caracteres do resumo de cada bloco cabem na coluna.
RESUMO_MAX = 60


def _resumo(block: dict) -> str:
    """
    Uma linha que identifica o bloco na tabela: a fala que o abre, ou o campo
    que o distingue quando não tem fala.
    """
    texto = (block.get("text") or "").strip().replace("\n", " ")
    if not texto:
        if block.get("file"):
            texto = block["file"]
        elif block.get("sheet"):
            texto = f"{block['sheet']}/{block.get('section', '')}"
        elif isinstance(block.get("check"), dict):
            texto = f"check: {block['check'].get('kind', '')}"
    return texto[:RESUMO_MAX] + ("…" if len(texto) > RESUMO_MAX else "")


class Command(BaseCommand):
    """Desenha uma tabela dos blocos de cada guião, com a ordem, o id e o tipo."""

    help = "Blocos de um guião de lição, com o id de cada um"

    def add_arguments(self, parser):
        """--unit, --step, --level e --variant."""
        parser.add_argument("--unit", default=None, help="Unidade: 'A1_U1', 'unit_1' ou '1'")
        parser.add_argument("--step", default=None, help="Step da lição (ex.: vocabulary)")
        parser.add_argument("--level", default=None, help="Filtrar por nível")
        parser.add_argument("--variant", default=None, help="Filtrar por variante (uk/us)")
        parser.add_argument(
            "--output", type=str, default=None,
            help="Caminho para gravar as tabelas em vez de as imprimir",
        )

    def handle(self, *args, **options):
        """Filtra os LessonStepContent pedidos e desenha uma tabela por step."""
        from api.models import LessonStepContent

        qs = LessonStepContent.objects.select_related("unit__level").filter(
            active=True, unit__active=True,
        )
        level = normalize_level(options["level"])
        variant = normalize_variant(options["variant"])
        if level:
            qs = qs.filter(unit__level__code=level)
        if variant:
            qs = qs.filter(variant=variant)
        if options["unit"]:
            qs = qs.filter(**unit_lookup(options["unit"]))
        if options["step"]:
            qs = qs.filter(step=options["step"].strip().lower())

        # Só os guiões têm blocos; o conteúdo do fluxo anterior não entra.
        linhas = [
            row for row in qs
            if isinstance(row.content, dict) and row.content.get("blocks")
        ]
        if not linhas:
            self.stdout.write(self.style.WARNING(
                "Nenhum guião encontrado com esses filtros — confirma com list_lessons."
            ))
            return

        ordem_steps = _order_steps({row.step for row in linhas})
        linhas.sort(key=lambda row: (
            row.unit.level.cefr_order, row.unit.order, row.variant,
            ordem_steps.index(row.step),
        ))

        # Com --output, as tabelas vão para um ficheiro: o print_table escreve
        # no `stdout` do comando, por isso é esse que se troca enquanto durar.
        # O estilo passa a `no_style` no mesmo intervalo, para o ficheiro não
        # levar os códigos de cor do terminal.
        destino = options["output"]
        original_stdout, original_style = self.stdout, self.style
        buffer = StringIO()
        if destino:
            self.stdout = OutputWrapper(buffer)
            self.style = no_style()

        for row in linhas:
            self.stdout.write("")
            self.stdout.write(self.style.MIGRATE_HEADING(
                f"{row.unit.code}  {row.variant}  {row.step}"
            ))
            print_table(
                self, ["#", "ID", "TIPO", "RESUMO"],
                [
                    [i, block.get("id", ""), block.get("type", ""), _resumo(block)]
                    for i, block in enumerate(row.content["blocks"])
                ],
            )

        contagem = f"{len(linhas)} guião" if len(linhas) == 1 else f"{len(linhas)} guiões"
        if destino:
            self.stdout, self.style = original_stdout, original_style
            Path(destino).write_text(buffer.getvalue(), encoding="utf-8")
            self.stdout.write(self.style.SUCCESS(f"{contagem} gravado em {destino}"
                                                 if len(linhas) == 1
                                                 else f"{contagem} gravados em {destino}"))
        else:
            self.stdout.write("")
            self.stdout.write(self.style.SUCCESS(contagem))
