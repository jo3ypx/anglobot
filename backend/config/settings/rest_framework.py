"""config/settings/rest_framework.py — configuração do Django REST Framework."""
from __future__ import annotations

REST_FRAMEWORK = {
    "EXCEPTION_HANDLER": "api.core.exception_handlers.custom_exception_handler",
    # JWTAuthentication do SimpleJWT, mais o corte de sessões: um access token
    # emitido antes de "terminar sessão em todos os dispositivos" é recusado
    # (ver api/core/authentication.py).
    "DEFAULT_AUTHENTICATION_CLASSES": (
        "api.core.authentication.SessionCutoffJWTAuthentication",
    ),
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
    "DEFAULT_THROTTLE_CLASSES": [
        "rest_framework.throttling.AnonRateThrottle",
        "rest_framework.throttling.UserRateThrottle",
    ],
    "DEFAULT_THROTTLE_RATES": {
        "anon": "60/minute",
        "user": "300/minute",
        "register": "5/hour",
        "password_reset": "5/hour",
        # Confirmação da reposição (POST /api/auth/password-reset/confirm/).
        # Mais folgado do que o pedido, por duas razões opostas: aqui não há
        # nada para adivinhar — o token são 48 bytes aleatórios, de uso único
        # e válidos 30 minutos —, e há tentativas legítimas repetidas, porque
        # o browser só confere três das cinco regras (lib/passwordRules.ts: o
        # comprimento, a password só de algarismos e as palavras do contexto)
        # e o servidor recusa ainda a comum e a parecida com os dados da
        # conta. O limite existe para o endpoint não ser gratuito de martelar.
        "password_reset_confirm": "20/hour",
        # Verificação do código no segundo passo do login. Mais apertado do
        # que o limite anónimo genérico: um código de seis dígitos tem apenas
        # um milhão de combinações.
        "two_factor_verify": "5/minute",
        "check_username": "30/minute",
        # Export dos dados pessoais: com as gravações, decifra e comprime todo
        # o áudio do aluno. Três por hora chegam para o direito de acesso e
        # tiram-lhe o valor como ataque de negação de serviço.
        "export_data": "3/hour",
        # Relato de problemas: dispara emails reais, por isso o limite é
        # apertado — sem ele, um pedido repetido pelo frontend inundaria as
        # caixas de correio.
        "bug_report": "5/hour",
        # Endpoints pesados — chamam Ollama ou Piper
        "chat": "30/minute",
        # Turnos das lições (POST /api/lesson/script/): continuar, corrigir e
        # responder — um contador à parte do free talk.
        "lesson": "60/minute",
        # Relógio de estudo (POST /api/progress/study-ping/): o browser envia de
        # 30 em 30 segundos; 4/minuto dá folga a dois separadores.
        "study_ping": "4/minute",
        # Secções guardadas (/api/practice/saved-sections/).
        "saved_sections": "60/minute",
        # Transcrição de voz na conversa: corre o Whisper, com o mesmo custo do
        # Speaking do exame. Tem contador próprio para não competir com o
        # "chat" de texto.
        "chat_transcribe": "20/minute",
        "tts": "60/minute",
        "translate": "60/minute",
        # serve_exam_media e serve_roadmap_media não exigem autenticação: uma
        # tag <audio src=...> ou <img src=...> não envia o cabeçalho
        # Authorization, e exigi-la partiria todo o áudio e as imagens da app.
        # Este limite não substitui autenticação — torna impraticável varrer o
        # banco de conteúdo em pouco tempo, e uma sessão de exame real (cerca
        # de 80 minutos, dezenas de ficheiros) fica bem dentro dele.
        "exam_media": "120/minute",
        "roadmap_media": "120/minute",
    },
}
