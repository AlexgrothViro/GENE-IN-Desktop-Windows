"""genein-builder: linha de comando.

  genein-builder run -1 R1.fq.gz -2 R2.fq.gz -o SAIDA [--hospedeiro INDICE ...] [--contaminantes INDICE ...] [-t N]
                     [--ignorar-memoria-montagem]
  genein-builder indice --fasta GENOMA.fna -o PASTA [--partes N] [--preservar VIRUS.fna ...] [-t N]

Códigos de saída: 0 terminou; 2 entrada ou opção inválida, ou disco ou memória insuficiente; 1 uma etapa falhou.
Com entrada inválida ou disco insuficiente, nada é gravado.
"""
import argparse
import shlex
import signal
import sys
from pathlib import Path

from . import __version__
from .erros import ErroDeExecucao, ErroDeUso

if sys.platform != "win32":
    from . import ferramentas, indice, pipeline


class ArgumentosPT(argparse.ArgumentParser):
    """Ajuda e erros comuns em português; mantém semântica/códigos do argparse."""
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("add_help", False)
        super().__init__(*args, **kwargs)
        self._positionals.title = "comandos/argumentos"
        self._optionals.title = "opções"
        self.add_argument("-h", "--help", action="help", help="mostra esta ajuda e sai")

    def format_usage(self):
        return super().format_usage().replace("usage:", "uso:", 1)

    def format_help(self):
        return super().format_help().replace("usage:", "uso:", 1)

    def error(self, message):
        for original, traducao in (("the following arguments are required", "faltam argumentos obrigatórios"),
                                    ("unrecognized arguments", "argumentos não reconhecidos"),
                                    ("invalid choice", "opção inválida"), ("choose from", "escolha entre"),
                                    ("expected at least one argument", "espera pelo menos um argumento"),
                                    ("expected one argument", "espera um argumento")):
            message = message.replace(original, traducao)
        self.print_usage(sys.stderr)
        self.exit(2, f"{self.prog}: erro: {message}\n")


