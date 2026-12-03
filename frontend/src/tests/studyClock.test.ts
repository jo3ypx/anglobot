/**
 * src/tests/studyClock.test.ts
 *
 * A contagem do relógio de estudo (lib/studyClock.ts): tempo confirmado entre
 * interacções, pausas longas que não contam, o áudio que conta sozinho, a
 * página escondida e os envios que falham. E quais são as páginas de estudo.
 */
import { describe, expect, it } from "vitest";
import { renderHook } from "@testing-library/react";
import { MAX_GAP_MS, StudyClock } from "../lib/studyClock";
import { isStudyPath, useStudyClockHeld, useStudyClockHold } from "../hooks/study/studyClockScope";

/** Um segundo em milissegundos, para os tempos dos testes se lerem em segundos. */
const S = 1000;

describe("relógio de estudo", () => {
  it("o intervalo entre duas interacções conta quando a segunda chega", () => {
    const clock = new StudyClock();
    clock.interact(0);
    expect(clock.pendingSeconds()).toBe(0);
    clock.interact(240 * S); // leu 4 minutos e respondeu
    expect(clock.take()).toBe(240);
    expect(clock.take()).toBe(0);
  });

  it("uma pausa de mais de 5 minutos não conta, mesmo que o aluno volte", () => {
    const clock = new StudyClock();
    clock.interact(0);
    clock.interact(MAX_GAP_MS + S);
    expect(clock.take()).toBe(0);
    clock.interact(MAX_GAP_MS + 31 * S); // e a partir daí volta a contar
    expect(clock.take()).toBe(30);
  });

  it("sair sem voltar confirma só até ao limite, ao esconder a página", () => {
    const clock = new StudyClock();
    clock.interact(0);
    clock.hide(60 * S);
    expect(clock.take()).toBe(60);
    clock.interact(10 * 60 * S); // depois de esconder, começa do zero
    expect(clock.take()).toBe(0);
  });

  it("o áudio a tocar conta de segundo a segundo", () => {
    const clock = new StudyClock();
    clock.interact(0);
    for (let second = 1; second <= 400; second += 1) clock.tickMedia(second * S);
    expect(clock.take()).toBe(400);
  });

  it("um envio que falha volta para o seguinte e o resto de um segundo fica", () => {
    const clock = new StudyClock();
    clock.interact(0);
    clock.interact(2500);
    const sent = clock.take();
    expect(sent).toBe(2);
    clock.restore(sent);
    clock.interact(3000);
    expect(clock.take()).toBe(3);
  });

  it("as páginas de estudo", () => {
    expect(isStudyPath("/lesson/A1_U1/vocabulary")).toBe(true);
    expect(isStudyPath("/practice/grammar/exercises")).toBe(true);
    expect(isStudyPath("/practice/free-talk")).toBe(true);
    expect(isStudyPath("/dashboard/practice/saved")).toBe(true);
    expect(isStudyPath("/progress-check/A1_U1")).toBe(true);
    expect(isStudyPath("/level-exam/B1")).toBe(true);
    expect(isStudyPath("/dashboard/practice")).toBe(false);
    expect(isStudyPath("/dashboard/lessons")).toBe(false);
    expect(isStudyPath("/dashboard/profile")).toBe(false);
    expect(isStudyPath("/onboarding/placement")).toBe(false);
  });

  it("um componente pode segurar o relógio fora das páginas de estudo", () => {
    // É o que o Practice faz enquanto o free talk do cartão está aberto: o
    // chat abre por cima da grelha sem navegar, por isso o caminho continua a
    // ser `/dashboard/practice`, que não é página de estudo.
    expect(isStudyPath("/dashboard/practice")).toBe(false);

    const leitura = renderHook(() => useStudyClockHeld());
    expect(leitura.result.current).toBe(false);

    const suporte = renderHook(({ aberto }) => useStudyClockHold(aberto), {
      initialProps: { aberto: true },
    });
    leitura.rerender();
    expect(leitura.result.current).toBe(true);

    suporte.rerender({ aberto: false });
    leitura.rerender();
    expect(leitura.result.current).toBe(false);

    suporte.unmount();
    leitura.unmount();
  });
});
