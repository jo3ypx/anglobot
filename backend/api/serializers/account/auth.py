"""
api/serializers/account/auth.py

Serializers das views de autenticação (views/account/auth.py) e dos campos
de perfil e username (views/account/profile.py).

Os erros de validação levam códigos estáveis, que o exception handler
devolve em extra.field_codes: "password_mismatch", "terms_not_accepted",
"username_invalid_chars", os códigos dos validadores de password do Django
("password_too_short", "password_too_common", "password_entirely_numeric",
"password_too_similar"), o do validador próprio ("password_context_word",
api/core/password_validation.py) e os do DRF ("required", "blank", "invalid",
"min_length", ...).

Os campos de password levam trim_whitespace=False: a password é verificada
exactamente como o utilizador a escreveu, espaços incluídos.
"""
import re

from django.contrib.auth.models import User
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers
from rest_framework.exceptions import ErrorDetail
from rest_framework_simplejwt.serializers import TokenObtainPairSerializer

from ...models import PasswordResetToken, UserProfile


# Interesses: o mínimo do onboarding e do perfil (Interests.tsx, Profile.tsx) e o
# máximo guardado.
INTERESTS_MIN = 2
INTERESTS_MAX = 20


def _validate_new_password(data: dict, user=None) -> None:
    """
    Confirmação igual à password e validadores de AUTH_PASSWORD_VALIDATORS,
    com os códigos de cada falha.

    Args:
        data: o corpo do pedido, com "password" e "confirm_password".
        user: a conta a que a password se destina. O
            UserAttributeSimilarityValidator compara a password com o
            username, o email e o nome, e só o faz quando recebe o
            utilizador: sem ele, essa regra não é aplicada.
    """
    if data["password"] != data["confirm_password"]:
        raise serializers.ValidationError(
            {"confirm_password": ErrorDetail("Passwords do not match.", code="password_mismatch")},
        )
    try:
        validate_password(data["password"], user)
    except DjangoValidationError as exc:
        raise serializers.ValidationError(
            {
                "password": [
                    ErrorDetail(message, code=error.code or "invalid")
                    for error in exc.error_list
                    for message in error.messages
                ],
            },
        ) from exc


class RegisterSerializer(serializers.ModelSerializer):
    """Corpo do registo: email, password com confirmação e aceitação dos termos."""

    # Password nova; mínimo de 8 caracteres, validada em validate().
    password = serializers.CharField(
        write_only=True, required=True, min_length=8, max_length=128,
        trim_whitespace=False, style={"input_type": "password"},
    )
    # Repetição da password, comparada com a anterior.
    confirm_password = serializers.CharField(
        write_only=True, required=True, max_length=128,
        trim_whitespace=False, style={"input_type": "password"},
    )
    # Aceitação dos termos; tem de ser True.
    terms_accepted = serializers.BooleanField(write_only=True, required=True)
    # Opcional: activar a verificação em dois passos. Aqui só fica a intenção
    # (UserProfile.two_factor_requested); a activação é no primeiro acesso.
    two_factor_requested = serializers.BooleanField(write_only=True, required=False, default=False)

    class Meta:
        """Modelo e campos aceites no registo."""

        model = User
        fields = ["email", "password", "confirm_password", "terms_accepted", "two_factor_requested"]
        # O email é obrigatório. No modelo User é blank=True, e daí o DRF
        # geraria o campo como opcional e a aceitar vazio
        # (rest_framework/utils/field_mapping.py:get_field_kwargs).
        extra_kwargs = {"email": {"required": True, "allow_blank": False}}

    def validate_email(self, value):
        """Normaliza o email para minúsculas."""
        return value.lower()

    def validate_terms_accepted(self, value):
        """Recusa o registo se os termos não forem aceites (código "terms_not_accepted")."""
        if not value:
            raise serializers.ValidationError(
                "You must accept the terms and conditions.", code="terms_not_accepted",
            )
        return value

    def validate(self, data):
        """Confirma a password e aplica os validadores do Django."""
        # A conta ainda não existe. Uma instância por gravar chega para a
        # comparação, e o registo grava o email também como username
        # (services/account/registration.py:user_register).
        email = data["email"]
        _validate_new_password(data, User(username=email, email=email))
        return data


