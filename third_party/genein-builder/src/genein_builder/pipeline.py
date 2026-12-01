"""O `run`: portões de disco e de memória do filtro → conferência dos pares → filtro em cascata → montagem
(--min-contig-len 1 fixo) → pares não montados → limpeza dos intermediários do MEGAHIT → resumo.

Saída (nomes relativos à pasta de saída):
  manifesto_execucao.json           gravado atomicamente desde o início (estado: em_execucao → concluido/falhou)
  RESUMO.txt, resumo.json           gravados atomicamente no fim; sem eles, a execução não terminou
  contigs.fasta, contigs.tsv        contigs >= 200 pb (contig_1 .. contig_M)
  fragmentos/fragmentos.fasta, .tsv todos os registros >= 50 pb (contig_1 .. contig_N), com a cobertura de k-mers do MEGAHIT
  fragmentos/fragmentos_restritos.* registros < 50 pb (restrito_1 .. restrito_K), com restricao=ESPECIFICIDADE_NAO_VALIDADA
  nao_montadas_R1.fq.gz, _R2.fq.gz  pares que sobraram do filtro e não têm as duas leituras ponta a ponta em fragmentos.fasta
  filtradas_R1.fq.gz, _R2.fq.gz     só quando há filtro
  logs/                             mensagens do minimap2 e do MEGAHIT
  intermediarios/megahit/           FASTA bruto, log e opções do MEGAHIT; o resto é apagado só quando tudo termina bem

Nada sai sem aparecer: todo registro do MEGAHIT vai para fragmentos.fasta ou fragmentos_restritos.fasta; todo par de
entrada é contado como removido pelo filtro (por motivo), montado ou não montado, e o RESUMO.txt mostra a soma. O que
o programa não regrava (pares removidos pelo filtro) está dito no RESUMO.txt.
"""
import time
import sys
import warnings
from contextlib import contextmanager
from functools import partial

from . import __version__, disco, entradas, ferramentas, filtro, memoria, montagem, resumo, seguranca
from .erros import ErroDeExecucao


