"""Fronteiras locais Linux/WSL: caminhos MEGAHIT, diretórios privados e publicação atômica."""
import os
import re
import tempfile
from contextlib import contextmanager
from pathlib import Path

from .erros import ErroDeUso

_SEGURO_MEGAHIT = re.compile(r"[A-Za-z0-9_./+\-]+\Z")
FLAGS_DIRETORIO = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW


def caminho_megahit(valor):
    """O wrapper 1.2.9 usa shell internamente: argv/-- não protegem metacaracteres."""
    p = Path(valor).expanduser().resolve()
    if not _SEGURO_MEGAHIT.fullmatch(str(p)):
        raise ErroDeUso("MEGAHIT 1.2.9 não aceita este caminho com segurança: "
                        f"{valor}. Use caminho só com letras ASCII, números, /, ., _, + e - "
                        "(sem espaços, vírgulas, aspas ou metacaracteres de shell).")
    return p


@contextmanager
def diretorio_fd(caminho):
    """Abre cada componente com O_NOFOLLOW; mantém uma âncora mesmo se o nome mudar."""
    p = Path(caminho).absolute()
    fd = os.open(p.anchor, FLAGS_DIRETORIO)
    try:
        for componente in p.parts[1:]:
            novo = os.open(componente, FLAGS_DIRETORIO, dir_fd=fd)
            os.close(fd)
            fd = novo
        yield fd
    finally:
        os.close(fd)


def criar_diretorio(caminho):
    """Destino NOVO 0700. Nunca reaproveita nem muda permissões de pasta do usuário.

    Link simbólico numa pasta acima do destino é resolvido (a pasta fica no caminho real, que é o devolvido); o
    destino em si nunca pode ser um link nem existir.
    """
    p = Path(caminho).absolute()
    p.parent.mkdir(parents=True, exist_ok=True)
    p = p.parent.resolve() / p.name
    try:
        with diretorio_fd(p.parent) as fd:
            os.mkdir(p.name, 0o700, dir_fd=fd)
    except FileExistsError as exc:
        raise ErroDeUso(f"a saída {p} já existe; escolha outra pasta NOVA e privada") from exc
    except OSError as exc:
        raise ErroDeUso(f"não foi possível criar pasta privada sem links em {p}: {exc}") from exc
    return p


def escrever_atomico(caminho, conteudo):
    """mkstemp exclusivo 0600, mesmo diretório ancorado, fsync de arquivo e diretório.

    /proc/self/fd é próprio do alvo Linux/WSL; não depende do nome mutável do pai.
    Escritores concorrentes publicam conteúdo completo; o último replace vence.
    """
    p = Path(caminho)
    with diretorio_fd(p.parent) as dfd:
        fd, tmp = tempfile.mkstemp(prefix=f".{p.name}.", suffix=".tmp", dir=f"/proc/self/fd/{dfd}")
        nome = Path(tmp).name
        try:
            with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
                fh.write(conteudo)
                fh.flush()
                os.fsync(fh.fileno())
            os.replace(nome, p.name, src_dir_fd=dfd, dst_dir_fd=dfd)
            os.fsync(dfd)
        finally:
            try:
                os.unlink(nome, dir_fd=dfd)
            except FileNotFoundError:
                pass
