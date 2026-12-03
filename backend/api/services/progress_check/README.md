# `api/services/progress_check/`

`progress_check.py` — o teste de fim de unidade, com a mesma forma do exame de
nível: início e retoma, correcção por módulo, Speaking, respostas parciais,
abandono e resultado final.

`eligibility.py` — a regra pura de quando o Progress Check de uma unidade pode
começar: só na unidade actual da edição, ainda não concluída e com todos os
steps feitos. Quem a chama é `progress_check_start`. O roadmap só mostra o
botão quando isso se verifica, mas a regra é aplicada também no servidor, para
um pedido feito à mão não passar à frente na ordem do percurso.

Diferenças face ao exame:

- Reading e Use of English são um só módulo, com uma nota só.
- O período de espera entre tentativas é de 2 dias (`PROGRESS_CHECK_COOLDOWN_DAYS`).
- A nota final é a média ponderada dos quatro módulos, com os pesos de
  `selectors/progress_check/progress_check.py`, e o limiar de aprovação é fixo
  em 55% em todos os níveis.
- O áudio do Speaking vai para `progress_check_recordings/`, uma raiz separada
  da do exame.

## Demonstrações

Uma sessão aberta pela feature flag `progress_check_unlocked` numa unidade que
ainda não estaria disponível fica com `ProgressCheckSession.demo = True`.

Quem decide no fim é **esse campo**, posto quando a sessão foi aberta, e não o
estado actual da flag: desligar a flag a meio não faz o percurso mexer-se, e
uma sessão aberta com a flag ligada numa unidade que estava mesmo disponível
conta como tentativa normal e avança o percurso.

Aprovar uma demonstração não conclui a unidade nem avança o percurso.
