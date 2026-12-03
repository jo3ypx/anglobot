/**
 * src/tests/i18nBoundary.test.ts
 *
 * A fronteira entre as áreas de textos que viajam no primeiro pedido e as que
 * chegam com a primeira página de trás da autenticação.
 *
 * As áreas do roadmap, do perfil, do Practice, da barra lateral, das
 * conversas, das lições e das provas vivem em `i18n/appTranslations.ts` e só
 * entram no `translations` quando o `appPage()` de App.tsx as carrega, antes
 * de montar a página que as pediu. Nada do que corre antes desse ponto pode
 * depender de uma chave que esteja do outro lado: pedi-la devolveria o nome
 * cru da chave, sem erro nenhum.
 *
 * O que corre antes desse ponto é o que se alcança a partir do main.tsx sem
 * passar por nenhum `import()` — a mesma regra pela qual o Vite decide o que
 * entra no pedaço inicial. O teste percorre esse grafo, tira-lhe as chaves
 * escritas à letra e confirma que todas pertencem a uma área do lado de cá.
 *
 * Isto cobre também a regressão mais provável, que não é uma chave: um
 * `import` normal de um módulo do dashboard num ficheiro que corre antes do
 * login traz a área inteira de volta para o pedaço inicial.
 *
 * Tudo aqui é lido do código-fonte, e não do objecto `translations`: o
 * tests/setup.ts carrega o appTranslations.ts em todos os ficheiros de teste,
 * por isso em runtime as chaves das duas bandas estão sempre presentes.
 */
import { describe, expect, it } from "vitest";

/** O código-fonte de todos os módulos da aplicação, em texto. */
const SOURCES = import.meta.glob<string>("../**/*.{ts,tsx}", {
  eager: true,
  query: "?raw",
  import: "default",
});

/**
 * Imports que existem depois de compilar. Um `import type { X } from "y"` é
 * apagado pelo TypeScript e não liga pedaços; um `import(...)` é a própria
 * fronteira, e não é seguido.
 */
const STATIC_IMPORT =
  /^\s*(?:import|export)\s+(?!type\s)[^;]*?from\s+["']([^"']+)["']|^\s*import\s+["']([^"']+)["']/gm;

/** Junta um caminho resolvendo "." e "..", como o resolver de módulos faz. */
function normalise(path: string): string {
  const parts: string[] = [];
  for (const part of path.split("/")) {
    if (part === "." || part === "") continue;
    if (part === ".." && parts.length > 0 && parts[parts.length - 1] !== "..") parts.pop();
    else parts.push(part);
  }
  return parts.join("/");
}

/**
 * O módulo que um especificador designa, na forma das chaves de SOURCES, ou
 * null se não for um módulo da aplicação (um pacote, um CSS, uma imagem).
 *
 * As chaves de SOURCES começam em "../", que é a raiz de src/ vista de dentro
 * de tests/ — daí o "src" nos caminhos montados aqui.
 *
 * @param spec O que está escrito no import.
 * @param from A chave do ficheiro que o escreve.
 */
function resolve(spec: string, from: string): string | null {
  let base: string;
  if (spec.startsWith("@/")) base = normalise(`src/${spec.slice(2)}`);
  else if (spec.startsWith(".")) {
    const dir = from.slice(0, from.lastIndexOf("/")).replace(/^\.\./, "src");
    base = normalise(`${dir}/${spec}`);
  } else return null;

  const relative = base.replace(/^src/, "..");
  for (const candidate of [
    relative,
    `${relative}.ts`,
    `${relative}.tsx`,
    `${relative}/index.ts`,
    `${relative}/index.tsx`,
  ]) {
    if (candidate in SOURCES) return candidate;
  }
  return null;
}

/** Os módulos que entram no pedaço inicial: o main.tsx e o que ele alcança. */
function eagerModules(): Set<string> {
  const seen = new Set<string>();
  const queue = ["../main.tsx"];
  while (queue.length > 0) {
    const file = queue.pop() as string;
    if (seen.has(file)) continue;
    seen.add(file);
    const source = SOURCES[file];
    if (!source) continue;
    for (const match of source.matchAll(STATIC_IMPORT)) {
      const target = resolve(match[1] ?? match[2], file);
      if (target) queue.push(target);
    }
  }
  return seen;
}