def executar(r1, r2, saida, hospedeiro=(), contaminantes=(), threads=1, minimap2=None, megahit=None, comando="",
             ignorar_memoria_montagem=False):
    """Roda o pipeline e devolve o dicionário do resumo. Valida as entradas e o disco antes de criar a saída."""
    entradas.conferir_saida(saida)  # recusa a saída que já existe ou é link, antes de resolver o caminho;
    # link numa pasta acima (/home → /dados/home, por exemplo) é resolvido abaixo e a saída fica no caminho real
    ferramentas.PICOS_KB.clear()
    r1, r2, saida = map(seguranca.caminho_megahit, (r1, r2, saida))
    antes = _conferir_antes_da_saida(r1, r2, saida, hospedeiro, contaminantes, minimap2, megahit,
                                     ignorar_memoria_montagem)
    cascata, minimap2, megahit = antes["cascata"], antes["minimap2"], antes["megahit"]

    saida = seguranca.criar_diretorio(saida)
    logs, inter = saida / "logs", saida / "intermediarios"
    logs.mkdir(mode=0o700)
    inter.mkdir(mode=0o700)
    with seguranca.diretorio_fd(inter) as inter_fd:
        segundos = {}
        estado_memoria = dict(ignorar_memoria_montagem_solicitado=bool(ignorar_memoria_montagem),
                              portao_filtro=antes["portao_filtro"], portao_montagem=dict(estado="ainda_nao_avaliado"))
        manifesto = partial(resumo.gravar_manifesto, saida, __version__, time.time(), comando=comando,
                            segundos_etapas=segundos, memoria=estado_memoria)
        amostrador = disco.Amostrador(saida)
        amostrador.iniciar()
        etapa = partial(_etapa, manifesto=manifesto, segundos=segundos, amostrador=amostrador)
        try:
            with etapa("filtro"):
                etapas, pares_entrada, sobraram, (f1, f2) = _filtrar(
                    minimap2, cascata, r1, r2, saida, inter, logs / "minimap2_filtro.log", threads)

            with etapa("montagem"):
                portao = _portao_montagem(f1, sobraram, ignorar_memoria_montagem, ja_avaliado=antes["portao_montagem"])
                estado_memoria["portao_montagem"] = portao
                manifesto(estado="em_execucao", status="em_execucao", etapa="montagem")
                if portao["estado"] == "recusa_ignorada":
                    print("AVISO: RECUSA DE MEMÓRIA IGNORADA; confira estimativa e disponibilidade no manifesto.",
                          file=sys.stderr)
                todos_contigs = []
                if sobraram is None or sobraram > 0:      # o MEGAHIT não aceita entrada sem leituras
                    todos_contigs = montagem.ler_contigs(
                        montagem.montar(megahit, f1, f2, inter / "megahit", logs / "megahit.log", threads))
                validados, contigs_200, restritos = montagem.gravar_produtos_montagem(todos_contigs, saida)

            with etapa("nao_montadas"):
                pares_filtrados, pares_montados, bases = _separar_nao_montadas(
                    minimap2, f1, f2, saida, logs / "minimap2_contigs.log", threads, bool(validados), sobraram)

            # tudo terminou bem: só agora os intermediários do MEGAHIT podem sair
            antes_da_limpeza = amostrador.amostrar()
            amostrador.parar()

            status = resumo.status_manifesto(len(contigs_200), len(validados), len(restritos))
            r = dict(
                versao=__version__, status=status, comando=comando,
                ferramentas=dict(ferramentas.VERSOES),
                montagem=dict(argumentos=montagem.argumentos(),
                              min_contig=montagem.MIN_CONTIG, min_fragmento=montagem.RESTRITO),
                leituras=dict(pares_entrada=pares_filtrados if pares_entrada is None else pares_entrada, filtro=etapas,
                              pares_filtrados=pares_filtrados, pares_montados=pares_montados,
                              pares_nao_montados=pares_filtrados - pares_montados,
                              bases_filtradas=bases.get("entrada", 0),
                              bases_nao_montadas=bases.get("mantidas", 0)),
                **_produtos(validados, contigs_200, restritos),
                arquivos=_arquivos(bool(cascata), (inter / "megahit").exists()),
                segundos=segundos,
                recursos=dict(
                    disco=dict(previsto_bytes=antes["disco_previsto"], livre_no_inicio_bytes=antes["disco_livre"],
                               pico_amostrado_bytes=amostrador.pico, amostras=amostrador.amostras,
                               intervalo_amostragem_s=amostrador.intervalo,
                               antes_da_limpeza_bytes=antes_da_limpeza, final_bytes=disco.tamanho(saida)),
                    memoria=_memoria(antes["portao_filtro"], portao, bases.get("entrada", 0))))
            resumo.gravar(saida, r)
            manifesto(estado="concluido", status=status,
                      restritos=dict(arquivos=ARQUIVOS_RESTRITOS, restricao=montagem.MARCA_RESTRICAO,
                                     comprimento_menor_que_pb=montagem.RESTRITO, registros=len(restritos)))
        except KeyboardInterrupt:
            # Ctrl+C, SIGTERM ou terminal fechado (o cli converte os sinais): o manifesto não fica em_execucao.
            manifesto(estado="interrompido", status="falhou", erro="execução interrompida por sinal ou pelo usuário")
            raise
        except Exception as exc:
            manifesto(estado="falhou", status="falhou", erro=str(exc))
            raise
        finally:
            amostrador.parar()

        # Os produtos E os relatórios já foram gravados: uma falha neles não pode apagar diagnóstico.
        # A limpeza e a atualização da telemetria são pós-processamento; não invalidam produtos concluídos.
        try:
            montagem.limpar_intermediarios(inter / "megahit", inter_fd=inter_fd, saida=saida)
            r["recursos"]["disco"]["final_bytes"] = disco.tamanho(saida)
            resumo.gravar(saida, r)
        except OSError as exc:
            warnings.warn(f"Produtos concluídos, mas a limpeza/telemetria final não terminou: {exc}. "
                          "Confira intermediarios/megahit; os valores de disco do resumo podem ser anteriores à limpeza.",
                          RuntimeWarning)
        return r


