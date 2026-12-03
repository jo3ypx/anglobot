"""
api/selectors/system/feature_flags.py

Leitura pura dos feature flags — sem escrita (escrita é só via Django
Admin, ver api/admin.py:FeatureFlagAdmin).

get_feature_flags() é a ÚNICA função que o resto do código deve chamar
para saber se um flag está "efetivamente" ligado — nunca ler
FeatureFlag.objects diretamente noutro sítio, para a regra especial das
flags "<avaliação>_guard_disabled" (só contam se
settings.EXAM_GUARD_TOGGLE_ALLOWED também for True) ficar num único
sítio, nunca duplicada.
"""
from __future__ import annotations

from django.conf import settings

from ...models import FeatureFlag

# Flags que este endpoint expõe ao frontend — chave: descrição usada ao
# criar a linha automaticamente na BD, se ainda não existir (ver
# _get_or_seed abaixo). Adicionar um novo flag = adicionar uma linha
# aqui, mais o get_or_create fica automático.
KNOWN_FLAGS: dict[str, str] = {
    "word_of_the_day_manual_refresh": (
        "Mostra o botão de refresh manual da Word of the Day. Sem risco "
        "de segurança — cosmético."
    ),
    "exam_guard_disabled": (
        "Desliga as proteções de integridade do Exame de Nível (fullscreen, "
        "teclas, copy/paste, troca de separador, ecrã estendido) para "
        "tirar screenshots de debug. PERIGOSO: afeta TODOS os "
        "utilizadores a fazer o Exame de Nível, não só quem a ligou. "
        "Só tem efeito se EXAM_GUARD_TOGGLE_ALLOWED=True estiver "
        "definido no ambiente do servidor (nunca em produção real) — "
        "ver config/settings/feature_flags.py. A decisão é tomada ao "
        "abrir cada avaliação: ligar ou desligar esta flag não mexe "
        "nas que já estão a decorrer."
    ),
    "progress_check_guard_disabled": (
        "Desliga as proteções de integridade do Progress Check (fullscreen, "
        "teclas, copy/paste, troca de separador, ecrã estendido) para "
        "tirar screenshots de debug. PERIGOSO: afeta TODOS os "
        "utilizadores a fazer um Progress Check, não só quem a ligou. "
        "Só tem efeito se EXAM_GUARD_TOGGLE_ALLOWED=True estiver "
        "definido no ambiente do servidor (nunca em produção real) — "
        "ver config/settings/feature_flags.py. A decisão é tomada ao "
        "abrir cada avaliação: ligar ou desligar esta flag não mexe "
        "nas que já estão a decorrer."
    ),
    "placement_guard_disabled": (
        "Desliga as proteções de integridade do teste de nivelamento (fullscreen, "
        "teclas, copy/paste, troca de separador, ecrã estendido) para "
        "tirar screenshots de debug. PERIGOSO: afeta TODOS os "
        "utilizadores a fazer o nivelamento, não só quem a ligou. "
        "Só tem efeito se EXAM_GUARD_TOGGLE_ALLOWED=True estiver "
        "definido no ambiente do servidor (nunca em produção real) — "
        "ver config/settings/feature_flags.py. A decisão é tomada ao "
        "abrir cada avaliação: ligar ou desligar esta flag não mexe "
        "nas que já estão a decorrer."
    ),
    "mobile_exam_unlocked": (
        "Permite iniciar o Exame de Nível num browser móvel normal, sem "
        "exigir a app instalada como PWA. INTEGRIDADE (não só "
        "conveniência): a exigência de PWA existe porque um separador de "
        "browser normal não garante fullscreen fiável nem deteção de "
        "troca de app tão bem quanto uma PWA instalada — por isso este "
        "flag partilha o MESMO trinco de EXAM_GUARD_TOGGLE_ALLOWED que "
        "<avaliação>_guard_disabled, em vez de ser livre."
    ),
    # Flag equivalente a mobile_exam_unlocked, mas para o Progress Check, que
    # usa o mesmo useAssessmentGuard com ecrã inteiro obrigatório. São flags
    # separadas, como exam_cooldown_bypassed e
    # progress_check_cooldown_bypassed.
    "mobile_progress_check_unlocked": (
        "Permite iniciar o Progress Check num browser móvel normal, sem "
        "exigir a app instalada como PWA. Mesma razão de INTEGRIDADE de "
        "mobile_exam_unlocked (não só conveniência) — flag própria, não "
        "partilhada com o exame, mesmo padrão de exam_cooldown_bypassed/"
        "progress_check_cooldown_bypassed."
    ),
    # O teste de nivelamento corre o mesmo useAssessmentGuard do exame e do
    # Progress Check, com as mesmas protecções, por isso tem a mesma exigência
    # e a mesma flag para a dispensar.
    "mobile_placement_unlocked": (
        "Permite fazer o teste de nivelamento num browser móvel normal, sem "
        "exigir a app instalada como PWA. Mesma razão de INTEGRIDADE de "
        "mobile_exam_unlocked (não só conveniência) — flag própria, não "
        "partilhada com o exame nem com o Progress Check."
    ),
    "exam_cooldown_bypassed": (
        "Ignora o limite de 1 tentativa por semana do Exame de Nível. "
        "Sem risco de integridade (não desliga nenhuma proteção "
        "anti-fraude) — só conveniência para demonstrações."
    ),
    # As duas flags que deixam abrir o Progress Check e o Exame com unidades
    # por fazer. Não afrouxam protecções anti-fraude, mas passam por cima da
    # ordem do percurso: sem isso, passar o Progress Check de outra unidade
    # avançaria o aluno e saltaria uma unidade. Por isso ficam debaixo do mesmo
    # trinco de EXAM_GUARD_TOGGLE_ALLOWED e, enquanto estão ligadas, o
    # progresso não é gravado (services/progress_check/progress_check.py).
    "progress_check_unlocked": (
        "Deixa começar o Progress Check de qualquer unidade, mesmo em "
        "construção, fora da ordem ou já passada, para demonstrações. Uma "
        "tentativa que só exista por causa desta flag fica marcada como "
        "demonstração no histórico do aluno e, mesmo passada, NÃO conclui a "
        "unidade nem avança o percurso. Uma tentativa aberta com a flag "
        "ligada mas numa unidade que já estava disponível é um Progress "
        "Check normal e conta como tal. Só tem efeito com "
        "EXAM_GUARD_TOGGLE_ALLOWED no servidor."
    ),
    "level_exam_unlocked": (
        "Mostra e deixa começar o Exame de Nível mesmo com unidades por "
        "fazer (o roadmap deixa de tapar o lugar do exame com o blur). Uma "
        "tentativa que só exista por causa desta flag fica marcada como "
        "demonstração no histórico do aluno e, mesmo passada, NÃO certifica o "
        "nível nem sobe o roadmap. Uma tentativa aberta com a flag ligada num "
        "nível que já estava completo é um exame normal e conta como tal. Só "
        "tem efeito com EXAM_GUARD_TOGGLE_ALLOWED no servidor."
    ),
    "progress_check_cooldown_bypassed": (
        "Ignora o limite de 1 tentativa a cada 2 dias do Progress Check. "
        "Mesma lógica do exam_cooldown_bypassed."
    ),
}

