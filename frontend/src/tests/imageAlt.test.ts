/**
 * src/tests/imageAlt.test.ts
 *
 * O texto alternativo das imagens do exame e do Progress Check
 * (lib/imageAlt.ts): a descrição das fixtures quando existe, com o rótulo
 * antes dela; o texto genérico quando não.
 */
import { describe, expect, it } from "vitest";
import { imageAlt } from "../lib/imageAlt";

/**
 * Conteúdo de exercício com uma só descrição, pela chave que é o caminho da
 * imagem. Serve os três casos: caminho conhecido, com rótulo, e desconhecido.
 */
const content = { image_alts: { "B1/uk/speaking/exercise_2/option_1/1A.png": "A woman running across a bridge." } };

describe("texto alternativo das imagens", () => {
  it("usa a descrição das fixtures", () => {
    expect(imageAlt(content, "B1/uk/speaking/exercise_2/option_1/1A.png", "Picture")).toBe(
      "A woman running across a bridge.",
    );
  });

  it("põe o rótulo antes da descrição", () => {
    expect(imageAlt(content, "B1/uk/speaking/exercise_2/option_1/1A.png", "Photo A", "Photo A")).toBe(
      "Photo A: A woman running across a bridge.",
    );
  });

  it("sem descrição, o texto genérico", () => {
    expect(imageAlt(content, "outra.png", "Photo B", "Photo B")).toBe("Photo B");
    expect(imageAlt(undefined, "x.png", "Picture")).toBe("Picture");
  });
});
