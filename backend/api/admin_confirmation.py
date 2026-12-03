"""
api/admin_confirmation.py

Página intermédia de confirmação para as acções em massa do admin.

O admin do Django só pergunta antes de apagar. Todas as outras acções correm
sobre as linhas seleccionadas assim que se carrega em "Go", sem nada pelo meio:
uma acção que reescreve notas aplicada a cinquenta linhas aplica-se às
cinquenta sem uma única pergunta.

`confirmation_page` põe um passo no meio. Uma acção chama-a primeiro e devolve
o que ela devolver quando não for None; quando for None, o administrador já
confirmou e a acção faz o seu trabalho:

    @admin.action(description="⟳ Reset step to 'lesson_intro'")
    def reset_to_lesson_intro(self, request, queryset):
        page = confirmation_page(
            self, request, queryset,
            title="Reset step to 'lesson_intro'",
            warning="...",
            consequences=["...", "..."],
        )
        if page is not None:
            return page
        ...

O formulário da página reenvia o nome da acção e as linhas seleccionadas, mais
o campo `confirmation`, para o próprio changelist — é o mesmo caminho por onde
a acção entrou, por isso as permissões e a validação do admin são as mesmas.
"""
from __future__ import annotations

from django.contrib.admin import helpers
from django.db.models import QuerySet
from django.template.response import TemplateResponse

# Linhas mostradas na pré-visualização. O total vai sempre no aviso, mesmo
# quando a lista está cortada.
PREVIEW_LIMIT = 20


def confirmation_page(
    modeladmin,
    request,
    queryset: QuerySet,
    *,
    title: str,
    warning: str,
    consequences: list[str],
    irreversible: bool = True,
):
    """
    A página de confirmação da acção, ou None quando o administrador já
    confirmou.

    `title` é o nome da acção como aparece no cabeçalho, `warning` a frase que
    diz o que vai acontecer, e `consequences` a lista do que muda — uma linha
    por efeito, escrita do ponto de vista de quem administra e não do modelo.
    """
    if request.POST.get("confirmation") == "yes":
        return None

    total = queryset.count()
    context = {
        **modeladmin.admin_site.each_context(request),
        "title": title,
        "warning": warning,
        "consequences": consequences,
        "irreversible": irreversible,
        "objects": list(queryset[:PREVIEW_LIMIT]),
        "total": total,
        "hidden": max(0, total - PREVIEW_LIMIT),
        "opts": modeladmin.model._meta,
        "action_name": request.POST.get("action", ""),
        "action_checkbox_name": helpers.ACTION_CHECKBOX_NAME,
        "selected": request.POST.getlist(helpers.ACTION_CHECKBOX_NAME),
        "select_across": request.POST.get("select_across", "0"),
        "media": modeladmin.media,
    }
    return TemplateResponse(request, "admin/action_confirmation.html", context)