# Caracteres aceites num username, em todos os caminhos que o escrevem:
# /check-username/, /set-username/ e PATCH /me/.
USERNAME_PATTERN = re.compile(r"^[a-zA-Z0-9_.-]+$")


def validate_username_chars(value: str) -> str:
    """
    Devolve o username em minúsculas.

    Raises:
        serializers.ValidationError: código "username_invalid_chars" se tiver
        caracteres fora de letras, algarismos, "_", "." e "-".
    """
    if not USERNAME_PATTERN.match(value):
        raise serializers.ValidationError(
            "Only letters, numbers, underscores, dots and hyphens are allowed.",
            code="username_invalid_chars",
        )
    return value.lower()


class CheckUsernameSerializer(serializers.Serializer):
    """Corpo da verificação de disponibilidade de username."""

    # Username a verificar, entre 3 e 30 caracteres.
    username = serializers.CharField(min_length=3, max_length=30)

    def validate_username(self, value):
        """Aceita apenas letras, algarismos, "_", "." e "-", e devolve em minúsculas."""
        return validate_username_chars(value)


class UserProfileSerializer(serializers.ModelSerializer):
    """Perfil devolvido e aceite pelos endpoints de conta, com os campos do User associados."""

    # Campos vindos do User associado ao perfil.
    email = serializers.EmailField(source="user.email", read_only=True)
    user_id = serializers.IntegerField(source="user.id", read_only=True)
    username = serializers.CharField(source="user.username", required=False, min_length=3, max_length=30)
    first_name = serializers.CharField(source="user.first_name", required=False, max_length=150)
    # O apelido é opcional e aceita vazio: o campo anuncia-o ao aluno, e apagá-lo
    # é uma alteração a gravar. Sem allow_blank o PATCH recusava com 400 um nome
    # a que se tirasse o apelido.
    last_name = serializers.CharField(
        source="user.last_name", required=False, allow_blank=True, max_length=150,
    )
    date_joined = serializers.DateTimeField(source="user.date_joined", read_only=True)

    # Variante de inglês em uso. O campo do modelo não tem choices; sem esta
    # declaração o valor chegava ao perfil sem passar por validação nenhuma.
    active_variant = serializers.ChoiceField(choices=["UK", "US"], required=False)

    class Meta:
        """Campos do perfil expostos pela API e os que são só de leitura."""

        model = UserProfile
        fields = [
            "user_id", "email", "username", "first_name", "last_name",
            "date_joined", "avatar", "native_language", "ui_language", "interests",
            "active_variant", "email_verified", "onboarding_completed",
            "terms_accepted", "two_factor_enabled", "two_factor_requested",
        ]
        read_only_fields = [
            "user_id", "email", "date_joined", "email_verified", "terms_accepted",
            # Só muda pelos endpoints de 2FA (views/account/two_factor.py),
            # que exigem o código TOTP ou a password.
            "two_factor_enabled",
        ]

    # Lista de slugs de interesses; validada em validate_interests.
    interests = serializers.ListField(
        child=serializers.CharField(max_length=50),
        required=False,
    )

    def validate_username(self, value):
        """
        Aplica as mesmas regras do /check-username/ e do /set-username/:
        caracteres aceites e username livre.

        `self.instance` é o perfil a actualizar; a própria conta não conta como
        ocupação, para um PATCH que reenvia o username actual não ser recusado.

        Raises:
            serializers.ValidationError: "username_invalid_chars" ou
            "username_taken".
        """
        username = validate_username_chars(value)
        taken = User.objects.filter(username__iexact=username)
        if self.instance is not None:
            taken = taken.exclude(pk=self.instance.user_id)
        if taken.exists():
            raise serializers.ValidationError(
                "This username is already taken.", code="username_taken",
            )
        return username

    def validate_interests(self, value):
        """
        Limpa e valida a lista de interesses.

        Retira vazios e repetidos, corta cada um a 50 caracteres e exige pelo
        menos INTERESTS_MIN (código "interests_too_few"), devolvendo no máximo
        INTERESTS_MAX.
        """
        # cleaned: interesses sem repetidos nem vazios, pela ordem recebida.
        cleaned = list(dict.fromkeys(tag.strip()[:50] for tag in value if tag.strip()))
        if len(cleaned) < INTERESTS_MIN:
            raise serializers.ValidationError(
                f"Choose at least {INTERESTS_MIN} interests.", code="interests_too_few",
            )
        return cleaned[:INTERESTS_MAX]


