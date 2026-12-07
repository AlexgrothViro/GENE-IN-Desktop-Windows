# Instalação, atualização e remoção

[README](../README.md) · [Solução de problemas](solucao-de-problemas.md)

## Requisitos

| Requisito | Detalhe |
|---|---|
| **Sistema** | Windows 11 x64, build 22000 ou posterior. Windows 10 e Windows em ARM não são suportados nesta versão |
| **Virtualização** | Ativada no computador (o WSL2 depende dela). Se não estiver, o aplicativo mostra o erro do Windows |
| **Memória** | 16 GB de RAM recomendados; 8 GB servem para amostras pequenas |
| **Disco** | A preparação é recusada com menos de 4 GB livres e avisa abaixo de 12 GB. Bancos e análises precisam de mais: para uma amostra de 300 mil pares de leituras, deixe cerca de 45 GB |
| **Internet** | Na primeira preparação e para baixar bancos. As análises rodam sem internet |

Esses números são estimativas de engenharia, não garantias para qualquer amostra.

## Instalar

1. Baixe `Gene-In-Desktop-<versão>-Windows-x64.exe` na [página de versões](https://github.com/AlexgrothViro/Gene-In-Desktop/releases/latest).
2. *(Opcional)* Confira o arquivo. No PowerShell, na pasta do download:

   ```powershell
   Get-FileHash -Algorithm SHA256 .\Gene-In-Desktop-<versão>-Windows-x64.exe
   ```

   O valor exibido deve ser igual ao que está no `SHA256SUMS.txt` da mesma versão.
3. Execute o instalador e escolha a pasta. O instalador não tem assinatura digital. Se o Windows mostrar o aviso "editor desconhecido", clique em **Mais informações → Executar assim mesmo**.
4. Abra **Gene-In Desktop** pelo menu Iniciar.

## Preparar o ambiente

Na primeira abertura, a tela **Ambiente de processamento** verifica o WSL e mostra o próximo passo:

| O que a tela detecta | O que fazer |
|---|---|
| WSL ausente | Clique em **Habilitar WSL no Windows** e aceite o pedido de administrador. Se o Windows pedir, reinicie e abra o aplicativo de novo |
| WSL disponível (com ou sem outras distribuições) | Clique em **Preparar / reparar Gene-In Desktop** |
| Erro de acesso, de serviço ou de virtualização | A tela mostra o erro original do Windows. Corrija a causa e clique em **Verificar novamente**. Se não resolver, clique em **Salvar diagnóstico** |
| Ambiente pronto | Clique em **Abrir Gene-In** |

A preparação baixa um Ubuntu mínimo (com checksum conferido), cria uma distribuição WSL2 própria do aplicativo e instala as ferramentas científicas nas versões registradas. Na primeira vez, isso pode demorar. Você pode cancelar a preparação pela própria tela.

Você não precisa instalar Linux, Python ou Conda, nem criar usuário ou senha no WSL. O aplicativo não altera outras distribuições WSL, a distribuição padrão nem o arquivo `.wslconfig`.

### Onde ficam os dados

Antes da **primeira** preparação, o botão **Local dos dados…** permite escolher uma pasta num disco local. Lá ficará o disco virtual do ambiente, com ferramentas, amostras, bancos e resultados. Sem escolha, o local é `%LOCALAPPDATA%\Gene-In Desktop`. Pastas de rede não são aceitas. Depois que o ambiente existe, o local não muda.

Para abrir a pasta de trabalho no Explorador, use **Abrir pasta de dados e resultados**.

### Memória do WSL

O Windows dá ao WSL2, por padrão, metade da RAM do computador. A montagem precisa de pelo menos 2 GiB livres dentro dele. Para mudar esse limite, edite `%UserProfile%\.wslconfig`:

```ini
[wsl2]
memory=12GB
```

O novo limite vale depois que o WSL reinicia. O jeito mais simples é reiniciar o computador. Também é possível fechar o Gene-In Desktop e rodar `wsl --shutdown` no PowerShell, mas esse comando encerra **todas** as distribuições WSL do computador, não só a do Gene-In. O aplicativo nunca edita esse arquivo nem encerra o WSL por conta própria.

## Importar arquivos grandes

Para FASTQ grandes, use **Importar arquivos grandes**, na tela de ambiente, ou **Gene-In → Ambiente e importação**. Informe o identificador da amostra e clique em **Escolher arquivos**. A cópia é feita em blocos, com registro de integridade, e pode ser cancelada.

## Fechar o aplicativo

Com uma análise em andamento, o aplicativo não fecha sem confirmação. A janela pode ser ocultada e continua acessível pelo ícone na bandeja. Durante análises, preparações e backups, o aplicativo pede ao Windows para não suspender o computador. Fechar a tampa, uma hibernação forçada ou falta de energia ainda interrompem o trabalho.

Para encerrar o ambiente de análise sem fechar o aplicativo, use **Encerrar painel**.

## Atualizar

Instale a versão nova por cima da anterior. Seus dados e o ambiente são mantidos. Na abertura seguinte, a preparação confere a versão nova antes de usá-la. Se algo falhar ou a rede cair, a versão anterior continua disponível. Algumas versões reinstalam as ferramentas científicas uma vez; as notas da versão avisam quando isso acontece.

## Backup

**Exportar backup** gera um arquivo `.tar` com o que você escolher: projetos, resultados, configuração e registros. Os bancos podem ser incluídos também. Inclua as referências próprias que não tenham outra cópia. O destino é conferido antes de o painel ser encerrado para a cópia.

## Liberar espaço

**Liberar espaço** remove apenas instalações de ferramentas que não chegaram ao fim. Antes, o aplicativo mostra o tamanho e pede confirmação. Amostras, bancos, resultados e versões anteriores não são apagados. O arquivo de disco virtual no Windows não diminui sozinho depois disso.

## Desinstalar

Use **Configurações → Aplicativos** do Windows. Isso remove o aplicativo, mas **preserva o ambiente e todos os dados**. Ao reinstalar, tudo volta a aparecer.

### Remoção completa

Para apagar também o ambiente, os bancos, as amostras e os resultados:

1. Se quiser guardar algo, faça antes um **Exportar backup**.
2. Desinstale o aplicativo pelo Windows.
3. No PowerShell, liste as distribuições:

   ```powershell
   wsl --list --verbose
   ```

   A do Gene-In se chama `GeneIn-Desktop-` seguido de 8 caracteres.
4. Apague-a, trocando o nome pelo que apareceu na lista:

   ```powershell
   wsl --unregister GeneIn-Desktop-xxxxxxxx
   ```

   **Isso apaga de forma definitiva** tudo o que estava no ambiente. Confira o nome: não apague outra distribuição.
5. Apague a pasta `%LOCALAPPDATA%\Gene-In Desktop`. Se você escolheu outro **Local dos dados**, apague também essa pasta.
