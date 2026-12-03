"""
api/models/user/user.py

Perfil da conta (UserProfile) e progresso do aluno por variante de inglês
(UserProgress).

UserProfile guarda as preferências e os dados de segurança da conta (avatar,
língua, fuso horário, verificação em dois passos). UserProgress guarda o
percurso: nível e unidade actuais, o que já foi concluído, a sequência de dias
e o tempo de estudo, com uma linha por (utilizador, variante).
"""
from django.conf import settings
from django.db import models

from ..base import BaseModel
from ..fields import EncryptedCharField
from ..curriculum.curriculum import CurriculumLevel, CurriculumUnit


class UserProfile(BaseModel):
    """Preferências e dados de segurança de uma conta, um registo por utilizador."""

    # Línguas aceites em `native_language`: a língua materna do aluno, escolhida
    # no primeiro passo do onboarding. É para ela que o botão *Translate* de
    # cada mensagem do bot traduz (services/translation/translation.py), e por
    # isso o inglês não entra na lista — é a língua que se está a aprender, e o
    # ARGOS_LANG_MAP não tem entrada para ela.
    NATIVE_LANGUAGE_CHOICES = [
        ("pt-PT", "Português (PT)"),
        ("pt-BR", "Português (BR)"),
        ("es", "Español"),
    ]

    # Línguas aceites em `ui_language`: a língua em que a interface é
    # apresentada. Tem o inglês, ao contrário da lista acima: um aluno de
    # língua materna portuguesa pode preferir a aplicação em inglês, e é isso
    # que responde no modal do primeiro passo do onboarding.
    UI_LANGUAGE_CHOICES = [
        ("en", "English"),
        ("pt-PT", "Português (PT)"),
        ("pt-BR", "Português (BR)"),
        ("es", "Español"),
    ]

    # Conta a que o perfil pertence.
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="profile",
    )
    # Nome mostrado na app.
    display_name = models.CharField(max_length=150, blank=True)
    # Ficheiro de avatar carregado pelo aluno.
    avatar = models.ImageField(upload_to="avatars/", null=True, blank=True)
    # URL de avatar externo, quando não há ficheiro carregado.
    avatar_url = models.URLField(max_length=500, blank=True)
    # Língua materna do aluno, e destino das traduções do botão *Translate*.
    native_language = models.CharField(max_length=10, choices=NATIVE_LANGUAGE_CHOICES, default="pt-PT")
    # Língua em que a interface é apresentada, independente da materna.
    ui_language = models.CharField(max_length=10, choices=UI_LANGUAGE_CHOICES, default="en")
    # Lista de slugs de Interest escolhidos pelo aluno.
    interests = models.JSONField(default=list, blank=True)
    # Variante de inglês em uso ("UK" ou "US"); escolhe a linha de UserProgress.
    active_variant = models.CharField(max_length=10, default="UK")
    # True depois de o email ser verificado pelo link enviado.
    email_verified = models.BooleanField(default=False)
    # True depois de o onboarding estar concluído.
    onboarding_completed = models.BooleanField(default=False)
    # Aceitação dos termos e a data em que foi dada.
    terms_accepted = models.BooleanField(default=False)
    terms_accepted_at = models.DateTimeField(null=True, blank=True)
    # Fuso horário do browser (IANA, "Europe/Lisbon"), enviado pelo relógio de
    # estudo: o dia da sequência de dias, do estudo por dia e da palavra do dia
    # é o dia local do aluno. Vazio = UTC.
    timezone = models.CharField(max_length=64, blank=True)

    # True quando a verificação em dois passos por TOTP (RFC 6238) está activa;
    # a implementação está em services/account/totp.py.
    two_factor_enabled = models.BooleanField(default=False)
    # Pedido no formulário de registo ("activar a verificação em dois passos").
    # No registo não há sessão nem email verificado, e o segredo TOTP não pode
    # ser mostrado a quem ainda não provou ser dono do email: o que fica aqui é
    # a intenção, e a activação acontece no primeiro acesso, antes do
    # onboarding. Volta a False quando o 2FA fica activo ou quando o
    # utilizador salta o passo.
    two_factor_requested = models.BooleanField(default=False)
    # Data do último "terminar sessão em todos os dispositivos". Os access
    # tokens não são revogáveis (valem ACCESS_TOKEN_LIFETIME), por isso a
    # autenticação recusa os que foram emitidos antes desta data
    # (core/authentication.py): é o que torna o corte imediato em vez de
    # esperar até 30 minutos pela expiração.
    sessions_valid_from = models.DateTimeField(null=True, blank=True)
    # Segredo TOTP, encriptado na base de dados (models/fields.py:
    # EncryptedCharField, chave em core/secret_encryption.py) e em claro para o
    # código. Vazio enquanto a 2FA não estiver activa ou o setup não estiver
    # confirmado.
    totp_secret = EncryptedCharField(max_length=255, blank=True)
    # Códigos de recuperação da 2FA, guardados como hashes (o mesmo hasher de
    # passwords do Django). Cada código é retirado da lista ao ser usado.
    totp_backup_codes = models.JSONField(default=list, blank=True)
    # Códigos TOTP errados dentro da mesma tentativa de login (o mesmo
    # two_factor_token). Posto a zero sempre que é emitido um token novo; ao
    # chegar a TWO_FACTOR_MAX_FAILED_ATTEMPTS (services/account/two_factor.py) a
    # tentativa é invalidada e o aluno tem de confirmar a password outra vez.
    # O contador é por conta, não por endereço IP.
    two_factor_failed_attempts = models.PositiveSmallIntegerField(default=0)

    class Meta:
        """Nomes apresentados no Django admin."""

        verbose_name = "User Profile"
        verbose_name_plural = "User Profiles"

    def __str__(self):
        """Identificação da linha no admin: username da conta."""
        return f"{self.user.username} — profile"


