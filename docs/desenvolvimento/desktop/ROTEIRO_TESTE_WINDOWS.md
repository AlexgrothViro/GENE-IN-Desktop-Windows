# Roteiro do teste Windows — Gene-In Desktop 0.1.8

Objetivo: aceitar (ou recusar) o instalador gerado deste código num Windows. Cada passo diz o que fazer e o que tem de acontecer. Anote PASSOU ou FALHOU, com a evidência (captura, arquivo ou texto), numa cópia deste roteiro.

## 0. Obter e conferir o instalador

1. No GitHub: *Actions → Desktop Windows → Run workflow*, na branch do PR #10 (ou na `main` depois do merge).
2. Ao terminar, baixe o artefato `Gene-In-Desktop-Windows-candidate` (guardado por 3 dias). Confira se o job `artifacts` terminou com sucesso: ele tem `continue-on-error`, então um artefato faltando não deixa o workflow vermelho.
3. No PowerShell, confira o hash:

   ```powershell
   Get-FileHash -Algorithm SHA256 .\Gene-In-Desktop-0.1.8-Windows-x64.exe
   ```

   **Esperado:** igual à linha do `.exe` em `SHA256SUMS.txt`. Anote também o `desktop_commit` de `CANDIDATO.json`, que tem de ser o head testado.

## 1. Windows com WSL2 já instalado (VM de teste)

| # | Ação | Esperado |
|---|---|---|
| 1.1 | Executar o instalador. O Windows avisa "editor desconhecido" (sem Authenticode). | Instala sem erro; atalho no menu Iniciar. |
| 1.2 | Abrir **Gene-In Desktop**. | Tela de ambiente com **Preparar / reparar Gene-In Desktop** (ou **Abrir Gene-In** se já preparado). |
| 1.3 | Preparar. | Como a base do motor mudou (`8f8891e`), o ambiente é reinstalado uma vez. Termina com "Dependências verificadas". Anote o tempo e o espaço usado. |
| 1.4 | **Abrir Gene-In**. | Painel abre dentro do aplicativo. |
| 1.5 | *Ambiente e importação*: diagnóstico. | Mostra memória utilizável e espaço livre; avisos coerentes com a máquina. |
| 1.6 | **Nova análise → Banco viral**: preparar `ptv`. | Banco pronto com manifesto. |
| 1.7 | Análise positiva (FASTQ sintético do alvo) com MULTI. | `CANDIDATOS_PARA_REVISAO`; laudo com evidência graduada; versão `2.0.2+desktop.0.1.8` e commit do Desktop no laudo. |
| 1.8 | Análise negativa (leituras aleatórias). | `SEM_CANDIDATOS_PARA_REVISAO`. |
| 1.9 | Importar um arquivo que não é FASTQ (um `.zip`). | Recusado com mensagem; nada é analisado. |
| 1.10 | Lote com positiva e negativa. | Lote concluído, laudo disponível. |
| 1.11 | Cancelar uma análise durante a montagem. | Estado `cancelled`; nenhum resultado parcial promovido. |
| 1.12 | *Instalar montador Builder…* e analisar com **Gene-In Builder (opcional)**. | Builder 1.0.1 instalado; análise concluída; proveniência com `BUILDER_VERSION="1.0.1"` e `BUILDER_RESTRICTED_EXCLUDED`. |
| 1.13 | Fechar o aplicativo com uma análise ativa. | Recusa abandonar o trabalho (ou oferece bandeja). |
| 1.14 | Desinstalar e reinstalar. | Dados e ambiente preservados; o painel abre de novo com os resultados anteriores. |

## 2. Windows limpo, sem WSL (aceite final)

| # | Ação | Esperado |
|---|---|---|
| 2.1 | Instalar e abrir. | Tela pede **Habilitar WSL no Windows**. |
| 2.2 | Habilitar e reiniciar quando o Windows pedir. | Ao reabrir pelo menu Iniciar, a tela passa a **Preparar / reparar**. |
| 2.3 | Repetir 1.3 a 1.8. | Mesmo resultado da seção 1. |

## 3. Registro

Guarde os resultados em `docs/desenvolvimento/desktop/RESULTADOS.md`, com data, versão do Windows, RAM, o commit testado, o SHA-256 do instalador e cada item com PASSOU/FALHOU. Só depois de 1.x e 2.x passarem o README pode dizer que este código foi testado no Windows.
