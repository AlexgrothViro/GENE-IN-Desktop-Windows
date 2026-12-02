# Resposta à revisão independente da 0.1.1

Escopo: correções no adaptador, novos testes e repetição do percurso em uma distribuição realmente nova. Núcleo científico preservado. Aceites executados serão registrados em RESULTADOS.md e evidencias-0.1.2/; não confundir correção de código com ensaio concluído.

| Achado | Correção / decisão |
|---|---|
| N-1 | Propriedade de /home/genein corrigida após useradd e escrita conferida como genein. Teste de distribuição nova exige dono correto e abertura do backend. |
| N-2 | Interrupções reconhecidas por endpoint próprio; registro só regravado quando muda; registros terminais antigos arquivados, mantendo os recentes e avisos pendentes. |
| N-3 | Transação persistente antes da cópia, lock por staging, recuperação no início e publicação de manifesto como commit. Apenas links com o mesmo inode de transação não concluída são removidos. Cópias legadas sem marcador são preservadas para revisão. |
| N-4 | Prefixo compartilhado por identidade dos locks + base científica. Fonte escolhida por PYTHONPATH; instalação normal do núcleo elimina vínculo editável com uma versão de apps/. Código antigo continua disponível em falha/offline. Sem poda automática de versões bem-sucedidas. |
| N-5 | Bancos opcionais no backup, seleção explícita para referências únicas, montagem do volume e verificação antes de encerrar painel. Backup completo/restore de schemas ainda não é promessa. |
| N-6 | Protocolo novo mantém stdin aberto como canal de vida; EOF encerra os próprios trabalhos. PowerShell deixa de ser requisito de vida da sessão nova; modo legado preserva comportamento anterior. |
| N-7 | HOME explicitamente /home/genein no lançador. |
| N-8 | Gzip nível 6, preservando verificações de integridade. Verificador de volume agora faz parte do repositório. |
| N-9 | RunOnce gravado depois da preparação Windows ser aceita; argumento de retomada e fase persistida tratados; entrada removida após preparação completa. |
| N-10 | Observação do filho instalada antes do health/diálogo, limpeza de referência em erro, fechamento do canal em falha; importação já publicada conserva sucesso; erro individual de Evidence não derruba todo o backend; botões respeitam estado real. |
| N-11 | Documentação atualizada, suporte Windows 11 declarado como decisão técnica da candidata e evidências versionadas. |

Também ampliada a conferência do pacote para todos os arquivos de código distribuídos e fuses. GrantFileProtocolExtraPrivileges desativado.

Limites que permanecem: Windows sem WSL/UAC/reinicialização completos, suspensão física, grandes volumes de dezenas de GB/disco cheio, redes corporativas, restauração/rollback de schemas, remoção segura da distribuição e percursos científicos integrais. Não se apagam bancos/resultados/distribuições por rotina nem se altera limiar científico.