class PasswordResetRequestSerializer(serializers.Serializer):
    """Corpo do pedido de reposição de password: só o email."""

    # Email da conta a repor.
    email = serializers.EmailField()


class PasswordResetConfirmSerializer(serializers.Serializer):
    """
    Corpo da reposição de password por token enviado por email, para um
    utilizador não autenticado (models/account/auth_token.py:PasswordResetToken).
    """

    # Token recebido no link do email.
    token = serializers.CharField()
    # Password nova e a sua confirmação.
    password = serializers.CharField(
        min_length=8, max_length=128, trim_whitespace=False, style={"input_type": "password"},
    )
    confirm_password = serializers.CharField(
        max_length=128, trim_whitespace=False, style={"input_type": "password"},
    )

    def validate(self, data):
        """Confirma a password e aplica os validadores do Django."""
        # O token diz a que conta a password se destina. Um token
        # inexistente, gasto ou fora de prazo não é recusado aqui: quem o
        # recusa, com o código próprio, é o password_reset_confirm
        # (services/account/password.py). Aqui a conta desconhecida só
        # significa que a comparação com os dados da conta não se faz.
        reset_token = PasswordResetToken.objects.filter(token=data.get("token", "")).first()
        _validate_new_password(data, reset_token.user if reset_token else None)
        return data


class ChangePasswordSerializer(serializers.Serializer):
    """
    Corpo da mudança de password de um utilizador autenticado, a partir das
    definições do perfil. Exige a password actual, além da nova e da
    confirmação.
    """

    # Password actual, confirmada pelo serviço antes da mudança.
    current_password = serializers.CharField(
        max_length=128, trim_whitespace=False, style={"input_type": "password"},
    )
    # Password nova e a sua confirmação.
    password = serializers.CharField(
        min_length=8, max_length=128, trim_whitespace=False, style={"input_type": "password"},
    )
    confirm_password = serializers.CharField(
        max_length=128, trim_whitespace=False, style={"input_type": "password"},
    )

    def validate(self, data):
        """Confirma a password e aplica os validadores do Django."""
        # A conta está autenticada e vem no context do pedido
        # (views/account/auth.py:change_password_view).
        request = self.context.get("request")
        _validate_new_password(data, getattr(request, "user", None))
        return data


class EmailVerifyResendSerializer(serializers.Serializer):
    """Corpo do reenvio do email de verificação (POST /api/auth/email-verify/resend/)."""

    # Email para onde reenviar; pode vir vazio.
    email = serializers.EmailField(required=False, allow_blank=True, default="")


class DeleteAccountSerializer(serializers.Serializer):
    """
    Corpo da eliminação de conta (POST /api/auth/delete-account/).

    O campo é opcional aqui; a obrigatoriedade da password é verificada em
    services/account/gdpr.py:delete_user_account.
    """

    # Password actual, exigida pelo serviço.
    password = serializers.CharField(
        required=False, allow_blank=True, default="", trim_whitespace=False,
    )


class CookieTokenObtainPairSerializer(TokenObtainPairSerializer):
    """
    Corpo do login (POST /api/token/), usado por
    views/account/auth.py:CookieTokenObtainPairView.

    Substitui o campo de password do SimpleJWT por um que não corta espaços e
    que recusa mais de 128 caracteres.
    """

    def __init__(self, *args, **kwargs):
        """Redefine o campo de password depois de o SimpleJWT montar os seus."""
        super().__init__(*args, **kwargs)
        self.fields["password"] = serializers.CharField(
            write_only=True, max_length=128, trim_whitespace=False,
            style={"input_type": "password"},
        )