/** Uma área de textos que fica do lado de cá da fronteira. */
function isEagerArea(file: string): boolean {
  return (
    file.startsWith("../i18n/") &&
    !file.startsWith("../i18n/chat/") &&
    !file.startsWith("../i18n/dashboard/") &&
    !/\/(translations|appTranslations|language|translate)\.ts$/.test(file)
  );
}

/** Chaves declaradas num ficheiro de área: a primeira coluna do objecto. */
const KEY_DECLARATION = /^ {2}([A-Za-z_][A-Za-z0-9_]*): \{/gm;

/** As chaves de todas as áreas do lado de cá da fronteira. */
function eagerKeys(): Set<string> {
  const keys = new Set<string>();
  for (const [file, source] of Object.entries(SOURCES)) {
    if (!isEagerArea(file)) continue;
    for (const match of source.matchAll(KEY_DECLARATION)) keys.add(match[1]);
  }
  return keys;
}

/**
 * Chaves escritas à letra numa chamada de tradução: `t("x")`,
 * `translate("x")`, `translateTo(lang, "x")`. Chaves montadas em runtime
 * ficam de fora — não há como as apanhar sem correr o código.
 */
const KEY_CALL =
  /\b(?:t|translate|translateTo)\(\s*(?:[A-Za-z][A-Za-z0-9_]*,\s*)?["']([A-Za-z_][A-Za-z0-9_]*)["']/g;

describe("a fronteira do i18n", () => {
  const eager = eagerModules();

  it("o grafo do pedaço inicial foi lido, e não está vazio nem é o projecto todo", () => {
    // Limites contra os dois modos de falha deste teste: um resolve partido
    // dá um grafo minúsculo e passa sempre; seguir os `import type` dá quase
    // o projecto inteiro.
    expect(eager.size).toBeGreaterThan(40);
    expect(eager.size).toBeLessThan(Object.keys(SOURCES).length * 0.6);
    expect(eager.has("../main.tsx")).toBe(true);
    expect(eager.has("../pages/auth/AuthHome.tsx")).toBe(true);
  });

  it("nenhuma página de trás da autenticação entrou no pedaço inicial", () => {
    // O ChatInterface e o Dashboard chegam por `import()`, em App.tsx. Um
    // import normal para qualquer um deles traria a área de textos inteira.
    expect(eager.has("../components/chat/ChatInterface.tsx")).toBe(false);
    expect(eager.has("../pages/dashboard/Dashboard.tsx")).toBe(false);
    expect(eager.has("../i18n/appTranslations.ts")).toBe(false);
  });

  it("o translations.ts importa só as áreas do lado de cá", () => {
    const source = SOURCES["../i18n/translations.ts"] ?? "";
    expect(source).not.toMatch(/from "\.\/(chat|dashboard)\//);

    const lazy = SOURCES["../i18n/appTranslations.ts"] ?? "";
    expect(lazy).toMatch(/from "\.\/chat\//);
    expect(lazy).toMatch(/from "\.\/dashboard\//);
  });

  it("nenhuma chave pedida antes do login está do lado de lá da fronteira", () => {
    const disponiveis = eagerKeys();
    const emFalta: string[] = [];
    let encontradas = 0;

    for (const file of eager) {
      if (file.startsWith("../i18n/")) continue;
      const source = SOURCES[file];
      if (!source) continue;
      for (const match of source.matchAll(KEY_CALL)) {
        encontradas += 1;
        if (!disponiveis.has(match[1])) emFalta.push(`${match[1]}  (${file})`);
      }
    }

    // Chão para as duas expressões regulares: sem chaves encontradas de um
    // lado ou de outro, o resultado abaixo ficava vazio por omissão.
    expect(disponiveis.size).toBeGreaterThan(200);
    expect(encontradas).toBeGreaterThan(50);

    // Se isto falhar: ou a chave passa para uma área de i18n/common,
    // i18n/auth ou i18n/onboarding, ou o ficheiro que a pede deixa de correr
    // antes da autenticação.
    expect(emFalta).toEqual([]);
  });
});
