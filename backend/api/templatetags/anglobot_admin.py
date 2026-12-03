"""
api/templatetags/anglobot_admin.py

O cabeçalho das páginas do admin.

O admin do Django desenha um `<h1>{{ title }}</h1>` e mais nada. O título que
lá chega diz o que a página faz ao objecto ("Select user to change") e não diz
onde se está nem o que se pode ali fazer — e nas páginas próprias não chega a
haver título.

Este templatetag monta as três partes que o
`api/templates/admin/anglobot_pagehead.html` desenha:

- a **legenda**, que é o grupo da barra lateral a que a página pertence
  (`NAV_GROUPS`, em api/admin.py). É o que liga o cabeçalho à navegação: quem
  está numa página vê ali o mesmo nome que vê aceso na barra;
- o **título**, o nome plural do modelo na listagem, e o título do Django nas
  outras páginas ("Add user", "Change user", "Delete") — que já dizem a acção;
- a **linha**, tirada de `DESCRICOES_DAS_PAGINAS`, a dizer o que se faz ali.

As páginas que não têm modelo (o índice e a mudança de password) vêm de
`PAGINAS_PROPRIAS`, pelo nome da rota.
"""
from django import template

register = template.Library()


@register.inclusion_tag("admin/anglobot_pagehead.html", takes_context=True)
def anglobot_pagehead(context):
    """As três partes do cabeçalho desta página."""
    # O import é feito aqui e não no topo: este módulo é carregado quando um
    # template o pede, e nessa altura o api/admin.py já correu inteiro.
    from ..admin import DESCRICOES_DAS_PAGINAS, NAV_GROUPS, PAGINAS_PROPRIAS

    titulo = context.get("title") or ""
    subtitulo = context.get("subtitle") or ""
    opts = context.get("opts")

    if opts is None:
        # Página sem modelo. A rota diz qual é.
        pedido = context.get("request")
        nome = getattr(getattr(pedido, "resolver_match", None), "url_name", "")
        legenda, proprio, linha = PAGINAS_PROPRIAS.get(nome, ("", "", ""))
        return {"legenda": legenda,
                "titulo": proprio or titulo,
                "linha": linha,
                "subtitulo": subtitulo}

    nome_classe = opts.object_name
    legenda = next((grupo for grupo, nomes in NAV_GROUPS if nome_classe in nomes), "")
    linha = DESCRICOES_DAS_PAGINAS.get(nome_classe, "")

    # Na listagem o título do Django é "Select user to change", que repete o que
    # a página já mostra. Fica o nome do modelo, o mesmo que está na barra
    # lateral. Nas outras páginas o título diz a acção e é esse que interessa.
    e_listagem = context.get("cl") is not None
    if e_listagem:
        titulo = str(opts.verbose_name_plural).capitalize()

    return {"legenda": legenda, "titulo": titulo, "linha": linha,
            "subtitulo": subtitulo}
