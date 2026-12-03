"""
tests/services/test_gdpr_file_deletion.py

O apagamento dos ficheiros de uma conta (services/account/gdpr.py).

Os ficheiros são apagados **antes** da linha do `User`, porque os caminhos das
gravações se calculam a partir dela. Um apagamento que falhe não trava os
seguintes — parar a meio deixava a conta por apagar, que é pior —, mas o
caminho que ficou em disco tem de sobreviver à conta: com a linha apagada
deixa de haver por onde o encontrar, e o direito ao apagamento ficava dado por
cumprido quando não foi.

O que estes testes prendem:

 - `_delete_user_files` **devolve os caminhos que não conseguiu apagar**;
 - uma falha **não trava** os apagamentos seguintes;
 - correndo tudo bem, a lista vem vazia.
"""
from types import SimpleNamespace

from api.services.account import gdpr


class _Avatar:
    """Um avatar que falha ou não ao ser apagado."""

    def __init__(self, nome, rebenta=False):
        self.name = nome
        self.rebenta = rebenta

    def delete(self, save=False):
        if self.rebenta:
            raise OSError("disco de leitura apenas")

    def __bool__(self):
        return True


def _instalar(monkeypatch, *, avatar=None, gravacoes=(), caminhos=(), falham=()):
    """
    Substitui tudo o que fala com o disco e com a base de dados.

    `falham` são os caminhos de `default_storage.delete` que levantam.
    """
    apagados = []

    class _Storage:
        def delete(self, path):
            if path in falham:
                raise OSError("disco de leitura apenas")
            apagados.append(path)

    monkeypatch.setattr(
        "django.core.files.storage.default_storage", _Storage(), raising=False,
    )
    monkeypatch.setattr(
        gdpr, "UserProfile",
        SimpleNamespace(objects=SimpleNamespace(
            filter=lambda **kw: SimpleNamespace(
                first=lambda: SimpleNamespace(avatar=avatar) if avatar else None,
            ),
        )),
    )
    monkeypatch.setattr(gdpr, "_list_exam_recording_paths", lambda user: list(caminhos))
    monkeypatch.setattr(gdpr, "_list_progress_check_recording_paths", lambda user: [])
    import api.models as modelos
    monkeypatch.setattr(
        modelos, "AudioRecording",
        SimpleNamespace(objects=SimpleNamespace(filter=lambda **kw: list(gravacoes))),
    )
    return apagados


class ApagamentoDeFicheirosTests:
    """O que `_delete_user_files` devolve, e o que apaga."""

    def test_correndo_tudo_bem_nao_sobra_caminho_nenhum(self, monkeypatch):
        """Sem falhas, a lista vem vazia e os ficheiros foram apagados."""
        apagados = _instalar(
            monkeypatch,
            avatar=_Avatar("avatars/ana.png"),
            caminhos=["exam/1/speaking-1.webm", "exam/1/speaking-2.webm"],
        )
        falhados = gdpr._delete_user_files(SimpleNamespace(id=1))

        assert falhados == []
        assert apagados == ["exam/1/speaking-1.webm", "exam/1/speaking-2.webm"]

    def test_o_caminho_que_falha_e_devolvido(self, monkeypatch):
        """Uma gravação que não se apaga volta na lista, com o caminho."""
        _instalar(
            monkeypatch,
            caminhos=["exam/1/speaking-1.webm", "exam/1/speaking-2.webm"],
            falham={"exam/1/speaking-1.webm"},
        )
        falhados = gdpr._delete_user_files(SimpleNamespace(id=1))

        assert falhados == ["exam/1/speaking-1.webm"]

    def test_uma_falha_nao_trava_as_seguintes(self, monkeypatch):
        """A primeira falha não impede o apagamento das restantes."""
        apagados = _instalar(
            monkeypatch,
            avatar=_Avatar("avatars/ana.png", rebenta=True),
            caminhos=["exam/1/a.webm", "exam/1/b.webm"],
            falham={"exam/1/a.webm"},
        )
        falhados = gdpr._delete_user_files(SimpleNamespace(id=1))

        # O avatar e a primeira gravação falharam; a segunda foi apagada.
        assert falhados == ["avatars/ana.png", "exam/1/a.webm"]
        assert apagados == ["exam/1/b.webm"]
