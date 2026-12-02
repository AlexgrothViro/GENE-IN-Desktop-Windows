# Reconciliação do teste de falha controlada — 08/11/2026

O relatório externo RELATORIO_LINUX_017.md registrou análises positivas e negativas completas, tanto pelo script canônico quanto pelo CLI público, mas falha no cenário F da suíte canônica. A fonte avaliada tinha SHA-256 36fc44473b5caf800cdb3e229996e9201ffa5ab403027514a67ccf0881d3fe78.

A leitura dos logs e dos adaptadores mostrou uma premissa desatualizada do teste: labels ausentes já são recusados em DATABASE_PREFLIGHT, antes de QC e antes de o runner Evidence reservar seu staging. O teste usava essa entrada inválida como se a execução já tivesse entrado no runner Evidence e exigia um documento científico de falha em um diretório que ainda não existia. O próprio cenário C já distinguia a recusa precoce e inicializava explicitamente um estado antes de testá-la.

O contrato mantido é:

1. Uma chamada direta do pipeline, sem reserva prévia de estado, recusa labels ausentes com rc65 antes de QC. Não cria um resultado científico nem reserva uma execução Evidence fictícia.
2. Se o chamador já reservou o estado, a mesma recusa preserva o estado como failed/NOT_EVALUABLE, INPUT_INVALID, database_preflight; QC continua pending. Não há staging promovido nem SUCCESS.
3. Depois de uma reserva real pelo runner Evidence, uma falha deve gerar sample_evidence NOT_EVALUABLE, estado terminal, ausência de SUCCESS e recusa de reutilização do run_id.

A suíte foi ampliada com os dois casos de preflight. O caso F agora invoca a fronteira Evidence com um banco válido e labels ausentes, para alcançar deliberadamente a falha após a reserva. Mantém as verificações originais de NOT_EVALUABLE, estado terminal, ausência de promoção e rejeição do reuso. Acrescenta checagem da mensagem e do estágio exatos, para não aceitar falhas de dependência como o erro esperado. O cenário C continua presente e precisa ser alcançado.

Nenhuma condição do preflight, algoritmo, perfil, limiar, lock ou adaptador de execução foi afrouxado para essa reconciliação. As mudanças ficam no teste canônico; não se transformou a falha original em PASS retroativamente. O novo teste requer execução com ferramentas reais e relatório próprio antes de ser considerado aprovado.
