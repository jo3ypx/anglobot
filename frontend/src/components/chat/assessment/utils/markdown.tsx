/**
 * src/components/chat/assessment/utils/markdown.tsx
 *
 * renderBold: converte o negrito e o itálico em sintaxe markdown dos textos
 * vindos do backend em elementos React. O exame e o Progress Check usam-no nas
 * instruções, rubricas e títulos; o banco do Practice usa-o em todo o texto
 * que o aluno lê (tema, enunciado, frases, diálogos, textos de apoio,
 * transcrições, pistas), porque o itálico do livro vem nos ficheiros como
 * *itálico* (o loader confirma que está bem fechado). O sublinhado do livro
 * (as partes a que as perguntas se referem, nos diálogos de um matching) vem
 * como __sublinhado__ e é desenhado com <u>.
 *
 * plainText: o mesmo texto sem os asteriscos, para os sítios onde não há
 * formatação (aria-label, title, texto de uma mensagem).
 *
 * renderStemWithGaps: o mesmo que renderBold, mais os marcadores de lacuna
 * [[N]] que os enunciados de escolha de palavra trazem. Vive aqui, e não em
 * cada componente, porque é a mesma forma de conteúdo em todos eles — o
 * enunciado com o marcador e um dicionário de opções — e um componente que o
 * não aplique mostra o marcador ao aluno.
 */
import React from "react";

/**
 * Um pedaço formatado: sublinhado, negrito ou itálico. O itálico pode levar
 * negrito dentro ("*Letter **h**: Turkey*", como o resumo do step escreve),
 * por isso a expressão do itálico deixa passar um "**…**" inteiro — sem isso,
 * o asterisco de abrir ficava sem par e aparecia no ecrã.
 */
const MARKDOWN_TOKEN =
  /(__[^_]+?__|\*\*[^*]+?\*\*|\*(?!\*)(?:[^*]|\*\*[^*]+?\*\*)+?\*(?!\*))/;

/**
 * Converte "**negrito**", "*itálico*" e "__sublinhado__" em elementos React.
 * Trata os casos encaixados: o conteúdo de cada pedaço volta a passar pelo
 * mesmo parser.
 */
export function renderBold(text: string): React.ReactNode {
  const parts = text.split(MARKDOWN_TOKEN);
  return parts.map((part, index) => {
    if (part.startsWith("__") && part.endsWith("__") && part.length > 4) {
      return (
        <u key={index} className="underline decoration-2 underline-offset-4">
          {renderBold(part.slice(2, -2))}
        </u>
      );
    }
    if (part.startsWith("**") && part.endsWith("**") && part.length > 4) {
      // Negrito em indigo, a condizer com o resto do destaque visual do exame.
      return (
        <strong key={index} className="text-indigo-300">
          {renderBold(part.slice(2, -2))}
        </strong>
      );
    }
    if (part.startsWith("*") && part.endsWith("*") && part.length > 2) {
      return (
        <em key={index} className="italic">
          {renderBold(part.slice(1, -1))}
        </em>
      );
    }
    return <React.Fragment key={index}>{part}</React.Fragment>;
  });
}

/** Separa o enunciado nos marcadores de lacuna, mantendo-os como pedaços. */
const GAP_TOKEN = /(\[\[\d+\]\])/g;

/**
 * Desenha um enunciado com lacunas: cada "[[N]]" fica um traço à espera da
 * resposta e, escolhida uma opção, o texto dela no lugar do traço; o resto do
 * enunciado passa pelo renderBold. O rótulo do traço vem de fora porque esta
 * função não é um componente e não pode ler a língua activa.
 */
export function renderStemWithGaps(
  stem: string,
  options: Record<string, string>,
  chosen: string,
  blankLabel: string,
): React.ReactNode {
  return stem.split(GAP_TOKEN).map((part, index) => {
    if (/^\[\[\d+\]\]$/.test(part)) {
      const text = options[chosen];
      return text ? (
        <span key={index} className="gap-fill-chosen">
          {renderBold(text)}
        </span>
      ) : (
        <span key={index} className="gap-fill-blank" aria-label={blankLabel} />
      );
    }
    return <React.Fragment key={index}>{renderBold(part)}</React.Fragment>;
  });
}

/** Texto sem as marcas de negrito, itálico e sublinhado ("*be*: questions" → "be: questions"). */
export function plainText(text: string): string {
  return text
    .replace(/__([^_]+?)__/g, "$1")
    .replace(/\*\*([^*]+)\*\*/g, "$1")
    .replace(/\*([^*]+)\*/g, "$1");
}
