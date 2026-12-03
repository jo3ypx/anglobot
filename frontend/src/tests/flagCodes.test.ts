/**
 * src/tests/flagCodes.test.ts
 *
 * Todas as bandeiras que a app mostra existem no pacote flag-icons, que as
 * serve com a app (components/common/FlagIcon.tsx): os códigos das
 * línguas (lib/languageMeta.ts) e os campos `flag` das fixtures (as fichas e
 * os diálogos das lições).
 *
 * Lê o pacote instalado em node_modules e as fixtures do backend no disco.
 */
import { describe, expect, it } from "vitest";
import { existsSync, readdirSync, readFileSync, statSync } from "node:fs";
import { join, resolve } from "node:path";
import { ENGLISH_META_BY_VARIANT, LANGUAGE_META } from "../lib/languageMeta";

/** A raiz do frontend, de onde saem os caminhos abaixo. */
const FRONTEND = resolve(__dirname, "../..");
/** Pasta dos SVG na proporção 4:3, a única que a app usa. */
const FLAGS = join(FRONTEND, "node_modules/flag-icons/flags/4x3");
/** O CSS do pacote, onde estão as classes `fi-<código>`. */
const FLAG_CSS = join(FRONTEND, "node_modules/flag-icons/css/flag-icons.min.css");
/** As fixtures do backend, que trazem campos `flag` nas fichas e nos diálogos. */
const FIXTURES = resolve(FRONTEND, "../backend/api/fixtures");

/** Os códigos de bandeira usados nas fixtures, lidos de todos os JSON que lá estão. */
function fixtureFlagCodes(): Set<string> {
  const codes = new Set<string>();
  const walk = (dir: string) => {
    for (const name of readdirSync(dir)) {
      const path = join(dir, name);
      if (statSync(path).isDirectory()) walk(path);
      else if (name.endsWith(".json")) {
        for (const match of readFileSync(path, "utf-8").matchAll(/"flag"\s*:\s*"([^"]*)"/g)) {
          codes.add(match[1].trim().toLowerCase());
        }
      }
    }
  };
  if (existsSync(FIXTURES)) walk(FIXTURES);
  return codes;
}

describe("bandeiras do pacote flag-icons", () => {
  const appCodes = [
    ...Object.values(ENGLISH_META_BY_VARIANT).map((meta) => meta.countryCode),
    ...Object.values(LANGUAGE_META).map((meta) => meta.countryCode),
  ];

  it("o pacote está instalado", () => {
    expect(existsSync(FLAGS)).toBe(true);
    expect(existsSync(FLAG_CSS)).toBe(true);
  });

  it("cada código das línguas e das fixtures tem SVG e classe no pacote", () => {
    const css = readFileSync(FLAG_CSS, "utf-8");
    const codes = new Set([...appCodes, ...fixtureFlagCodes()]);
    const missing = [...codes].filter(
      (code) => !/^[a-z]{2}$/.test(code) || !existsSync(join(FLAGS, `${code}.svg`)) || !css.includes(`.fi-${code}`),
    );
    expect(missing).toEqual([]);
  });

  it("as fixtures usam as bandeiras que a app conhece", () => {
    expect(fixtureFlagCodes().size > 0).toBe(true);
  });
});