class UserProgress(BaseModel):
    """Percurso de um aluno numa variante de inglês: nível, unidade, conclusões, sequência e tempo de estudo."""

    # Variantes de inglês aceites em `variant`.
    VARIANT_CHOICES = [("UK", "British English"), ("US", "American English")]

    # Aluno a quem o percurso pertence.
    user = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name="progress_records",
    )
    # Variante de inglês deste percurso; um aluno tem uma linha por variante.
    variant = models.CharField(max_length=10, choices=VARIANT_CHOICES, default="UK")

    # Nível dado pelo teste de nivelamento, escrito uma única vez em
    # services/user/user_progress.py:progress_init e nunca mais alterado.
    placement_level = models.CharField(max_length=10, default="A1")
    # Nível mais alto já desbloqueado no roadmap. Sobe no fim do exame de
    # nível, quando ele é aprovado no nível tentado (services/exam/exam.py:
    # exam_complete), e em mais lado nenhum: o Progress Check fecha unidades,
    # o exame fecha o nível. É o que selectors/curriculum/curriculum.py:
    # roadmap_get usa para decidir até onde mostrar o percurso.
    current_roadmap_level = models.CharField(max_length=10, default="A1")

    # Nível actual do aluno.
    current_level = models.ForeignKey(
        CurriculumLevel,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="user_progress",
    )
    # Unidade actual do aluno dentro desse nível.
    current_unit = models.ForeignKey(
        CurriculumUnit,
        on_delete=models.SET_NULL,
        null=True, blank=True,
        related_name="user_progress",
    )
    # Código da unidade actual, derivado da chave estrangeira `current_unit`.
    current_unit_code = models.CharField(max_length=50, blank=True)
    # Step em que o aluno está dentro da unidade actual.
    current_step_id = models.CharField(max_length=50, default="vocabulary")

    # Códigos das unidades concluídas, como lista de strings.
    completed_units = models.JSONField(default=list, blank=True)
    # As mesmas conclusões com data, para a secção de lições concluídas do
    # perfil. Escrito a par de `completed_units` em
    # services/user/user_progress.py:progress_update.
    completed_units_log = models.JSONField(default=list, blank=True)
    # Steps concluídos, como strings "unit_code:step".
    completed_steps = models.JSONField(default=list, blank=True)
    # Os mesmos steps com data e com o relatório do fim de cada um
    # (engine.summary_report: acertos à 1.ª, áreas por cartão e objectivo),
    # escritos a par de `completed_steps`. A chave de cada entrada é "step_key".
    # Lêem o relatório as lições concluídas do perfil e as sugestões do
    # Practice, que tiram dele as áreas a trabalhar.
    completed_steps_log = models.JSONField(default=list, blank=True)
    # Recursos de step já abertos pelo aluno, como strings
    # "unit_code:resource_key" ("A1_U1:vocabulary"). O ponto de notificação no
    # botão do roadmap acende quando o step está concluído e a combinação ainda
    # não está nesta lista, e apaga-se ao abrir o modal respectivo.
    viewed_step_resources = models.JSONField(default=list, blank=True)
    # Resultados dos Progress Checks por unidade.
    progress_checks = models.JSONField(default=dict, blank=True)
    # Resultados dos exames de nível por nível.
    level_tests = models.JSONField(default=dict, blank=True)
    # Voz escolhida para o bot na síntese de fala.
    bot_voice = models.CharField(max_length=100, blank=True)

    # Sequência de dias consecutivos com actividade de aprendizagem (lições,
    # Progress Checks, exame de nível e free talk), registada por
    # services/user/user_progress.py:record_daily_activity a partir de
    # views/chat/chat.py. `last_activity_date` é o último dia contado.
    current_streak = models.PositiveIntegerField(default=0)
    longest_streak = models.PositiveIntegerField(default=0)
    last_activity_date = models.DateField(null=True, blank=True)

    # Tempo de estudo confirmado nesta variante, somado pelo relógio de estudo
    # do browser (POST /api/progress/study-ping/, services/user/study_time.py).
    # last_study_at é a hora do último envio aceite: cada envio soma no máximo
    # o tempo real desde ele, o que impede contar a dobrar com dois separadores.
    total_study_seconds = models.PositiveIntegerField(default=0)
    last_study_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        """Uma linha por (utilizador, variante), com índices de consulta do roadmap."""

        unique_together = ("user", "variant")
        indexes = [
            models.Index(fields=["user", "variant"]),
            models.Index(fields=["current_unit_code"]),
            models.Index(fields=["current_roadmap_level"]),
        ]
        verbose_name = "User Progress"
        verbose_name_plural = "User Progress"

    def sync_unit_code(self) -> None:
        """
        Copia o código de `current_unit` para `current_unit_code`, se houver
        unidade.

        Chamado por UserProgressAdmin.save_model() antes de gravar, para uma
        edição manual no admin manter os dois campos sincronizados. Os serviços
        (progress_init, _advance_unit) definem `current_unit_code`
        directamente sempre que mudam `current_unit`.
        """
        if self.current_unit:
            self.current_unit_code = self.current_unit.code

    def __str__(self):
        """Identificação da linha no admin: id do aluno e variante."""
        return f"{self.user_id} — {self.variant}"
