/**
 * src/lib/noticeStore.ts
 *
 * Avisos do chat que não interrompem: erros que chegam depois de o aluno já
 * ter seguido em frente (uma gravação que não ficou guardada, uma
 * transcrição que falhou). São mostrados pela NoticeRegion, por cima do chat,
 * sem tirar o foco e sem desaparecer sozinhos. Os erros que respondem
 * directamente a um clique usam o AlertModal.
 *
 * Cada aviso tem um `id` escolhido por quem o mostra: mostrar outro aviso com
 * o mesmo id substitui-o (nunca há dois avisos do mesmo problema) e quem o
 * mostrou retira-o com `dismissNotice` quando o problema se resolve. O texto é
 * uma chave de tradução, resolvida no render, para acompanhar a língua activa
 * (por exemplo, o inglês forçado das avaliações).
 */

/** Aviso mostrado na NoticeRegion. */
interface Notice {
  /** Escolhido por quem mostra o aviso; dois avisos com o mesmo id não coexistem. */
  id: string;
  /** Chave de tradução do texto. */
  messageKey: string;
  /** Chamado quando o aluno fecha o aviso (não quando é retirado com dismissNotice). */
  onClose?: () => void;
}

/** Os avisos actuais. Substituída inteira a cada mudança, nunca alterada no lugar. */
let notices: readonly Notice[] = [];
/** Quem quer ser avisado de cada mudança da lista. */
const listeners = new Set<() => void>();

/** Troca a lista e avisa todos os subscritores. */
function emit(next: readonly Notice[]): void {
  notices = next;
  listeners.forEach((listener) => listener());
}

/** Avisos actuais, pela ordem em que foram mostrados pela primeira vez. */
export function getNotices(): readonly Notice[] {
  return notices;
}

/** Regista um subscritor e devolve a função que o retira. */
export function subscribeNotices(listener: () => void): () => void {
  listeners.add(listener);
  return () => {
    listeners.delete(listener);
  };
}

/** Mostra um aviso, ou substitui o que já tem o mesmo id (mantendo a posição). */
export function showNotice(notice: Notice): void {
  const index = notices.findIndex((current) => current.id === notice.id);
  if (index === -1) {
    emit([...notices, notice]);
    return;
  }
  const current = notices[index];
  if (current.messageKey === notice.messageKey && current.onClose === notice.onClose) return;
  emit(notices.map((item, i) => (i === index ? notice : item)));
}

/** Retira o aviso com este id, se existir, sem chamar o seu onClose. */
export function dismissNotice(id: string): void {
  if (notices.some((notice) => notice.id === id)) {
    emit(notices.filter((notice) => notice.id !== id));
  }
}

/** O aluno fechou o aviso: retira-o e chama o seu onClose. */
export function closeNotice(id: string): void {
  const notice = notices.find((item) => item.id === id);
  if (!notice) return;
  emit(notices.filter((item) => item.id !== id));
  notice.onClose?.();
}
