/**
 * src/tests/speechText.test.ts
 *
 * Fixa as regras de lib/speechText.ts:textForSpeech (o que a leitura em voz
 * alta tira do texto das bolhas).
 */
import { describe, it, expect } from "vitest";
import { textForSpeech } from "../lib/speechText";

describe("textForSpeech", () => {
  it("tira emojis, incluindo os compostos", () => {
    expect(textForSpeech("Wonderful! Let's begin 🎉")).toBe("Wonderful! Let's begin");
    expect(textForSpeech("Great job 👍🏽 and 👨‍👩‍👧 ❤️")).toBe("Great job and");
    expect(textForSpeech("Just type your answers as we go. 📝")).toBe("Just type your answers as we go.");
  });

  it("tira os rótulos no início das linhas e mantém o conteúdo", () => {
    const message =
      "*pretty*\n\n**Definition:** quite, but not very\n\nExample: *It's pretty cold today.*\n\n**Note:** informal";
    expect(textForSpeech(message)).toBe("pretty\nquite, but not very\nIt's pretty cold today.\ninformal");
    expect(textForSpeech("Example sentence: She works hard.")).toBe("She works hard.");
  });

  it("não tira as mesmas palavras a meio de uma frase", () => {
    expect(textForSpeech("For example: a note on the definition.")).toBe("For example: a note on the definition.");
  });

  it("mantém os hífenes dentro das palavras", () => {
    expect(textForSpeech("a well-known follow-up for twenty-one students")).toBe(
      "a well-known follow-up for twenty-one students",
    );
  });

  it("tira marcadores de lista, separadores e hífenes soltos", () => {
    expect(textForSpeech("- first\n* second\n+ third\n---\nend - ok")).toBe("first\nsecond\nthird\nend ok");
  });

  it("tira a formatação de markdown", () => {
    expect(textForSpeech("## Title\n**bold** and _italic_ and `code` and ~~old~~")).toBe(
      "Title\nbold and italic and code and old",
    );
  });

  it("lê só o texto dos links", () => {
    expect(textForSpeech("See [the guide](https://example.com/guide) now.")).toBe("See the guide now.");
  });

  it("lê as lacunas como pausa", () => {
    expect(textForSpeech("She _____ to work every day.")).toBe("She, to work every day.");
    expect(textForSpeech("_____ you like it?")).toBe("you like it?");
  });

  it("lê como pausa a seta e o ponto médio que separam duas formas", () => {
    // A voz dizia o nome do símbolo em vez de fazer a pausa.
    expect(textForSpeech("*I am* → **I'm**")).toBe("I am, I'm");
    expect(textForSpeech("Australia → Australian, Italy → Italian")).toBe(
      "Australia, Australian, Italy, Italian",
    );
    expect(textForSpeech("**this** = one person · **these** = two or more people")).toBe(
      "this = one person, these = two or more people",
    );
    expect(textForSpeech("It is possible that she missed the train. (may) → She may have missed the train.")).toBe(
      "It is possible that she missed the train. (may), She may have missed the train.",
    );
  });

  it("mantém travessões, números e pontuação", () => {
    expect(textForSpeech("Your wife – wow! That's 2 things: A) yes, B) no.")).toBe(
      "Your wife – wow! That's 2 things: A) yes, B) no.",
    );
  });

  it("nos diálogos, lê o nome do falante com uma pausa antes da fala", () => {
    const dialogue =
      "**SAM:** Hi, James! Long time no see!\nJAMES: Hi, Sam. What a lovely surprise!\nMARY ANN: Nice to meet you, too.";
    expect(textForSpeech(dialogue)).toBe(
      "Sam. Hi, James! Long time no see!\nJames. Hi, Sam. What a lovely surprise!\nMary Ann. Nice to meet you, too.",
    );
    expect(textForSpeech("A: How was the restaurant?\nB: Oh, it was all right.")).toBe(
      "A. How was the restaurant?\nB. Oh, it was all right.",
    );
  });

  it("não trata como falante um rótulo, uma palavra normal ou uma sigla a meio da linha", () => {
    expect(textForSpeech("NOTE: informal")).toBe("informal");
    expect(textForSpeech("Remember: use the present simple.")).toBe("Remember: use the present simple.");
    expect(textForSpeech("We met at the BBC: it was great.")).toBe("We met at the BBC: it was great.");
  });

  it("devolve vazio quando não sobra nada para dizer", () => {
    expect(textForSpeech("🎉 📝")).toBe("");
    expect(textForSpeech("**Note:**")).toBe("");
  });
});

describe("barra entre alternativas", () => {
  it('reads "/" as "or" between words and leaves numbers alone', () => {
    // A voz dizia "slash" ou saltava a segunda alternativa.
    expect(textForSpeech("the UK / Britain")).toBe("the UK or Britain");
    expect(textForSpeech("he/she")).toBe("he or she");
    expect(textForSpeech("20/20")).toBe("20/20");
  });
});
