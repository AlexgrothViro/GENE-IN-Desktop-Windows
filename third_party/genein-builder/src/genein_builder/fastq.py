"""Leitura e validação de FASTQ (gzip ou texto) em fluxo e nome do par."""
import gzip
import re
from itertools import zip_longest

from .erros import ErroDeExecucao

_NAO_LETRA_ASCII = re.compile(r"[^A-Za-z]")


def comprimido(caminho):
    """True se o nome termina em .gz, em qualquer caixa (`.FASTQ.GZ` do sequenciador também)."""
    return str(caminho).lower().endswith(".gz")


def abrir(caminho, modo="rt"):
    return gzip.open(caminho, modo) if comprimido(caminho) else open(caminho, modo)


def nome_par(texto):
    """Nome do par a partir do cabeçalho FASTQ ('@nome/1 ...') ou do nome no PAF: sem '@' e sem o sufixo /1 ou /2."""
    n = texto.split()[0].lstrip("@")
    return n[:-2] if n.endswith(("/1", "/2")) else n


def validar_registro(linhas, origem="FASTQ", numero=1):
    """Valida um bloco de 4 linhas FASTQ.

    Aceita qualquer letra ASCII (maiúscula ou minúscula, incluindo códigos IUPAC) sem alterar a sequência; recusa
    sequência vazia, caractere que não é letra, cabeçalho sem '@' e identificador, separador '+' inválido,
    comprimentos diferentes entre sequência e qualidade e qualidade fora do intervalo ASCII 33–126.
    """
    if not linhas[3]:
        raise ErroDeExecucao(f"{origem}, registro {numero}: FASTQ truncado (o último registro tem menos de 4 linhas)")
    cab, seq, mais, qual = (s.rstrip("\r\n") for s in linhas)
    partes_cab = cab[1:].split() if cab.startswith("@") else []
    if not partes_cab:
        raise ErroDeExecucao(f"{origem}, registro {numero}: cabeçalho sem '@' e identificador")
    if not mais.startswith("+"):
        raise ErroDeExecucao(f"{origem}, registro {numero}: linha separadora sem '+'")
    repetido = mais[1:].split()
    if repetido and repetido[0] != partes_cab[0]:
        raise ErroDeExecucao(f"{origem}, registro {numero}: identificador do separador '+' difere do cabeçalho")
    if not seq or not seq.isascii() or _NAO_LETRA_ASCII.search(seq):
        raise ErroDeExecucao(f"{origem}, registro {numero}: sequência vazia ou com caractere que não é letra ASCII")
    if len(qual) != len(seq):
        raise ErroDeExecucao(f"{origem}, registro {numero}: sequência com {len(seq)} pb e qualidade com {len(qual)} caracteres")
    if any(not 33 <= ord(c) <= 126 for c in qual):
        raise ErroDeExecucao(f"{origem}, registro {numero}: qualidade fora do intervalo ASCII 33–126")


def registros(fh, origem="FASTQ"):
    """Registros FASTQ validados em fluxo, cada um como lista de 4 linhas."""
    numero = 0
    try:
        while True:
            r = [fh.readline() for _ in range(4)]
            if not r[0]:
                return
            numero += 1
            validar_registro(r, origem, numero)
            yield r
    except EOFError as e:
        onde = f", depois do registro {numero}" if numero else ""
        raise ErroDeExecucao(
            f"{origem}: FASTQ gzip truncado ou corrompido (o arquivo acaba antes do fim da compactação){onde}. "
            "Nada foi aceito.") from e
    except OSError as e:
        if isinstance(e, (BrokenPipeError, ConnectionError)):
            raise
        raise ErroDeExecucao(f"{origem}: não foi possível ler o FASTQ ({e}). Nada foi aceito.") from e


def pares(r1, r2, erro=ErroDeExecucao):
    """(nome do par, registro de R1, registro de R2) de cada par, em fluxo, com os dois arquivos validados.

    Levanta `erro` se R1 e R2 têm números diferentes de leituras ou se os nomes de um par não batem.
    """
    with abrir(r1) as f1, abrir(r2) as f2:
        for x, y in zip_longest(registros(f1, str(r1)), registros(f2, str(r2))):
            if x is None or y is None:
                raise erro("R1 e R2 têm números diferentes de leituras")
            nome = nome_par(x[0])
            if nome_par(y[0]) != nome:
                raise erro(f"R1 e R2 fora de par: '{nome}' e '{nome_par(y[0])}'")
            yield nome, x, y