def _argumentos():
    ap = ArgumentosPT(prog="genein-builder", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", action="version", version=f"genein-builder {__version__}")
    sub = ap.add_subparsers(dest="comando", required=True)

    r = sub.add_parser("run", help="filtra, monta e entrega contigs, fragmentos (>= 50 pb) e pares não montados")
    r.add_argument("-1", "--r1", required=True, help="FASTQ R1 (gzip ou não)")
    r.add_argument("-2", "--r2", required=True, help="FASTQ R2, com as mesmas leituras na mesma ordem")
    r.add_argument("-o", "--saida", required=True, help="pasta de saída NOVA (não existente)")
    r.add_argument("--hospedeiro", nargs="+", default=[], metavar="INDICE",
                   help="índice(s) do hospedeiro: pasta do `indice` ou arquivos .mmi feitos com `minimap2 -x sr`; "
                        "sem isso, não há filtro")
    r.add_argument("--contaminantes", nargs="+", default=[], metavar="INDICE",
                   help="índice(s) de outras sequências a remover (rRNA, PhiX, bactérias). Para bactérias, crie o índice "
                        "com `indice --preservar` para não remover fagos junto")
    r.add_argument("-t", "--threads", type=int, default=1, help="threads do minimap2 e do MEGAHIT (padrão 1)")
    r.add_argument("--ignorar-memoria-montagem", action="store_true",
                   help="monta mesmo quando a estimativa de memória da montagem (modelo calibrado) não cabe na "
                        "memória disponível; fica registrado no RESUMO.txt. O mínimo operacional do MEGAHIT continua exigido")
    r.add_argument("--minimap2", help="caminho do minimap2, se não estiver no PATH")
    r.add_argument("--megahit", help="caminho do MEGAHIT, se não estiver no PATH")

    i = sub.add_parser("indice", help="cria o índice de um genoma para --hospedeiro ou --contaminantes")
    i.add_argument("--fasta", required=True, help="genoma em FASTA (gzip ou não)")
    i.add_argument("-o", "--saida", required=True, help="pasta NOVA do índice (não existente)")
    i.add_argument("--partes", type=int, default=1,
                   help="divide o genoma em N índices para gastar menos memória no filtro (padrão 1; genoma de "
                        "mamífero: 4)")
    i.add_argument("--preservar", nargs="+", default=[], metavar="FASTA",
                   help="FASTA de vírus e fagos a preservar: o que alinha a eles no genoma vira N antes de indexar. "
                        "Use no índice de bactérias (fezes, swab) para o filtro não remover fagos e profagos")
    i.add_argument("-t", "--threads", type=int, default=1, help="threads do minimap2 (padrão 1)")
    i.add_argument("--minimap2", help="caminho do minimap2, se não estiver no PATH")
    return ap


def _indice(a):
    if a.partes < 1:
        raise ErroDeUso("--partes deve ser >= 1")
    if not Path(a.fasta).is_file():
        raise ErroDeUso(f"FASTA não encontrado: {a.fasta}")
    for fasta in a.preservar:
        if not Path(fasta).is_file():
            raise ErroDeUso(f"FASTA a preservar não encontrado: {fasta}")
    indice.conferir_fasta(a.fasta, a.partes)
    indices, mascara = indice.construir(ferramentas.localizar("minimap2", a.minimap2), a.fasta, a.saida, a.partes,
                                        a.threads, a.preservar)
    if mascara:
        parte = 100 * mascara["bases_mascaradas"] / mascara["bases_total"] if mascara["bases_total"] else 0
        print(f"Máscara: {mascara['bases_mascaradas']} de {mascara['bases_total']} bases ({parte:.3f}%) trocadas "
              f"por N em {mascara['rodadas']} rodada(s); registrado em {a.saida}/indices.json")
        if not mascara["convergiu"]:
            print(f"AVISO: ainda havia alinhamento aos genomas a preservar depois de {mascara['rodadas']} rodadas; "
                  "o índice pode remover parte deles.", file=sys.stderr)
    opcao = "--contaminantes" if mascara else "--hospedeiro"
    print(f"{len(indices)} índice(s) em {a.saida}. Use: genein-builder run ... {opcao} {a.saida}")


def _run(a, comando):
    r = pipeline.executar(a.r1, a.r2, a.saida, a.hospedeiro, a.contaminantes, a.threads, a.minimap2, a.megahit, comando,
                          a.ignorar_memoria_montagem)
    le, co, fr = r["leituras"], r["contigs"], r["fragmentos"]
    restritos = (r.get("contigs_restritos") or {}).get("total", 0)
    if r.get("status") == "sem_registros":
        print("AVISO: STATUS sem_registros: nenhum contig ou fragmento foi montado "
              "(o filtro pode ter removido todos os pares, ou nada sobrou para montar). "
              "Confira se o índice de hospedeiro ou de bactérias está certo para esta amostra; "
              "isso não estabelece ausência de vírus.", file=sys.stderr)
    print(f"Pronto (STATUS: {r.get('status', 'ok')}): {co['total']} contigs (>= 200 pb), "
          f"{fr['curtos_50_199']} fragmentos curtos (50–199 pb), {restritos} restritos (< 50 pb) e "
          f"{le['pares_nao_montados']} pares não montados de {le['pares_entrada']} pares de entrada. "
          f"Leia {a.saida}/RESUMO.txt")


def _rodar(a, comando):
    if a.threads < 1:
        raise ErroDeUso("-t deve ser >= 1")
    if a.comando == "indice":
        _indice(a)
    else:
        _run(a, comando)


def _sinal_como_interrupcao(signum, _frame):
    raise KeyboardInterrupt(signal.Signals(signum).name)


def main(argv=None):
    if sys.platform == "win32":
        print("erro: o Gene-In Builder requer Linux. No Windows, execute pelo WSL2.", file=sys.stderr)
        return 2

    argv = sys.argv[1:] if argv is None else list(argv)
    a = _argumentos().parse_args(argv)
    # SIGTERM (cancelamento de um job) e SIGHUP (terminal fechado) seguem o mesmo caminho do Ctrl+C.
    for sinal in (signal.SIGTERM, signal.SIGHUP):
        signal.signal(sinal, _sinal_como_interrupcao)
    try:
        _rodar(a, shlex.join(["genein-builder", *argv]))
    except ErroDeUso as e:
        print(f"erro: {e}", file=sys.stderr)
        return 2
    except ErroDeExecucao as e:
        print(f"erro: {e}", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        ferramentas.encerrar_ativos()
        print("interrompido: os programas externos foram encerrados; a saída ficou incompleta "
              "(estado interrompido no manifesto). Use uma pasta nova ao repetir.", file=sys.stderr)
        return 130
    except (OSError, ValueError) as e:
        # Pasta sem permissão, gzip corrompido, JSON ilegível: mensagem curta em vez de traceback.
        ferramentas.encerrar_ativos()
        print(f"erro: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
