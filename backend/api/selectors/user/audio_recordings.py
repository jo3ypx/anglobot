"""
api/selectors/user/audio_recordings.py

Leitura pura sobre AudioRecording — sem escrita.

NOTA (separação de domínios): ver nota completa em
selectors/user/vocabulary.py. As gravações e o vocabulário são dois domínios
sem relação entre si, e por isso ficam em ficheiros separados.
"""
from __future__ import annotations

from ...models import AudioRecording


def recordings_list(
    *, user, unit_id: str | None = None, variant: str = "UK", step: str | None = None,
    exercise_key: str | None = None, recording_type: str | None = None,
) -> list[dict]:
    """
    Gravações do aluno, filtradas pelos argumentos dados.

    Args:
        user: o aluno.
        unit_id: código da unidade; None devolve as gravações de todas as
            unidades dessa variante.
        variant: variante de inglês.
        step: step da lição. `""` pede as gravações que não vieram de uma lição
            (as do Practice) e None não filtra por step — são pedidos
            diferentes.
        exercise_key: exercício oral a que a gravação pertence.
        recording_type: "reading", "speaking" ou "pronunciation".

    Returns:
        As gravações da mais antiga para a mais recente, numeradas por essa
        ordem.

    O áudio dos exames de nível e dos Progress Checks nunca aparece aqui: é
    gravado por um caminho próprio, fora de AudioRecording.
    """
    qs = AudioRecording.objects.filter(user=user, variant=variant)
    if unit_id:
        qs = qs.filter(unit_code=unit_id)
    # step="" pede as gravações que NÃO vieram de uma lição (as do Practice);
    # step=None não filtra. Os dois são pedidos diferentes, por isso a
    # distinção entre "" e None conta aqui.
    if step is not None:
        qs = qs.filter(step=step)
    # A tabela de um exercício oral pede as dele; a da leitura pede o tipo.
    if exercise_key is not None:
        qs = qs.filter(exercise_key=exercise_key)
    if recording_type:
        qs = qs.filter(recording_type=recording_type)
    # Mais antiga primeiro: a tabela numera as linhas 1, 2, 3 pela ordem em que
    # foram feitas, que é como o aluno as pensa.
    recordings = qs.order_by("created_at", "order")
    result = []
    for r in recordings:
        entry = {
            "id": r.id, "recording_type": r.recording_type,
            "order": r.order, "duration": r.duration,
            "level": r.level, "unit_code": r.unit_code,
            "step": r.step,
            "exercise_key": r.exercise_key,
            "created_at": r.created_at,
            # Veredicto de inteligibilidade, quando existe: True, False ou
            # None ("não sei"). Nunca uma nota.
            "clear": (r.feedback or {}).get("clear"),
        }
        # SECURITY: nunca audio_file.url, seja qual for o tipo. São duas
        # razões independentes, e cada uma delas chegava:
        #  - o ficheiro está encriptado (core/audio_encryption.py), por isso
        #    esse URL devolveria bytes ilegíveis;
        #  - um URL do storage é servido pelo nginx sem verificação nenhuma de
        #    user=user, e os nomes são previsíveis
        #    ("speaking_<id do aluno>_<unidade>_<variante>_<n>.webm"): basta
        #    adivinhar um para ouvir a voz de outro aluno.
        # play_url aponta para o endpoint autenticado que filtra por
        # utilizador e decifra (views/user/audio_recordings.py:play_recording).
        entry["audio_file"] = None
        entry["play_url"] = f"/api/recordings/{r.id}/play/"
        result.append(entry)
    return result
