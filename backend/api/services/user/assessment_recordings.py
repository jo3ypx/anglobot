"""
api/services/user/assessment_recordings.py

Remoção das gravações de Speaking do exame de nível e do Progress Check — as
que são guardadas fora de AudioRecording, em
`{raiz}/{id do aluno}/{id da sessão}/` (services/exam/exam.py e
services/progress_check/progress_check.py).

**Estas gravações não se guardam.** Servem uma coisa só — a nota de pronúncia,
calculada no momento (services/ai/engines/pronunciation.py) — e a partir daí
são peso morto: ficheiros de voz, encriptados mas ainda assim de voz, a
acumular em disco e em cada cópia de segurança, para uma avaliação que já está
escrita no feedback da sessão. O risco de uma fuga não tem contrapartida
nenhuma, por isso o áudio sai do disco mal a nota esteja feita.

É diferente das gravações das lições e do Practice (AudioRecording): essas o
aluno pede, ouve e apaga quando quiser, e existem para ele — aqui o áudio é um
passo intermédio de uma avaliação, que ninguém volta a abrir.

Chamado de cinco sítios, para nenhuma tentativa deixar ficheiros para trás:
depois de a pronúncia ser avaliada (exame e Progress Check), ao concluir, ao
abandonar, e quando uma sessão presa em "in_progress" é marcada como abandonada
porque o aluno começou outra tentativa.

Apagar nunca pode estragar a resposta do aluno: toda a função engole os erros
de I/O e regista-os. Uma falha a apagar deixa um ficheiro para trás; levantar a
excepção faria falhar a avaliação inteira depois de estar calculada.
"""
from __future__ import annotations

import logging

logger = logging.getLogger(__name__)

# Raiz de armazenamento de cada tipo de avaliação. São separadas de propósito:
# os ids de ExamSession e de ProgressCheckSession são independentes e numa raiz
# só podiam coincidir, apagando o áudio de uma tentativa pela outra.
EXAM_RECORDINGS_ROOT = "exam_recordings"
PROGRESS_CHECK_RECORDINGS_ROOT = "progress_check_recordings"


def assessment_recordings_purge(*, user_id: int, session_id, root: str) -> int:
    """
    Apaga as gravações de Speaking de uma tentativa e devolve quantas saíram.

    Args:
        user_id: o aluno.
        session_id: a sessão de exame ou de Progress Check.
        root: EXAM_RECORDINGS_ROOT ou PROGRESS_CHECK_RECORDINGS_ROOT.

    Returns:
        Quantos ficheiros foram apagados. Zero é um resultado normal e não um
        erro: uma tentativa sem módulo de Speaking, uma em que o microfone
        nunca chegou a gravar, ou uma cujas gravações já tinham saído por outro
        caminho (a função é chamada mais do que uma vez de propósito, e é
        idempotente).
    """
    from django.core.files.storage import default_storage

    folder = f"{root}/{user_id}/{session_id}/"
    try:
        _dirs, files = default_storage.listdir(folder)
    except (FileNotFoundError, NotADirectoryError, OSError):
        return 0

    removed = 0
    for name in files:
        try:
            default_storage.delete(f"{folder}{name}")
            removed += 1
        except OSError:
            # Um ficheiro que não sai fica registado com o caminho, para ser
            # possível ir lá apagá-lo à mão. A avaliação segue na mesma.
            logger.warning(
                "Não foi possível apagar a gravação %s%s", folder, name, exc_info=True,
            )

    # A pasta vazia também sai, quando o backend de armazenamento o permite.
    # Num FileSystemStorage ficaria uma árvore de pastas vazias por sessão; num
    # backend de objectos (S3 e afins) não há pastas e isto não faz nada, daí o
    # except largo.
    try:
        import os

        from django.conf import settings

        path = os.path.join(settings.MEDIA_ROOT, root, str(user_id), str(session_id))
        if os.path.isdir(path):
            os.rmdir(path)
    except OSError:
        pass

    if removed:
        logger.info(
            "Gravações de Speaking apagadas depois da avaliação: %s (%d ficheiros)",
            folder, removed,
        )
    return removed


def exam_recordings_purge(*, user_id: int, session_id) -> int:
    """Apaga as gravações de Speaking de uma sessão do exame de nível."""
    return assessment_recordings_purge(
        user_id=user_id, session_id=session_id, root=EXAM_RECORDINGS_ROOT,
    )


def progress_check_recordings_purge(*, user_id: int, session_id) -> int:
    """Apaga as gravações de Speaking de uma sessão de Progress Check."""
    return assessment_recordings_purge(
        user_id=user_id, session_id=session_id, root=PROGRESS_CHECK_RECORDINGS_ROOT,
    )
