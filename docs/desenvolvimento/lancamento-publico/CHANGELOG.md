# Histórico de versões

## 0.2.0 (beta) — DATA DO RELEASE

Primeira versão pública do Gene-In Desktop. Uso em pesquisa; não é ferramenta de diagnóstico.

**O que vem nesta versão**

- Instalador para Windows 11 x64. O aplicativo cria e administra o próprio ambiente WSL2, sem alterar outras distribuições do computador.
- Análise completa pelo painel: controle de qualidade, filtro opcional do hospedeiro, montagem (Velvet, SPAdes, metaSPAdes, MULTI), recuperação de fragmentos de 20 a 100 pb e busca BLAST no banco escolhido.
- Montador opcional **Gene-In Builder 1.0.2**, instalado só se você pedir, num ambiente separado.
- Bancos preparados pelo próprio painel a partir do NCBI.
- Evidência graduada por candidato: sinal por similaridade, atribuído à referência, suportado por leituras e confirmação externa registrada.
- Amostra sem controle negativo aprovado fica marcada **para revisão**. O relatório informa no topo quando a competição entre referências não foi testada.
- Importação de FASTQ grandes, análises em lote, histórico com o recibo de cada análise, backup e diagnóstico salvo.
- Ao desinstalar, os dados e o ambiente são preservados.

**Limites conhecidos**

- Avaliado apenas com dados sintéticos. Sensibilidade e especificidade em amostras reais não foram medidas.
- PREENCHER DEPOIS DO TESTE DA 0.2.0: em que Windows esta versão foi instalada e testada. Até 05/12/2026, só a 0.1.7 foi instalada numa VM Windows 11 que já tinha WSL. Ainda não foi testada em Windows sem WSL nem em rede com proxy institucional.
- Instalador sem assinatura digital: o Windows mostra o aviso "editor desconhecido".
- Windows 10 e Windows em ARM não são suportados nesta versão.

Motor embutido: `2.1.0+desktop.0.2.0`, derivado do [Gene-In](https://github.com/AlexgrothViro/Gene-In) 2.1.0.