def _conferir_antes_da_saida(r1, r2, saida, hospedeiro, contaminantes, minimap2, megahit, ignorar_memoria_montagem):
    """Tudo o que pode recusar a execução antes de existir qualquer arquivo de saída: entradas, índices, ferramentas,
    disco, memória do filtro e, sem filtro, memória da montagem. Devolve o que as etapas seguintes usam."""
    entradas.conferir_pares(r1, r2)
    entradas.conferir_saida(saida)
    cascata = [("hospedeiro", i) for i in entradas.resolver_indices(hospedeiro)] + \
              [("contaminantes", i) for i in entradas.resolver_indices(contaminantes)]
    minimap2 = ferramentas.localizar("minimap2", minimap2)
    megahit = str(seguranca.caminho_megahit(ferramentas.localizar("megahit", megahit)))
    disco_previsto, disco_livre = disco.conferir(r1, r2, saida, bool(cascata))
    portao_filtro = memoria.conferir_filtro([indice for _, indice in cascata])
    _avisar(portao_filtro, ignorar_memoria_montagem)
    if not cascata:
        memoria.limite_megahit()  # o mínimo operacional precisa caber
    pares = entradas.contar_pares(r1, r2, disco.pasta_existente(saida))   # FASTQ inteiro conferido antes da saída
    portao_montagem = None if cascata else memoria.conferir_montagem(r1, pares, ignorar=ignorar_memoria_montagem)
    return dict(cascata=cascata, minimap2=minimap2, megahit=megahit, disco_previsto=disco_previsto,
                disco_livre=disco_livre, portao_filtro=portao_filtro, portao_montagem=portao_montagem)


def _avisar(portao_filtro, ignorar_memoria_montagem):
    """Avisos em stderr antes de começar: filtro que pode não caber e contorno da memória da montagem pedido."""
    if portao_filtro["estado"] == "aviso":
        print(f"AVISO: o filtro pode precisar de cerca de {memoria.gb(portao_filtro['estimado_bytes'])} de memória "
              f"(índice {portao_filtro['indice']}, {memoria.gb(portao_filtro['indice_bytes'])}) e há "
              f"{memoria.gb(portao_filtro['disponivel_bytes'])} disponíveis. A estimativa vem de poucas medidas e não "
              "é teto; a execução segue. Para reduzir: índice em mais partes (`genein-builder indice --partes N`) ou "
              "feche outros jobs.", file=sys.stderr)
    if ignorar_memoria_montagem:
        print("AVISO: --ignorar-memoria-montagem solicitado: a recusa da estimativa da montagem pode ser ignorada; "
              "há risco de falta de RAM. O mínimo operacional do MEGAHIT continua ativo.", file=sys.stderr)


def _separar_nao_montadas(minimap2, f1, f2, saida, log, threads, ha_fragmentos, sobraram):
    """Grava nao_montadas_R1/R2 (pares sem as duas leituras ponta a ponta em fragmentos.fasta) e devolve
    (pares que chegaram, pares montados, bases de entrada e mantidas). Erro se chegaram menos pares do que o filtro
    deixou."""
    alvo = (saida / "fragmentos" / "fragmentos.fasta") if ha_fragmentos else None
    bases = {}            # contagem exata, de graça nesta passagem: entra no resumo como volume
    pares_filtrados, pares_montados = filtro.remover(
        minimap2, alvo, f1, f2, saida / "nao_montadas_R1.fq.gz", saida / "nao_montadas_R2.fq.gz", log, threads,
        as_duas_leituras=True, ponta_a_ponta=True, bases=bases)
    if sobraram is not None and pares_filtrados != sobraram:
        raise ErroDeExecucao(f"o filtro deixou {sobraram} pares, mas {pares_filtrados} chegaram à separação "
                             "dos não montados: leituras sumiram entre as etapas; nada foi aceito")
    return pares_filtrados, pares_montados, bases


ARQUIVOS_RESTRITOS = ["fragmentos/fragmentos_restritos.fasta", "fragmentos/fragmentos_restritos.tsv"]


def _produtos(validados, contigs_200, restritos):
    """As chaves `contigs`, `fragmentos` e `contigs_restritos` do resumo."""
    return dict(
        contigs=resumo.resumir_contigs(contigs_200, montagem.MIN_CONTIG),
        fragmentos=dict(total=len(validados), curtos_50_199=len(validados) - len(contigs_200),
                        bases=sum(len(s) for s, _ in validados),
                        por_comprimento=resumo.resumir_contigs(validados, montagem.RESTRITO)["por_comprimento"]),
        contigs_restritos=dict(total=len(restritos), bases=sum(len(s) for s, _ in restritos)))


