"""Índice do minimap2 de um genoma (hospedeiro ou contaminantes), opcionalmente dividido em partes.

Com N partes, o filtro passa as leituras por um índice de cada vez, e o pico de memória é o do maior pedaço, não o do
genoma inteiro. Com `preservar`, o genoma é mascarado antes (`mascara`): é o índice de bactérias que não remove fagos.
"""
import json
from contextlib import ExitStack
from pathlib import Path

from . import ferramentas, mascara, memoria, seguranca
from .erros import ErroDeUso
from .fastq import abrir
from .filtro import PRESET
from .entradas import sha256_arquivo as entradas_sha256


# O minimap2 parte o índice quando o FASTA passa de `-I` bases, e com índice partido ele relê as consultas a cada
# parte: o filtro envia as leituras por pipe e cruza o PAF na ordem delas, então precisa de índice de uma parte só.
LIMITE_BASES_POR_INDICE = 8_000_000_000
LOTE_MINIMAP2 = "8G"          # `-I` passado ao minimap2: 8 × 2^30 bases, acima do limite conferido aqui


def comprimentos(fasta):
    """Comprimento de cada sequência (registro com cabeçalho '>') de um FASTA, gzip ou não, na ordem do arquivo."""
    tamanhos = []
    with abrir(fasta) as fh:
        for linha in fh:
            if linha.startswith(">"):
                tamanhos.append(0)
            elif tamanhos:
                tamanhos[-1] += len(linha.strip())
    return tamanhos


def distribuir(tamanhos, partes):
    """Parte de cada sequência e bases por parte: a maior sequência primeiro, sempre na parte mais vazia."""
    cargas = [0] * partes
    parte_de = [0] * len(tamanhos)
    for i in sorted(range(len(tamanhos)), key=lambda i: (-tamanhos[i], i)):
        parte_de[i] = cargas.index(min(cargas))
        cargas[parte_de[i]] += tamanhos[i]
    return parte_de, cargas


def conferir_fasta(fasta, partes=1):
    """Recusa, antes de criar qualquer arquivo: FASTA sem sequência, `--partes` maior que o número de sequências e
    parte grande demais para um índice só do minimap2. Devolve os comprimentos das sequências."""
    tamanhos = comprimentos(fasta)
    n, bases = len(tamanhos), sum(tamanhos)
    if n == 0 or bases == 0:
        raise ErroDeUso(
            f"o FASTA {fasta} não tem nenhuma sequência (faltou o cabeçalho '>' ou as bases estão vazias). "
            "Não é possível criar o índice. Passe um FASTA com ao menos uma sequência.")
    if partes > n:
        raise ErroDeUso(
            f"--partes {partes} é maior que o número de sequências no FASTA ({n}); o índice teria partes vazias. "
            f"Use --partes <= {n}.")
    maior = max(distribuir(tamanhos, partes)[1])
    if maior > LIMITE_BASES_POR_INDICE:
        raise ErroDeUso(
            f"o índice é grande demais para o minimap2: com --partes {partes}, a maior parte teria {maior} bases e o "
            f"limite por parte é {LIMITE_BASES_POR_INDICE} (acima disso o minimap2 parte o índice e o filtro não "
            f"funciona). {_partes_que_cabem(tamanhos)}")
    return tamanhos


