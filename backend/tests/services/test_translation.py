"""
tests/services/test_translation.py

As traduções de apoio ao aluno (services/translation/), sem base de dados:

  - as substituições que passam um texto de português do Brasil para português
    europeu (translation.py:_apply_ptpt_fixes);
  - a tradução de um texto para a língua do aluno (translate);
  - as frases feitas que o aluno repete e a sua versão em inglês
    (learner_phrases.py:canned_english), incluindo as que mudam com a edição;
  - o filtro que recusa uma tradução automática mal formada
    (looks_like_usable_english) e a ordem por que translate_to_english tenta as
    três vias.
"""
from unittest.mock import patch

from api.services.translation.learner_phrases import (
    canned_english,
    looks_like_usable_english,
)
from api.services.translation.translation import (
    _apply_ptpt_fixes,
    translate,
    translate_to_english,
)


class PtPtFixesTests:
    """As substituições de português do Brasil para português europeu."""

    # ── Transportes ─────────────────────────────────────────────────────────────

    def test_onibus_para_autocarro(self):
        """"ônibus" passa a "autocarro"."""
        assert "autocarro" in _apply_ptpt_fixes("O ônibus chegou tarde.")

    def test_trem_para_comboio(self):
        """"trem" passa a "comboio"."""
        assert "comboio" in _apply_ptpt_fixes("Apanhei o trem às 8h.")

    def test_metro_para_metro(self):
        """"metrô" passa a "metro"."""
        assert "metro" in _apply_ptpt_fixes("Fui de metrô.")

    def test_caminhao_para_camiao(self):
        """"caminhão" passa a "camião"."""
        assert "camião" in _apply_ptpt_fixes("O caminhão bloqueou a estrada.")

    # ── Tecnologia ──────────────────────────────────────────────────────────────

    def test_celular_para_telemovel(self):
        """"celular" passa a "telemóvel"."""
        assert "telemóvel" in _apply_ptpt_fixes("Esqueci o celular em casa.")

    # ── Alimentação ─────────────────────────────────────────────────────────────

    def test_suco_para_sumo(self):
        """"suco" passa a "sumo"."""
        assert "sumo" in _apply_ptpt_fixes("Quero um suco de laranja.")

    def test_biscoito_para_bolacha(self):
        """"biscoito" passa a "bolacha"."""
        assert "bolacha" in _apply_ptpt_fixes("Comi um biscoito.")

    def test_biscoitos_para_bolachas(self):
        """O plural "biscoitos" passa a "bolachas"."""
        assert "bolachas" in _apply_ptpt_fixes("Comi biscoitos.")

    def test_sorvete_para_gelado(self):
        """"sorvete" passa a "gelado"."""
        assert "gelado" in _apply_ptpt_fixes("Quero um sorvete.")

    # ── Habitação e lugares ─────────────────────────────────────────────────────

    def test_banheiro_para_casa_de_banho(self):
        """"banheiro" passa a "casa de banho"."""
        assert "casa de banho" in _apply_ptpt_fixes("Onde fica o banheiro?")

    def test_banheiros_para_casas_de_banho(self):
        """O plural "banheiros" passa a "casas de banho"."""
        assert "casas de banho" in _apply_ptpt_fixes("O hotel tem 3 banheiros.")

    def test_geladeira_para_frigorifico(self):
        """"geladeira" passa a "frigorífico"."""
        assert "frigorífico" in _apply_ptpt_fixes("A geladeira está cheia.")

    def test_shopping_para_centro_comercial(self):
        """"shopping" passa a "centro comercial"."""
        assert "centro comercial" in _apply_ptpt_fixes("Fui ao shopping.")

    # ── Ortografia ──────────────────────────────────────────────────────────────

    def test_contato_para_contacto(self):
        """"contato" passa a "contacto"."""
        assert "contacto" in _apply_ptpt_fixes("Perdi o contato com ele.")

    def test_fato_para_facto(self):
        """"fato" no sentido de facto passa a "facto"."""
        result = _apply_ptpt_fixes("É um fato conhecido.")
        assert "facto" in result

    def test_direto_para_directo(self):
        """"direto" passa a "directo"."""
        assert "directo" in _apply_ptpt_fixes("Vai direto para casa.")

    def test_projeto_para_projecto(self):
        """"projeto" passa a "projecto"."""
        assert "projecto" in _apply_ptpt_fixes("O projeto foi aprovado.")

    def test_objetivo_para_objectivo(self):
        """"objetivo" passa a "objectivo"."""
        assert "objectivo" in _apply_ptpt_fixes("O objetivo é claro.")

    def test_exato_para_exacto(self):
        """"exato" passa a "exacto"."""
        assert "exacto" in _apply_ptpt_fixes("O valor exato é 10.")

    # ── Preposições ─────────────────────────────────────────────────────────────

    def test_em_frente_de_para_em_frente_a(self):
        """"em frente de" antes de artigo passa a "em frente a"."""
        result = _apply_ptpt_fixes("Parei em frente de um café.")
        assert "em frente a um" in result

    def test_em_frente_de_sua_para_em_frente_da_sua(self):
        """"em frente de sua" passa a "em frente da sua", com a preposição contraída."""
        result = _apply_ptpt_fixes("Ficou em frente de sua casa.")
        assert "em frente da sua" in result

    # ── Maiúsculas ──────────────────────────────────────────────────────────────

    def test_case_insensitive_onibus(self):
        """A substituição também se aplica com a palavra em maiúsculas."""
        assert "autocarro" in _apply_ptpt_fixes("O ÔNIBUS saiu.")

    def test_case_insensitive_celular(self):
        """A substituição também se aplica com a palavra em maiúsculas."""
        assert "telemóvel" in _apply_ptpt_fixes("CELULAR novo.")

    # ── Texto vazio e texto sem substituições ───────────────────────────────────

    def test_texto_vazio_devolve_vazio(self):
        """Um texto vazio continua vazio."""
        assert _apply_ptpt_fixes("") == ""

    def test_texto_sem_substituicoes(self):
        """Um texto que já está em português europeu passa sem alteração."""
        original = "O gato está em cima da mesa."
        assert _apply_ptpt_fixes(original) == original

    def test_multiplas_substituicoes_na_mesma_frase(self):
        """Várias substituições aplicam-se todas na mesma frase."""
        text = "Apanhei o trem e esqueci o celular."
        result = _apply_ptpt_fixes(text)
        assert "comboio" in result
        assert "telemóvel" in result


