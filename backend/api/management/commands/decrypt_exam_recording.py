"""
Comando de gestão: decrypt_exam_recording

Decifra gravações de Speaking (exame de nível ou Progress Check) para
ficheiros locais, para revisão humana. As gravações estão encriptadas em
storage (core/audio_encryption.py) com a chave AUDIO_ENCRYPTION_KEY.

Só corre no servidor, por quem já tem acesso a essa chave; não há endpoint
HTTP equivalente.

Uso:
    # um ficheiro
    python manage.py decrypt_exam_recording --path exam_recordings/11/49/answer.webm --out /tmp/ouvir.webm

    # todas as gravações de uma sessão do exame
    python manage.py decrypt_exam_recording --user-id 11 --session-id 49 --out-dir /tmp/sessao49/

    # sessão de Progress Check
    python manage.py decrypt_exam_recording --user-id 11 --session-id 7 --root progress_check_recordings --out-dir /tmp/pc7/
"""
from __future__ import annotations

import os

from django.core.files.storage import default_storage
from django.core.management.base import BaseCommand, CommandError

from ._data_commands_shared import EXAM_RECORDINGS_ROOT, PROGRESS_CHECK_RECORDINGS_ROOT


class Command(BaseCommand):
    """
    Decifra para ficheiros locais as gravações de Speaking guardadas
    encriptadas em storage, para revisão humana.
    """
    help = "Decifra gravações de Speaking (exame/Progress Check) para ficheiros locais"

    def add_arguments(self, parser):
        """Modo ficheiro (--path/--out) ou modo sessão (--user-id/--session-id/--root/--out-dir)."""
        parser.add_argument("--path", help="Caminho em storage de um ficheiro (ex: exam_recordings/11/49/answer.webm)")
        parser.add_argument("--out", help="Ficheiro de destino (com --path)")
        parser.add_argument("--user-id", type=int, help="Utilizador da sessão (com --session-id)")
        parser.add_argument("--session-id", type=int, help="Sessão cujas gravações decifrar (com --user-id)")
        parser.add_argument(
            "--root", default=EXAM_RECORDINGS_ROOT,
            choices=[EXAM_RECORDINGS_ROOT, PROGRESS_CHECK_RECORDINGS_ROOT],
            help=f"Raiz de storage (default: {EXAM_RECORDINGS_ROOT})",
        )
        parser.add_argument("--out-dir", help="Pasta de destino no modo sessão (default: pasta actual)")

    def handle(self, *args, **options):
        """Escolhe o modo pelos argumentos presentes e decifra."""
        from api.core.audio_encryption import decrypt_audio

        if options["path"]:
            if not options["out"]:
                raise CommandError("--out é obrigatório com --path")
            self._decrypt_one(options["path"], options["out"], decrypt_audio)
            self.stdout.write(self.style.SUCCESS(f"✓ Decifrado em {options['out']}"))
            return

        if options["user_id"] is None or options["session_id"] is None:
            raise CommandError("Usa --path e --out, ou --user-id e --session-id (com --out-dir opcional).")

        folder = f"{options['root']}/{options['user_id']}/{options['session_id']}/"
        try:
            _dirs, files = default_storage.listdir(folder)
        except (FileNotFoundError, NotADirectoryError, OSError):
            files = []
        if not files:
            raise CommandError(f"Nenhuma gravação em {folder}")

        out_dir = options["out_dir"] or "."
        os.makedirs(out_dir, exist_ok=True)
        for filename in files:
            self._decrypt_one(f"{folder}{filename}", os.path.join(out_dir, os.path.basename(filename)), decrypt_audio)
        self.stdout.write(self.style.SUCCESS(f"✓ {len(files)} gravação(ões) decifradas em {out_dir}"))

    def _decrypt_one(self, storage_path: str, out_path: str, decrypt_audio) -> None:
        """
        Lê um ficheiro de storage, decifra-o e grava-o em `out_path`.

        Raises:
            CommandError: o ficheiro não pode ser lido, ou não pode ser
            decifrado (chave errada, ficheiro corrompido ou gravação que
            nunca foi encriptada — neste último caso o ficheiro original já
            pode ser aberto directamente).
        """
        try:
            with default_storage.open(storage_path, "rb") as fh:
                encrypted = fh.read()
        except (FileNotFoundError, OSError) as exc:
            raise CommandError(f"Não foi possível ler {storage_path}: {exc}") from exc
        try:
            raw = decrypt_audio(encrypted)
        except Exception as exc:  # noqa: BLE001 — qualquer falha de decifra é reportada da mesma forma
            raise CommandError(
                f"Não foi possível decifrar {storage_path}: {exc} "
                "(chave errada, ficheiro corrompido, ou gravação não encriptada)"
            ) from exc
        with open(out_path, "wb") as fh:
            fh.write(raw)
        self.stdout.write(f"  {storage_path} → {out_path}")