def _partes_que_cabem(tamanhos):
    """O que fazer quando a parte passa do limite: o menor `--partes` que cabe, ou dizer que nenhum cabe."""
    if max(tamanhos) > LIMITE_BASES_POR_INDICE:
        return "Há uma sequência sozinha acima do limite: este FASTA não pode ser indexado."
    for partes in range(-(-sum(tamanhos) // LIMITE_BASES_POR_INDICE), len(tamanhos) + 1):
        if max(distribuir(tamanhos, partes)[1]) <= LIMITE_BASES_POR_INDICE:
            return f"Use --partes {partes} ou mais."


def conferir_memoria(tamanhos, partes, livre=None):
    """Recusa, antes de criar a pasta, quando o `minimap2 -d` da maior parte não cabe na memória disponível.

    Sem como medir a memória (fora do Linux), não recusa. A mensagem diz o menor `--partes` que cabe.
    """
    livre = memoria.disponivel() if livre is None else livre
    necessario = memoria.bytes_indice(max(distribuir(tamanhos, partes)[1]))
    if livre is None or necessario <= livre:
        return necessario
    sugestao = next((p for p in range(partes + 1, len(tamanhos) + 1)
                     if memoria.bytes_indice(max(distribuir(tamanhos, p)[1])) <= livre), None)
    o_que_fazer = (f"Use --partes {sugestao} (cada parte é indexada sozinha)" if sugestao else
                   "Nem uma sequência sozinha cabe: rode numa máquina com mais memória livre ou feche outros jobs")
    raise ErroDeUso(
        f"criar o índice com --partes {partes} precisa de cerca de {memoria.gb(necessario)} de memória (maior parte: "
        f"{max(distribuir(tamanhos, partes)[1])} bases) e só há {memoria.gb(livre)} disponíveis. {o_que_fazer}. "
        "No WSL, a memória é metade da RAM do Windows por padrão (`memory=` no .wslconfig).")


def dividir_fasta(fasta, destino, partes):
    """Divide o FASTA em `partes` arquivos de tamanho parecido, sem quebrar sequência (a maior primeiro, na parte mais
    vazia). Devolve os caminhos. Recusa se alguma parte ficaria vazia ou grande demais."""
    parte_de = distribuir(conferir_fasta(fasta, partes), partes)[0]
    destino = seguranca.criar_diretorio(destino)
    arquivos = [destino / f"parte{n + 1}.fna" for n in range(partes)]
    with ExitStack() as stack:
        saidas = [stack.enter_context(open(a, "x")) for a in arquivos]
        with abrir(fasta) as fh:
            atual, i = None, 0
            for linha in fh:
                if linha.startswith(">"):
                    atual, i = saidas[parte_de[i]], i + 1
                if atual:
                    atual.write(linha)
    return arquivos


def construir(minimap2, fasta, destino, partes=1, threads=1, preservar=()):
    """Grava destino/parteN.mmi e destino/indices.json; devolve (caminhos dos índices, máscara feita ou None).

    `preservar`: FASTA(s) de vírus e fagos; o que alinha a eles no genoma vira N antes de indexar. O FASTA mascarado
    é intermediário (sai depois de indexado); o que foi mascarado fica em `indices.json`, chave `mascara`, e os
    intervalos em `mascara.bed`. Com `--preservar`, o disco (e um aviso de janelas/tempo) é conferido antes de criar
    a pasta de saída.
    """
    fasta = Path(fasta).resolve()
    preservar = [Path(p).resolve() for p in preservar]
    conferir_memoria(conferir_fasta(fasta, partes), partes)
    if preservar:
        mascara.conferir_recursos(fasta, preservar, destino)
    destino = seguranca.criar_diretorio(destino)
    minimap2 = str(Path(minimap2).resolve())
    log = destino / "minimap2.log"
    a_indexar, feita = fasta, None
    if preservar:
        a_indexar, feita = mascara.mascarar(minimap2, fasta, preservar, destino / "mascara", log, threads)
        bed = destino / "mascara" / "mascara.bed"
        if bed.is_file():
            bed.rename(destino / "mascara.bed")
            feita = dict(feita, bed="mascara.bed")
    fastas = dividir_fasta(a_indexar, destino / "partes", partes) if partes > 1 else [a_indexar]
    indices = []
    for n, fa in enumerate(fastas, 1):
        indice = destino / f"parte{n}.mmi"
        ferramentas.rodar([minimap2, "-x", PRESET, "-I", LOTE_MINIMAP2, "-t", str(threads), "-d", str(indice), str(fa)],
                          log)
        indices.append(indice)
        if partes > 1:
            fa.unlink()                      # o pedaço do genoma só serve para construir o índice
    if partes > 1:
        (destino / "partes").rmdir()
    if preservar:
        for nome in ("janelas.fna", "mascarado.fna"):
            (destino / "mascara" / nome).unlink()
        (destino / "mascara").rmdir()
    seguranca.escrever_atomico(destino / "indices.json", json.dumps(
        dict(fasta=str(fasta), partes=partes, preset=PRESET, minimap2=ferramentas.VERSOES["minimap2"],
             indices=[i.name for i in indices], mascara=feita,
             conferencia={i.name: dict(bytes=i.stat().st_size, sha256=entradas_sha256(i)) for i in indices}),
        ensure_ascii=False, indent=1) + "\n")
    return indices, feita
