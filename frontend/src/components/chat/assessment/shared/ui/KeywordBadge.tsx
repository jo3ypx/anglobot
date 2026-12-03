/**
 * src/components/chat/assessment/shared/ui/KeywordBadge.tsx
 *
 * Marcador âmbar da palavra-chave de uma key word transformation, partilhado
 * pelo exame, pelo Progress Check e pelo banco do Practice. O leitor de ecrã
 * ouve "Key word:" antes da palavra, porque a cor sozinha não diz o que ela é.
 */

import { useTranslation } from "../../../../../hooks/i18n/useTranslation";

/**
 * Desenha a palavra-chave. O rótulo "Key word" fica em `sr-only` (só para
 * leitores de ecrã) e a palavra leva `lang="en"`, para a síntese de voz a ler
 * em inglês mesmo com a interface noutra língua.
 *
 * `inline-block`: num contentor flex o elemento já seria bloco, mas quem o
 * desenha como filho de um `space-y-*` (WrittenGapItems.tsx) deixava-o inline,
 * e num elemento inline a margem de cima não conta — o marcador encostava ao
 * campo de resposta da linha seguinte.
 */
export const KeywordBadge: React.FC<{ keyword: string }> = ({ keyword }) => {
  const { t } = useTranslation();
  return (
    <span className="inline-block w-fit rounded-xl border border-amber-400/40 bg-amber-500/15 px-3 py-1.5 text-xs font-black uppercase tracking-widest text-amber-200">
      <span className="sr-only">{t("keywordLabel")}: </span>
      <span lang="en">{keyword}</span>
    </span>
  );
};
