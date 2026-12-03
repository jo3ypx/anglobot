/**
 * src/tests/noticeStore.test.ts
 *
 * Fixa as regras de lib/noticeStore.ts (avisos do chat que não interrompem).
 */
import { describe, it, expect } from "vitest";
import { closeNotice, dismissNotice, getNotices, showNotice, subscribeNotices } from "../lib/noticeStore";

/**
 * Esvazia o armazém entre testes. Usa `dismissNotice` e não `closeNotice`
 * para não chamar os `onClose` dos avisos deixados pelo teste anterior.
 */
function reset() {
  getNotices().forEach((notice) => dismissNotice(notice.id));
}

describe("noticeStore", () => {
  it("mostra avisos pela ordem e substitui o do mesmo id na mesma posição", () => {
    reset();
    showNotice({ id: "a", messageKey: "recordingSaveFailed" });
    showNotice({ id: "b", messageKey: "transcriptionFailed" });
    showNotice({ id: "a", messageKey: "recordingTooShort" });
    expect(getNotices().map((n) => `${n.id}:${n.messageKey}`)).toEqual(["a:recordingTooShort", "b:transcriptionFailed"]);
  });

  it("dismissNotice retira sem chamar onClose; closeNotice chama-o", () => {
    reset();
    let closed = 0;
    showNotice({ id: "a", messageKey: "recordingSaveFailed", onClose: () => void closed++ });
    dismissNotice("a");
    expect(getNotices().length).toBe(0);
    expect(closed).toBe(0);

    showNotice({ id: "a", messageKey: "recordingSaveFailed", onClose: () => void closed++ });
    closeNotice("a");
    expect(getNotices().length).toBe(0);
    expect(closed).toBe(1);
  });

  it("só avisa os subscritores quando algo muda", () => {
    reset();
    let calls = 0;
    const unsubscribe = subscribeNotices(() => void calls++);
    const onClose = () => undefined;
    showNotice({ id: "a", messageKey: "recordingSaveFailed", onClose });
    showNotice({ id: "a", messageKey: "recordingSaveFailed", onClose });
    dismissNotice("inexistente");
    closeNotice("inexistente");
    expect(calls).toBe(1);
    unsubscribe();
    dismissNotice("a");
    expect(calls).toBe(1);
  });
});
