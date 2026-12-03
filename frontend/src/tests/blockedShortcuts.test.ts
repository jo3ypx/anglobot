/**
 * src/tests/blockedShortcuts.test.ts
 *
 * Fixa os atalhos bloqueados durante uma avaliação
 * (hooks/chat/assessment/blockedShortcuts.ts:isBlockedShortcut) em
 * Windows/Linux (Ctrl) e Mac (Cmd, Option).
 */
import { describe, it, expect } from "vitest";
import { isBlockedShortcut } from "../hooks/chat/assessment/blockedShortcuts";

/** As teclas modificadoras que um atalho pode ter. */
type Mods = { ctrl?: boolean; meta?: boolean; shift?: boolean; alt?: boolean };

/** Um evento de teclado só com os campos que o isBlockedShortcut lê. */
function keyEvent(key: string, code: string, mods: Mods = {}): KeyboardEvent {
  return {
    key,
    code,
    ctrlKey: !!mods.ctrl,
    metaKey: !!mods.meta,
    shiftKey: !!mods.shift,
    altKey: !!mods.alt,
  } as KeyboardEvent;
}

describe("isBlockedShortcut — Windows e Linux", () => {
  it("ferramentas de programador", () => {
    expect(isBlockedShortcut(keyEvent("I", "KeyI", { ctrl: true, shift: true }))).toBe(true);
    expect(isBlockedShortcut(keyEvent("J", "KeyJ", { ctrl: true, shift: true }))).toBe(true);
    expect(isBlockedShortcut(keyEvent("C", "KeyC", { ctrl: true, shift: true }))).toBe(true);
    expect(isBlockedShortcut(keyEvent("K", "KeyK", { ctrl: true, shift: true }))).toBe(true);
    expect(isBlockedShortcut(keyEvent("F12", "F12"))).toBe(true);
  });
  it("código-fonte, guardar, imprimir, copiar, cortar, colar e seleccionar tudo", () => {
    for (const [key, code] of [["u", "KeyU"], ["s", "KeyS"], ["p", "KeyP"], ["c", "KeyC"], ["x", "KeyX"], ["v", "KeyV"], ["a", "KeyA"]]) {
      expect(isBlockedShortcut(keyEvent(key, code, { ctrl: true }))).toBe(true);
    }
  });
  it("com Caps Lock (tecla em maiúscula)", () => {
    expect(isBlockedShortcut(keyEvent("S", "KeyS", { ctrl: true }))).toBe(true);
  });
  it("recarregar: F5, Ctrl+R e Ctrl+Shift+R", () => {
    expect(isBlockedShortcut(keyEvent("F5", "F5"))).toBe(true);
    expect(isBlockedShortcut(keyEvent("r", "KeyR", { ctrl: true }))).toBe(true);
    expect(isBlockedShortcut(keyEvent("R", "KeyR", { ctrl: true, shift: true }))).toBe(true);
  });
});

describe("isBlockedShortcut — Mac", () => {
  it("ferramentas de programador com Cmd+Option (e.key é um carácter especial)", () => {
    expect(isBlockedShortcut(keyEvent("ˆ", "KeyI", { meta: true, alt: true }))).toBe(true);
    expect(isBlockedShortcut(keyEvent("∆", "KeyJ", { meta: true, alt: true }))).toBe(true);
    expect(isBlockedShortcut(keyEvent("ç", "KeyC", { meta: true, alt: true }))).toBe(true);
    expect(isBlockedShortcut(keyEvent("˚", "KeyK", { meta: true, alt: true }))).toBe(true);
  });
  it("inspector do Chrome com Cmd+Shift+C", () => {
    expect(isBlockedShortcut(keyEvent("c", "KeyC", { meta: true, shift: true }))).toBe(true);
  });
  it("código-fonte com Cmd+U e Cmd+Option+U", () => {
    expect(isBlockedShortcut(keyEvent("u", "KeyU", { meta: true }))).toBe(true);
    expect(isBlockedShortcut(keyEvent("¨", "KeyU", { meta: true, alt: true }))).toBe(true);
  });
  it("recarregar com Cmd+R e Cmd+Shift+R", () => {
    expect(isBlockedShortcut(keyEvent("r", "KeyR", { meta: true }))).toBe(true);
    expect(isBlockedShortcut(keyEvent("R", "KeyR", { meta: true, shift: true }))).toBe(true);
  });
  it("guardar, imprimir, copiar, cortar, colar e seleccionar tudo com Cmd", () => {
    for (const [key, code] of [["s", "KeyS"], ["p", "KeyP"], ["c", "KeyC"], ["x", "KeyX"], ["v", "KeyV"], ["a", "KeyA"]]) {
      expect(isBlockedShortcut(keyEvent(key, code, { meta: true }))).toBe(true);
    }
  });
});

describe("isBlockedShortcut — teclas que continuam livres", () => {
  it("escrever letras sem modificadores", () => {
    expect(isBlockedShortcut(keyEvent("c", "KeyC"))).toBe(false);
    expect(isBlockedShortcut(keyEvent("C", "KeyC", { shift: true }))).toBe(false);
  });
  it("Option sozinho no Mac (acentos)", () => {
    expect(isBlockedShortcut(keyEvent("ç", "KeyC", { alt: true }))).toBe(false);
  });
  it("atalhos não listados", () => {
    expect(isBlockedShortcut(keyEvent("z", "KeyZ", { ctrl: true }))).toBe(false);
    expect(isBlockedShortcut(keyEvent("z", "KeyZ", { meta: true }))).toBe(false);
  });
});