def _arquivos(com_filtro, sobrou_megahit):
    """A chave `arquivos` do resumo: nomes relativos à pasta de saída; None para o que esta execução não tem."""
    return dict(contigs="contigs.fasta", tabela_contigs="contigs.tsv",
                fragmentos=["fragmentos/fragmentos.fasta", "fragmentos/fragmentos.tsv"],
                restritos=ARQUIVOS_RESTRITOS,
                nao_montadas=["nao_montadas_R1.fq.gz", "nao_montadas_R2.fq.gz"],
                filtradas=["filtradas_R1.fq.gz", "filtradas_R2.fq.gz"] if com_filtro else None,
                manifesto=resumo.MANIFESTO,
                logs="logs/", intermediarios="intermediarios/megahit/" if sobrou_megahit else None)


@contextmanager
def _etapa(nome, *, manifesto, segundos, amostrador):
    """Anuncia a etapa no manifesto e, se ela terminar bem, registra a duração e uma amostra do disco."""
    manifesto(estado="em_execucao", status="em_execucao", etapa=nome)
    inicio = time.time()
    yield
    segundos[nome] = round(time.time() - inicio, 1)
    amostrador.amostrar()


def _portao_montagem(fastq, sobraram, ignorar, ja_avaliado=None):
    """Portão de memória da montagem. Sem filtro, a avaliação já foi feita antes de criar a saída (`ja_avaliado`)."""
    if ja_avaliado is not None and sobraram is None:
        return ja_avaliado
    if not sobraram:
        return dict(estado="nao_aplicado", motivo="nenhum par sobrou do filtro")
    return memoria.conferir_montagem(fastq, sobraram, ignorar=ignorar)   # para antes de montar, se não for caber


def _memoria(portao_filtro, portao, bases_montagem):
    """Memória prevista e observada, lado a lado. Os picos são de processos diferentes e não se somam (`memoria`)."""
    return dict(
        prevista_montagem_bytes=memoria.bytes_montagem(bases_montagem),
        portao_filtro=portao_filtro, portao_montagem=portao,
        pico_programa_kb=memoria.pico_programa(), pico_por_ferramenta_kb=dict(ferramentas.PICOS_KB))


def _filtrar(minimap2, cascata, r1, r2, saida, inter, log, threads):
    """Passa os pares por cada índice da cascata, na ordem. Devolve (etapas por motivo, pares de entrada, pares que
    sobraram, (R1, R2) filtrados); sem cascata, ([], None, None, (r1, r2)): os pares ainda não foram contados."""
    etapas, atual = [], (r1, r2)
    for n, (motivo, indice) in enumerate(cascata, 1):
        destino = (inter / f"filtro{n}_R1.fq.gz", inter / f"filtro{n}_R2.fq.gz")
        entrada, removidos = filtro.remover(minimap2, indice, *atual, *destino, log, threads)
        etapas.append(dict(motivo=motivo, indice=str(indice), pares_entrada=entrada, pares_removidos=removidos))
        sobraram = entrada - removidos
        if n > 1:
            for arquivo in atual:
                arquivo.unlink()             # sobra da etapa anterior; a entrada do usuário (n == 1) nunca é apagada
        atual = destino
    if not cascata:
        return etapas, None, None, atual
    finais = (saida / "filtradas_R1.fq.gz", saida / "filtradas_R2.fq.gz")
    for origem, final in zip(atual, finais):
        origem.rename(final)
    return _por_motivo(etapas), etapas[0]["pares_entrada"], sobraram, finais


def _por_motivo(etapas):
    """Junta as etapas de um mesmo motivo (um índice dividido em partes): uma linha por motivo."""
    juntas = {}
    for e in etapas:
        j = juntas.setdefault(e["motivo"], dict(motivo=e["motivo"], indices=[], pares_entrada=e["pares_entrada"],
                                                pares_removidos=0))
        j["indices"].append(e["indice"])
        j["pares_removidos"] += e["pares_removidos"]
    return list(juntas.values())