# Flags cujo valor efetivo depende também de settings.EXAM_GUARD_TOGGLE_ALLOWED
# — nunca True em produção real, mesmo que a linha na BD diga "enabled".
#
# São as que mexem na integridade de uma avaliação: desligar as proteções
# ("<avaliação>_guard_disabled"), dispensar a app instalada ("mobile_…") e
# abrir uma avaliação fora da ordem do percurso ("…_unlocked"). As que só
# dispensam o período de espera ("…_cooldown_bypassed") ficam de fora: não
# desligam nenhuma proteção. O admin lê esta lista (api/admin.py), em vez
# de manter a sua.
GUARDED_BY_MASTER_SWITCH = frozenset(
    key for key in KNOWN_FLAGS
    if key.endswith("_guard_disabled")
    or key.startswith("mobile_")
    or key.endswith("_unlocked")
)


def _get_or_seed(key: str) -> FeatureFlag:
    """
    Flag com esta chave, criando-a desligada e com a descrição conhecida se
    ainda não existir na base de dados.
    """
    flag, _created = FeatureFlag.objects.get_or_create(
        key=key,
        defaults={"description": KNOWN_FLAGS.get(key, ""), "enabled": False},
    )
    return flag


def get_feature_flags() -> dict[str, bool]:
    """
    Valor EFETIVO de cada flag conhecido — já com a regra especial do
    trinco mestre já aplicado. É isto que a view expõe ao frontend.
    """
    result: dict[str, bool] = {}

    for key in KNOWN_FLAGS:
        flag = _get_or_seed(key)
        result[key] = flag.is_active()

    # Trinco mestre: só em staging/demo. Nunca em produção real.
    if not settings.EXAM_GUARD_TOGGLE_ALLOWED:
        for key in GUARDED_BY_MASTER_SWITCH:
            result[key] = False

    return result
