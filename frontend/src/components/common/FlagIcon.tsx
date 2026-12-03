/**
 * src/components/common/FlagIcon.tsx
 *
 * Uma bandeira de país do pacote `flag-icons` (MIT), servida com a app pelo
 * Vite: o global.css importa o CSS do pacote, e cada classe `fi fi-<código>`
 * aponta para o SVG que lá está. Nenhuma página contacta uma CDN.
 *
 * Os emojis de bandeira (🇵🇹, 🇧🇷, ...) não são usados porque o Windows os
 * desenha como duas letras soltas.
 *
 * Todos os códigos que a app mostra (lib/languageMeta.ts, a barra lateral, o
 * roadmap e os campos `flag` das fixtures) são conferidos contra o pacote em
 * tests/flagCodes.test.ts.
 */
import React from "react";

/** O que a bandeira precisa de receber. */
interface FlagIconProps {
  /** Código ISO 3166-1 alpha-2 do país, em minúsculas (ex.: "pt", "br", "es"). */
  countryCode: string;
  /** Largura em píxeis; a altura sai daqui, na proporção 4:3. */
  size?: number;
  /** Classes acrescentadas ao elemento, para quem a usa ajustar o aspecto. */
  className?: string;
  /**
   * Nome lido pelos leitores de ecrã quando a bandeira tem significado por si
   * só (por exemplo, "Inglês britânico" no cabeçalho do roadmap). Sem ele a
   * bandeira é decorativa — o nome da língua aparece em texto ao lado — e fica
   * escondida.
   */
  label?: string;
}

/**
 * Desenha a bandeira. Um código que não sejam duas letras devolve `null`, em
 * vez de pedir um SVG que não existe.
 */
export const FlagIcon: React.FC<FlagIconProps> = ({
  countryCode,
  size = 40,
  className = "",
  label,
}) => {
  const code = countryCode.trim().toLowerCase();
  if (!/^[a-z]{2}$/.test(code)) return null;
  return (
    <span
      className={`fi fi-${code} inline-block shrink-0 rounded-md shadow-sm ${className}`}
      style={{ width: size, height: Math.round(size * 0.75), backgroundSize: "cover", lineHeight: "normal" }}
      {...(label ? { role: "img", "aria-label": label } : { "aria-hidden": true })}
    />
  );
};
