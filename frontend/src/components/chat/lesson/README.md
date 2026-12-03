# `components/chat/lesson/`

O que o modo lição acrescenta ao chat. Todas as lições são guiões do motor das
lições: os eventos vêm do servidor e o browser desenha-os.

## Ficheiros

- **`LessonStepBar.tsx`** — a barra de steps da unidade no cabeçalho:
  concluído, actual ou bloqueado, com o estado também em texto para os leitores
  de ecrã. Em ecrãs estreitos mostra só os ícones. O segmento do step actual
  enche com o progresso dentro do step.
- **`LessonStepCompleteModal.tsx`** — o modal do fim de um step: o relatório, o
  step seguinte, ou "Em preparação" numa unidade em construção.
- **`lessonStepMeta.ts`** — nome (chave de tradução), ícone e cor de cada step.
  É a tabela única dos nomes e dos ícones dos steps: serve o cabeçalho do chat,
  a barra de steps, o cartão do roadmap e a ficha de estudo.

## `script/`

- **`ScriptLessonView.tsx`** — a conversa de um step, desenhada a partir dos
  eventos do servidor, um de cada vez: falas, imagens, cartões de ensino
  (secções das fichas ou cartões do guião, com áudio), o "ouvir primeiro" com
  o Continuar activo só depois do áudio, o exercício do Practice corrigido pelo
  motor das lições (com leitor e texto de apoio ao lado), a parte oral e o
  texto do aluno pelos componentes do Practice, e o resumo com "Concluir esta
  parte". Um exercício já feito abre só de leitura. O scroll acontece dentro do
  contentor da conversa e não na página.
- **`RecordingBlock.tsx`** — a gravação do aluno a ler o texto em voz alta
  (bloco `recording`): gravar, ouvir a tentativa, e guardar ou repetir. Ouvir
  as guardadas, analisar a pronúncia e apagar ficam na tabela que abre no
  modal.
- **`AsideConversation.tsx`** — a conversa ao lado da tarefa, em coluna nos
  ecrãs largos e em folha nos estreitos, mais o `AsideReopenButton`.
- **`ScriptNotices.tsx`** — `ModerationNoticeBox` e `LanguageHintBox`, também
  usados no free talk e na aula do Practice.
