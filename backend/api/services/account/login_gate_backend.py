"""
api/services/account/login_gate_backend.py

Backend de autenticação próprio: aceita login por username ou por email, e
recusa contas com o email por verificar.

Registado em `AUTHENTICATION_BACKENDS` (config/django/base.py) pelo caminho
"api.services.account.login_gate_backend.EmailOrUsernameBackend"; nenhum código
Python o importa directamente, por isso mover este ficheiro obriga a corrigir
essa string.
"""
from django.contrib.auth.models import User


class EmailOrUsernameBackend:
    """
    Autentica por username ou por email, e recusa quem tem o email por
    verificar.

    O endpoint dos tokens usa-o sem saber: recusar devolvendo None faz o
    SimpleJWT responder 401, que o browser mostra como credenciais inválidas.

    Toda a gente passa por aqui, incluindo quem acaba de se registar: o registo
    não emite tokens nem inicia sessão (views/account/auth.py: register_view),
    por isso a primeira entrada é um login como qualquer outro e exige o email
    verificado.
    """

    def authenticate(self, request, username=None, password=None, **kwargs):
        """
        Valida as credenciais e devolve a conta, ou None.

        Args:
            request: o pedido actual.
            username: o username ou o email; a procura por email ignora
                maiúsculas.
            password: a password a verificar.

        Returns:
            A conta autenticada, ou None se não existir, se a password estiver
            errada, se a conta estiver inactiva ou se o email ainda não tiver
            sido verificado.

        Devolver None em todos os casos, em vez de levantar excepção, faz com
        que a resposta seja igual à de uma password errada: não revela se o
        email está registado.
        """
        if not username or not password:
            return None

        # Primeiro pelo username, com correspondência exacta.
        user = User.objects.filter(username=username).first()

        # Se não houver, pelo email, sem olhar a maiúsculas.
        if not user:
            user = User.objects.filter(email__iexact=username).first()

        if not user:
            return None

        if not user.check_password(password) or not user.is_active:
            return None

        # ── O email tem de estar verificado ──────────────────────────────────
        profile = getattr(user, "profile", None)
        if profile is not None and not profile.email_verified:
            # Devolver None, em vez de levantar excepção, faz esta recusa ser
            # igual à de uma password errada: não revela que o email está
            # registado mas por verificar.
            return None

        return user

    def get_user(self, user_id: int):
        """Conta com esta chave primária; None se não existir."""
        return User.objects.filter(pk=user_id).first()