class TranslateFunctionTests:
    """A tradução de um texto para a língua do aluno."""

    def test_texto_vazio_devolve_vazio(self):
        """Um texto vazio devolve vazio sem chamar o tradutor."""
        assert translate("", "pt-PT") == ""

    def test_linguagem_nao_suportada_devolve_original(self):
        """Uma língua de destino desconhecida devolve o texto original."""
        assert translate("hello", "xx-XX") == "hello"

    def test_lingua_suportada_nao_lanca_excecao_sem_argos(self):
        """
        Uma língua suportada devolve sempre texto: se o tradutor não estiver
        instalado, a excepção é apanhada e volta o texto original.
        """
        with patch("api.services.translation.translation.logger"):
            result = translate("hello world", "pt-PT")
            # O resultado pode ser a tradução ou o original; o que se exige é
            # que seja texto e que não haja excepção.
            assert isinstance(result, str)
            assert len(result) > 0


class CannedEnglishTests:
    """As frases feitas do aluno e a versão em inglês de cada uma."""

    # ── Perguntar o que é para fazer ────────────────────────────────────────────

    def test_o_que_e_para_fazer(self):
        """"o que é para fazer?" tem versão inglesa própria."""
        assert canned_english("o que é para fazer?") == "What do I have to do?"

    def test_o_que_tenho_de_fazer(self):
        """"o que tenho de fazer" dá a mesma versão inglesa."""
        assert canned_english("o que tenho de fazer") == "What do I have to do?"

    def test_nao_sei_o_que_e_para_fazer(self):
        """"não sei o que é para fazer" dá a afirmativa correspondente."""
        assert canned_english("não sei o que é para fazer") == "I don't know what to do."

    # ── Outras frases comuns ────────────────────────────────────────────────────

    def test_nao_sei(self):
        """"não sei" tem versão inglesa própria."""
        assert canned_english("não sei") == "I don't know."

    def test_nao_percebi(self):
        """"não percebi" tem versão inglesa própria."""
        assert canned_english("não percebi") == "I don't understand."

    def test_pedido_de_ajuda(self):
        """"preciso de ajuda" tem versão inglesa própria."""
        assert canned_english("preciso de ajuda") == "I need help, please."

    # ── Maiúsculas, acentos e pontuação ─────────────────────────────────────────

    def test_ignora_maiusculas_e_pontuacao(self):
        """Maiúsculas e pontuação a mais não impedem o reconhecimento da frase."""
        assert canned_english("NÃO PERCEBI!!") == "I don't understand."

    def test_ignora_acentos_em_falta(self):
        """A frase é reconhecida mesmo escrita sem acentos."""
        assert canned_english("nao sei") == "I don't know."

    # ── Frases com uma palavra escolhida pelo aluno ─────────────────────────────

    def test_o_que_significa_palavra(self):
        """"o que significa <palavra>?" dá a pergunta inglesa com a mesma palavra."""
        assert canned_english("o que significa evening?") == "What does evening mean?"

    def test_como_se_diz_palavra(self):
        """"como se diz <palavra> em inglês?" dá a pergunta inglesa com a mesma palavra."""
        assert canned_english("como se diz casa em inglês?") == "How do you say casa in English?"

    def test_frase_longa_nao_entra_no_padrao(self):
        # Uma frase inteira depois de "o que significa" não dá uma pergunta útil.
        """
        Uma frase inteira a seguir a "o que significa" não é reconhecida: não daria uma pergunta útil.
        """
        assert canned_english("o que significa tudo isto que está aqui escrito") == ""

    # ── Espanhol ────────────────────────────────────────────────────────────────

    def test_espanhol_que_hay_que_hacer(self):
        """A frase equivalente em espanhol dá a mesma versão inglesa."""
        assert canned_english("¿qué hay que hacer?") == "What do I have to do?"

    def test_espanhol_no_entiendo(self):
        """A frase equivalente em espanhol dá a mesma versão inglesa."""
        assert canned_english("no entiendo") == "I don't understand."

    # ── Sem correspondência ─────────────────────────────────────────────────────

    def test_frase_desconhecida_devolve_vazio(self):
        """Uma frase que não está na lista devolve vazio."""
        assert canned_english("o meu irmão mora em Braga") == ""

    def test_texto_vazio_devolve_vazio(self):
        """Um texto vazio devolve vazio."""
        assert canned_english("") == ""


