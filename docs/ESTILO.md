# Guia de estilo visual e editorial (vitrine Gene-In)

Padrão visual comum dos três produtos da família **Gene-In**, tendo o [GitHub Primer — Color usage](https://primer.style/product/getting-started/foundations/color-usage/) como referência de contraste, tokens funcionais e legibilidade nos modos claro e escuro.

## 1. Princípios de layout e tipografia

- **Markdown nativo em uma coluna:** sem HTML estrutural complexo, sem tabelas de grade decorativa, sem banners largos e sem excesso de badges externos (`shields.io` ou status de CI).
- **Cabeçalho compacto:** título H1 em texto puro com `"Gene-In"` e o nome do produto.
  - Os arquivos binários antigos do painel web (`dashboard/gene-in-logo.png`, traço branco sólido, e `dashboard/gene-in-symbol.png`, traço `#051d29`) não atendem contraste simultâneo no claro (`#ffffff`) e no escuro (`#0d1117`) do GitHub e não existem no Gene-In Builder. Portanto, os `README.md` adotam apenas **cabeçalho em texto** sem inventar marca nova.
- **Janela estreita:** mantenha os selos em suas dimensões de origem e deixe que quebrem em duas linhas. Prefira listas a tabelas largas nos guias de entrada.

## 2. Cores por produto e acessibilidade

As cores identificam o produto apenas nos detalhes dos cartões/selos vetoriais em `docs/assets/`, com variantes separadas via `<picture>` + `prefers-color-scheme: dark`:

| Produto | Papel Primer | Claro (fundo / borda / texto) | Escuro (fundo / borda / texto) |
|---|---|---|---|
| **Desktop** | Azul (*Accent*) | `#ddf4ff` / `#0969da` / `#0550ae` | `#121d2f` / `#388bfd` / `#a5d6ff` |
| **Motor** | Azul-petróleo (*Teal*) | `#e6f6f5` / `#00696a` / `#004d4e` | `#0d2629` / `#239f9a` / `#8de7e2` |
| **Builder** | Âmbar (*Attention*) | `#fff8c5` / `#9a6700` / `#734500` | `#272115` / `#bb8009` / `#f8e3a1` |
| **Status (candidata)** | Neutro (*Muted*) | `#f6f8fa` / `#6e7781` / `#4b5563` | `#161b22` / `#6e7681` / `#c9d1d9` |

- **Contraste mínimo:** textos `>= 4,5:1` sobre o fundo do selo; ícones e bordas `>= 3,0:1` contra o fundo e o canvas do GitHub (`#ffffff` e `#0d1117`).
- **Independência de cor:** nenhuma informação depende apenas da cor. Cada selo inclui ícone geométrico simples + texto legível interno + atributo `alt` completo + declaração textual explícita em Markdown logo abaixo.

## 3. Ordem obrigatória dos `README.md`

Quem visita um repositório pela primeira vez deve entender em menos de um minuto qual é o produto, se ele já pode ser usado agora e onde começar:

1. **Nome** (`# Gene-In ...` + selos compactos de produto e status);
2. **Uma frase sobre o produto** (o que faz e onde roda);
3. **Status da versão** (enquanto não houver release verificada: **`Candidata · ainda não publicada`**);
4. **Link "Começar"** (caminho principal único para `docs/COMECAR.md`);
5. **Requisitos** (sistema, espaço em disco, memória, rede);
6. **Limitações** (separando explicitamente testes de software de evidência científica/biológica, sem alegações diagnósticas);
7. **Licença e citação** (preservando `LICENSE`, `THIRD_PARTY_NOTICES.md` quando presente e `CITATION.cff`).

## 4. Capturas de tela e o que fica fora da vitrine

- **Capturas de tela:** só usar imagens confirmadas da **versão exata documentada**, com dados fictícios e sem informações pessoais ou caminhos locais. Se não houver captura confirmada dessa versão, **não usar imagem substituta**.
- **Fora da navegação de lançamento:** logs e runs de CI, recibos internos de conferência ou ensaios, planos de trabalho, nomes de branches temporárias, caminhos locais de máquina, protocolos executáveis de pesquisa e notas internas de bancada.
- **Textos em português direto:** preservar exatamente os nomes dos botões da interface (`Abrir Gene-In`, `Preparar / reparar Gene-In Desktop`, `Salvar diagnóstico`, etc.) e os nomes reais dos arquivos e comandos.

## Redação científica dos resultados

O [Guia de leitura dos resultados](leitura-dos-resultados.md) define a terminologia comum dos relatórios, do painel e da documentação.

- **Identificação.** Informe produto, versão do software e unidade de análise no título ou no cabeçalho. Reserve a versão do esquema para a descrição do formato.
- **Medidas.** Dê nome à unidade contada. Em percentuais, identifique o numerador e o denominador. Escreva “pares de bases (pb)” na primeira ocorrência em prosa e “pb” nas tabelas.
- **Evidência.** Separe observação, interpretação e limitação. Evite atribuir certeza biológica a uma classificação automática. Distinga o estado do processamento do estado da evidência.
- **Vocabulário.** Prefira “leitura”, “montagem”, “alinhamento” e “identificador da execução”. Preserve termos consagrados como *contig* e os nomes literais de campos e arquivos.
- **Ausência de dados.** Diferencie contagem nula, medida indisponível e critério não avaliado. Não transforme valores ausentes em zero na redação.
- **Recursos experimentais.** Explicite o estágio de desenvolvimento no relatório que possa circular separado da interface.
