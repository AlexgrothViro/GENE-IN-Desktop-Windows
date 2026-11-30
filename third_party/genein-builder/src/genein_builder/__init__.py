"""Gene-In Builder: prepara leituras Illumina pareadas para análise externa em baixa cobertura.

Remove o que alinha aos índices dados (hospedeiro, contaminantes), monta o que sobra e entrega os contigs junto com os
pares que não entraram neles. Não identifica vírus. Uso e limitações no README.md.
"""

__version__ = "1.0.0"