class UsableEnglishTests:
    """O filtro que decide se uma tradução automática serve para mostrar."""

    # ── Traduções à letra, que o filtro recusa ──────────────────────────────────

    def test_recusa_traducao_a_letra(self):
        """Uma tradução à letra da estrutura portuguesa é recusada."""
        assert not looks_like_usable_english("What is it to do?", source_is_question=True)

    def test_recusa_pergunta_sem_auxiliar(self):
        """Uma pergunta sem verbo auxiliar é recusada."""
        assert not looks_like_usable_english("What I have to do", source_is_question=True)

    def test_recusa_sujeito_a_seguir_a_palavra_interrogativa(self):
        """Uma pergunta com o sujeito logo a seguir à palavra interrogativa é recusada."""
        assert not looks_like_usable_english("What it means?", source_is_question=True)

    # ── Perguntas bem formadas ──────────────────────────────────────────────────

    def test_aceita_pergunta_com_auxiliar(self):
        """Uma pergunta com palavra interrogativa e auxiliar é aceite."""
        assert looks_like_usable_english("What do I have to do?", source_is_question=True)

    def test_aceita_pergunta_de_sim_ou_nao(self):
        """Uma pergunta de sim ou não começada por modal é aceite."""
        assert looks_like_usable_english("Can you repeat that, please?", source_is_question=True)

    def test_aceita_pergunta_com_grupo_nominal(self):
        """Uma pergunta com grupo nominal depois da palavra interrogativa é aceite."""
        assert looks_like_usable_english("What time does the train leave?", source_is_question=True)

    # ── Afirmativas ─────────────────────────────────────────────────────────────

    def test_aceita_afirmativa(self):
        """Uma afirmativa bem formada é aceite."""
        assert looks_like_usable_english("I don't know what to do.", source_is_question=False)

    # ── Texto que ficou por traduzir ────────────────────────────────────────────

    def test_recusa_texto_na_lingua_do_aluno(self):
        """Texto que ficou por traduzir, na língua do aluno, é recusado."""
        assert not looks_like_usable_english("Não percebi", source_is_question=False)

    def test_recusa_texto_vazio(self):
        """Texto vazio ou só com espaços é recusado."""
        assert not looks_like_usable_english("   ", source_is_question=False)


