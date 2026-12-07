# Bancos de referência e hospedeiro

[README](../README.md) · [Verificações adicionais](decoy-e-remapeamento.md) · [Resultados](resultados.md)

O instalador não traz bancos nem genomas. Você prepara o banco de referências para cada pergunta, e o resultado só vale dentro desse banco: o Gene-In compara as sequências da amostra com as referências que você escolheu, e com nenhuma outra.

## Preparar um banco

1. Em **Nova análise → 2. Banco viral**, escolha uma opção em **Banco de referência**:
   - um **perfil pronto**, como os da família Picornaviridae, que vieram de estudos anteriores e servem de exemplo; ou
   - **Outro vírus — query NCBI**, para qualquer vírus. Escreva a consulta no campo ao lado. Exemplo:

     ```text
     "Rotavirus A"[Organism] AND refseq[filter]
     ```

2. Clique em **Preparar banco selecionado** e espere terminar. O aplicativo baixa as referências do NCBI e cria os índices locais. Isso exige internet, espaço em disco e algum tempo. Escolher um banco na lista não o prepara automaticamente.
3. Continue a análise. O manifesto do banco, com fontes, hashes e data, fica guardado junto dele.

O mesmo preparo também está em **Ferramentas → Configuração e lotes → Preparar banco de referência**. Ali também é possível informar só um TaxID do NCBI.

### Boas práticas

- **Guarde o banco usado em cada análise.** Repetir a mesma consulta ao NCBI em outra data pode trazer um conjunto diferente de sequências.
- **Registre** a consulta, a data e os termos de uso das referências. Eles fazem parte da citação da análise.
- **O nome do perfil não garante especificidade.** Confira a composição do banco antes de interpretar o resultado.
- Um banco só com vírus mede semelhança dentro desse conjunto. Para saber se a sequência se parece mais com o hospedeiro ou com um contaminante, use o [painel competitivo](decoy-e-remapeamento.md).

## Filtro do hospedeiro

O filtro é opcional. Quando ligado, as leituras que alinham ao genoma do hospedeiro saem antes da montagem. Sem o filtro, leituras do hospedeiro e de outros organismos podem continuar na análise e virar candidatos. Por isso, um contig longo, mesmo maior que as referências do banco, não indica origem viral.

### O que é preciso

Um **índice Bowtie2** do genoma do hospedeiro da amostra, já preparado. O aplicativo não baixa genomas nem cria esse índice: prepare-o à parte, a partir de um FASTA de fonte documentada, e registre a versão e a origem do genoma. Um índice são seis arquivos com o mesmo prefixo, terminados em `.bt2` (ou `.bt2l`).

### Como ligar

Em **Nova análise → 4. Configuração → Limpeza das leituras e configurações técnicas**:

1. Em **Filtro do hospedeiro**, escolha **Hospedeiro personalizado**.
2. Preencha **Nome do hospedeiro personalizado**.
3. Em **Prefixo do índice Bowtie2**, informe o caminho dos arquivos **sem** o final `.1.bt2`, no formato do WSL. Nesse formato, a unidade `D:` vira `/mnt/d` e as barras ficam `/`. Por exemplo, para `D:\indices\galinha.1.bt2`, informe `/mnt/d/indices/galinha`. Este campo ainda não aceita o caminho no formato do Windows.
4. Clique em **Validar índice de hospedeiro**. A mensagem diz se o índice está completo.

A opção *Sus scrofa* aparece na lista como exemplo de estudos anteriores. Ela também exige um índice preparado à parte.

## Adaptadores

Se as leituras da sua biblioteca tiverem adaptadores conhecidos, informe as sequências reais (só A, C, G, T e N) nos campos de adaptador da mesma seção. Se não souber, deixe em branco e confira o controle de qualidade e a distribuição de comprimentos no resultado. Não há um adaptador universal: a detecção automática falhou num dos cenários de teste com moléculas de 20 pb.
