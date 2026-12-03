/**
 * src/tests/audioBus.test.ts
 *
 * Um só áudio a tocar de cada vez (lib/audioBus.ts): começar um pára o
 * anterior, quem pára larga o registo sem calar mais nada, e sair de um step,
 * de um exercício ou de uma página cala tudo, incluindo a voz do browser.
 */
import { afterEach, describe, expect, it, vi } from "vitest";
import { claimAudio, releaseAudio, stopAllAudio } from "../lib/audioBus";

describe("audioBus", () => {
  afterEach(() => {
    stopAllAudio();
    vi.restoreAllMocks();
  });

  it("stops the previous source when another one starts", () => {
    const stopFirst = vi.fn();
    const stopSecond = vi.fn();

    claimAudio(stopFirst);
    claimAudio(stopSecond);

    expect(stopFirst).toHaveBeenCalledTimes(1);
    expect(stopSecond).not.toHaveBeenCalled();
  });

  it("does not stop the source that is already playing", () => {
    const stop = vi.fn();

    claimAudio(stop);
    claimAudio(stop);

    expect(stop).not.toHaveBeenCalled();
  });

  it("stops nothing when a source that already ended is released", () => {
    const stopFirst = vi.fn();
    const stopSecond = vi.fn();

    claimAudio(stopFirst);
    // O primeiro acaba sozinho e larga o registo.
    releaseAudio(stopFirst);
    claimAudio(stopSecond);

    // Já não estava a tocar: não é parado outra vez.
    expect(stopFirst).not.toHaveBeenCalled();
    expect(stopSecond).not.toHaveBeenCalled();
  });

  it("a release from an old source does not silence the current one", () => {
    const stopFirst = vi.fn();
    const stopSecond = vi.fn();

    claimAudio(stopFirst);
    claimAudio(stopSecond);
    // Chega tarde o onPause do primeiro, parado pelo segundo.
    releaseAudio(stopFirst);

    const stopThird = vi.fn();
    claimAudio(stopThird);
    expect(stopSecond).toHaveBeenCalledTimes(1);
  });

  it("stopAllAudio stops the current source and the browser voice", () => {
    const stop = vi.fn();
    const cancel = vi.fn();
    vi.stubGlobal("speechSynthesis", { cancel });

    claimAudio(stop);
    stopAllAudio();

    expect(stop).toHaveBeenCalledTimes(1);
    expect(cancel).toHaveBeenCalledTimes(1);

    // Uma segunda vez não volta a parar o que já parou.
    stopAllAudio();
    expect(stop).toHaveBeenCalledTimes(1);

    vi.unstubAllGlobals();
  });

  it("a source that releases itself while being stopped does not clear the new one", () => {
    const stopSecond = vi.fn();
    // O stop do primeiro chama releaseAudio, como fazem os leitores reais
    // através do onPause do elemento <audio>.
    const stopFirst = vi.fn(() => releaseAudio(stopFirst));

    claimAudio(stopFirst);
    claimAudio(stopSecond);

    // O segundo continua registado: parar tudo ainda o pára.
    stopAllAudio();
    expect(stopSecond).toHaveBeenCalledTimes(1);
  });
});