class TranslateToEnglishTests:
    """A tradução para inglês: frases feitas primeiro, tradução automática depois."""

    def test_frase_feita_nao_chama_o_modelo_nem_o_argos(self, monkeypatch):
        """
        Uma frase feita é respondida pela lista, sem chamar o modelo nem o tradutor automático.
        """
        import api.services.translation.translation as module

        chamou = []
        monkeypatch.setattr(module, "_to_english_with_model", lambda *a: chamou.append("modelo") or "")
        monkeypatch.setattr(module, "_to_english_with_argos", lambda *a: chamou.append("argos") or "")

        assert module.translate_to_english("o que é para fazer?", "pt") == "What do I have to do?"
        assert chamou == []

    def test_usa_o_modelo_antes_do_argos(self, monkeypatch):
        """Fora da lista, a tradução do modelo é usada em vez da do tradutor automático."""
        import api.services.translation.translation as module

        monkeypatch.setattr(module, "_to_english_with_model", lambda *a: "What does this word mean?")
        monkeypatch.setattr(module, "_to_english_with_argos", lambda *a: "What is it to mean?")

        resultado = module.translate_to_english("que quer isto dizer aqui", "pt")
        assert resultado == "What does this word mean?"

    def test_recusa_a_traducao_errada_do_argos(self, monkeypatch):
        """
        Se o modelo não responder e a tradução automática não passar no filtro, não se mostra exemplo nenhum.
        """
        import api.services.translation.translation as module

        monkeypatch.setattr(module, "_to_english_with_model", lambda *a: "")
        monkeypatch.setattr(module, "_to_english_with_argos", lambda *a: "What is it to do?")

        # Não mostrar exemplo nenhum é melhor do que mostrar um exemplo errado.
        assert module.translate_to_english("que se faz aqui agora", "pt") == ""

    def test_lingua_nao_suportada_devolve_vazio(self):
        """Uma língua de origem não suportada devolve vazio."""
        assert translate_to_english("what is this", "en") == ""

    def test_texto_vazio_devolve_vazio(self):
        """Um texto vazio devolve vazio."""
        assert translate_to_english("", "pt") == ""


class VariantPhraseTests:
    """
    As frases feitas cuja versão em inglês muda com a edição do curso: a pista
    "Podes dizer: …" tem de sair na edição que o aluno está a fazer.
    """

    def test_holiday_and_language_course_follow_the_variant(self):
        """
        "de férias" e "num curso de línguas" têm versões diferentes na edição britânica e na americana.
        """
        assert canned_english("de férias", "UK") == "On holiday."
        assert canned_english("de férias", "US") == "On vacation."
        assert canned_english("num curso de línguas", "UK") == "On a language course."
        assert canned_english("num curso de línguas", "US") == "In a language class."

    def test_spanish_too(self):
        """A frase equivalente em espanhol segue a mesma diferença entre edições."""
        assert canned_english("de vacaciones", "UK") == "On holiday."
        assert canned_english("de vacaciones", "US") == "On vacation."

    def test_the_default_is_british_and_an_unknown_variant_falls_back_to_it(self):
        """Sem edição indicada, ou com uma edição desconhecida, sai a versão britânica."""
        assert canned_english("de férias") == "On holiday."
        assert canned_english("de férias", "ZZ") == "On holiday."

    def test_the_phrases_that_do_not_change_are_the_same_in_both(self):
        """As frases que não mudam com a edição dão o mesmo nas duas."""
        for variant in ("UK", "US"):
            assert canned_english("no trabalho", variant) == "At work."
            assert canned_english("nunca", variant) == "Never."
            assert canned_english("em festas", variant) == "At parties."
            assert canned_english("não percebi", variant) == "I don't understand."
