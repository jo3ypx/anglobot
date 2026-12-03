"""
api/serializers/curriculum/roadmap.py

Serializers do roadmap (views/curriculum/roadmap.py).

CurriculumUnitSerializer — serializa CurriculumUnit para o roadmap e unit detail.
  lock_status é um campo computado injectado via context pela view;
  under_construction diz se a unidade ainda não está construída
  (selectors/curriculum/curriculum.py:unit_under_construction).

CurriculumLevelSerializer — serializa CurriculumLevel com units aninhadas;
  has_exam diz se o nível tem exame nesta variante
  (selectors/exam/exam.py:exam_levels_available, no context "exam_levels").
"""
from rest_framework import serializers

from ...models import CurriculumLevel, CurriculumUnit
from ...selectors.curriculum.curriculum import unit_is_intro_only, unit_under_construction


class CurriculumUnitSerializer(serializers.ModelSerializer):
    """
    Serializa uma CurriculumUnit para o roadmap e unit detail.

    lock_status é um campo computado injectado pela view via context:
        context={"lock_statuses": {"unit_code": "current"|"completed"|"locked"}}

    Se não estiver no context (ex: unit detail isolado), assume "current".
    """
    # `id` é o código da unidade (ex: "A1_U1"), não a PK: o frontend usa-o
    # nas rotas (/lesson/<id>/<step>) e compara-o com
    # UserProgress.current_unit_code (getStepStatus em roadmapUtils.ts).
    id = serializers.CharField(source="code", read_only=True)
    # Campos calculados, cada um com o seu método get_<campo> abaixo.
    steps = serializers.SerializerMethodField()
    conversation = serializers.SerializerMethodField()
    exercise_types = serializers.SerializerMethodField()
    assessment_types = serializers.SerializerMethodField()
    progress_check = serializers.SerializerMethodField()
    variant_vocabulary = serializers.SerializerMethodField()
    lock_status = serializers.SerializerMethodField()
    under_construction = serializers.SerializerMethodField()
    intro_only = serializers.SerializerMethodField()

    class Meta:
        """Modelo e campos da unidade enviados ao frontend."""

        model = CurriculumUnit
        fields = [
            "id",
            "code",
            "order",
            "title",
            "topic",
            "lock_status",
            "under_construction",
            "intro_only",
            "steps",
            "conversation",
            "exercise_types",
            "assessment_types",
            "progress_check",
            "variant_vocabulary",
        ]

    def get_lock_status(self, obj: CurriculumUnit) -> str:
        """
        Estado da unidade no roadmap, lido de context["lock_statuses"].

        Uma unidade que não conste do contexto fica "locked".
        """
        # lock_statuses: mapa código da unidade → estado, montado pela view.
        lock_statuses: dict = self.context.get("lock_statuses", {})
        return lock_statuses.get(obj.code, "locked")

    def get_steps(self, obj: CurriculumUnit) -> list:
        """
        Steps da unidade: CurriculumUnit.data["steps"], escrito por
        load_lessons (só os guiões do motor das lições). Sem nenhum, lista
        vazia: a unidade não desenha cards.
        """
        return list((obj.data or {}).get("steps") or [])

    def get_under_construction(self, obj: CurriculumUnit) -> bool:
        """
        Context: "variant" (UK/US, por omissão UK) e, opcional,
        "progress_check_units" (units_with_progress_check), para não haver uma
        consulta por unidade.
        """
        return unit_under_construction(
            unit=obj,
            variant=self.context.get("variant", "UK"),
            pc_units=self.context.get("progress_check_units"),
        )

    def get_intro_only(self, obj: CurriculumUnit) -> bool:
        """
        True numa unidade que só tem o step de introdução: o roadmap não desenha
        o cartão do Progress Check nessas unidades.
        """
        return unit_is_intro_only(obj)

    def get_conversation(self, obj: CurriculumUnit) -> dict:
        """Bloco "conversation" de CurriculumUnit.data, ou {} se não existir."""
        return (obj.data or {}).get("conversation", {})

    def get_exercise_types(self, obj: CurriculumUnit) -> list:
        """Lista "exercise_types" de CurriculumUnit.data, ou [] se não existir."""
        return (obj.data or {}).get("exercise_types", [])

    def get_assessment_types(self, obj: CurriculumUnit) -> list:
        """Lista "assessment_types" de CurriculumUnit.data, ou [] se não existir."""
        return (obj.data or {}).get("assessment_types", [])

    def get_progress_check(self, obj: CurriculumUnit) -> dict:
        """Bloco "progress_check" de CurriculumUnit.data, ou {} se não existir."""
        return (obj.data or {}).get("progress_check", {})

    def get_variant_vocabulary(self, obj: CurriculumUnit) -> dict:
        """Bloco "variant_vocabulary" de CurriculumUnit.data, ou {} se não existir."""
        return (obj.data or {}).get("variant_vocabulary", {})


class CurriculumLevelSerializer(serializers.ModelSerializer):
    """
    Serializa um CurriculumLevel com as units activas aninhadas, por order.

    Expõe CurriculumLevel.code como `cefr` e CurriculumLevel.title como
    `label`, os nomes que o frontend espera (RoadmapLevel em useRoadmap.ts).
    """
    cefr = serializers.CharField(source="code", read_only=True)
    label = serializers.CharField(source="title", read_only=True)
    units = serializers.SerializerMethodField()
    has_exam = serializers.SerializerMethodField()
    exam_passed = serializers.SerializerMethodField()

    class Meta:
        """Modelo e campos do nível enviados ao frontend."""

        model = CurriculumLevel
        fields = ["id", "cefr", "label", "description", "units", "has_exam", "exam_passed"]

    def get_has_exam(self, obj: CurriculumLevel) -> bool:
        """True se o código do nível constar de context["exam_levels"]."""
        return obj.code in (self.context.get("exam_levels") or set())

    def get_exam_passed(self, obj: CurriculumLevel) -> bool:
        """
        True se o exame deste nível foi aprovado (context["passed_exam_levels"]).

        É o que certifica o nível: o visto do separador e o cartão do exame
        concluído saem daqui, e não de as unidades estarem todas feitas.
        """
        return obj.code in (self.context.get("passed_exam_levels") or set())

    def get_units(self, obj: CurriculumLevel) -> list:
        """Unidades activas do nível, por ordem, serializadas com o mesmo contexto."""
        # active_units: unidades visíveis do nível, pela ordem do roadmap.
        active_units = obj.units.filter(active=True).order_by("order")
        return CurriculumUnitSerializer(
            active_units,
            many=True,
            context=self.context,
        ).data
