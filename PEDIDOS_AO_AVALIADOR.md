# Pedidos ao avaliador

## 11/11/2026 — escolha do filtro científico no braço BLAST curto

Na SRR35877151 C3, `blastn-short.tsv.gz` contém 30.899.916 HSPs (359.091.490 bytes comprimidos). A janela fixa top-90% descartaria 16.214.625 hits que ficam a até 10 bits do melhor score; não preserva a margem da regra atual. A janela adaptativa `bitscore >= max(0, melhor_bitscore - 15)` não descartou nenhum hit a até 10 bits, mas a estimativa gzip caiu só de 359,1 MB para 286,1 MB (~20%).

A simulação de `max_hsps=1` por query/referência cairia para 144.529 HSPs (~4,1 MB gzip) e preservaria o melhor bitscore de cada referência. Porém, aplicada a todos os perfis nos 18 artefatos B0, mudou os loci exatos em 0/18 (ex.: POS_CTRL 827→9; MIX_PHIX_LAMBDA 1.160→110). Isso inclui hits convencionais e não testa `max_hsps=1` somente em `blastn-short`.

**Pergunta:** recomenda testar `max_hsps=1` apenas no perfil `blastn-short`, sob todos os gates A/B do parecer, ou evitar esse corte por poder retirar loci repetidos e seguir com a janela de 15 bits? Enquanto isso, vou executar a comparação sintética curta de 20/35/50/100 pb e não alterarei o algoritmo sem evidência.
