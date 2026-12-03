"""
api/serializers/__init__.py

Pacote dos serializers, organizado por domínio (account, chat, curriculum,
exam, lesson, placement, practice, progress_check, translation, tts, user).

Não re-exporta nada de propósito: cada view importa directamente do submódulo
respectivo (`from ...serializers.account.auth import X`).
"""
