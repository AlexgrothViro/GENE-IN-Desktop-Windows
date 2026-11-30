"""Erros que a CLI transforma em mensagem e código de saída. A mensagem diz o que fazer."""


class ErroDeUso(Exception):
    """Entrada ou opção inválida: nada foi gravado. Código de saída 2."""


class ErroDeExecucao(Exception):
    """Uma etapa falhou depois de começar (ferramenta externa, FASTQ inconsistente). Código de saída 1."""
