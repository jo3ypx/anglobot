/**
 * src/components/dashboard/practice/bank/FactFile.tsx
 *
 * Ficha pessoal (FACT FILE) e perfil (Personal profile) como no livro, para o
 * guided_writing: a ficha e o perfil do modelo (SOURCE_TYPE: profile) e a
 * ficha que a tarefa dá (FACT_FILE:).
 *
 * A ficha tem a faixa com o título e uma linha por campo, com o ícone do
 * livro, o rótulo a negrito e o valor. Os ícones são desenhos próprios, sólidos
 * como os do livro (o lucide-react só tem ícones de contorno e nenhum
 * calendário com "Jan 1st"); são decorativos (aria-hidden), porque o rótulo
 * já diz o que é cada campo. Os campos e a ordem vêm do loader
 * (load_practice_exercises.FACT_FILE_LABELS).
 *
 * O perfil é um cartão com o título a negrito e o texto em letra serifada,
 * como o livro o imprime.
 */
import React from "react";
import { renderBold } from "../../../chat/assessment/utils/markdown";

/** Uma linha do fact file: o campo e o seu valor. */
export interface FactFileEntry {
  /** Nome do campo ("Name", "Age", …); escolhe também o ícone. */
  label: string;
  /** Valor do campo. */
  value: string;
}

/** Cor dos traços desenhados por cima de um ícone sólido (o fundo das barras presas). */
const CUTOUT = "rgb(10,14,26)";

/** Desenho do ícone de cada campo, dentro de um `viewBox` de 24×24. */
const ICONS: Record<string, React.ReactNode> = {
  Name: (
    <>
      <circle cx="12" cy="7" r="4" />
      <path d="M4 21c0-4.4 3.6-8 8-8s8 3.6 8 8z" />
    </>
  ),
  Age: (
    <>
      <rect x="3" y="4" width="18" height="17" rx="2" />
      <rect x="7" y="2" width="2" height="4" rx="1" />
      <rect x="15" y="2" width="2" height="4" rx="1" />
      <text x="12" y="11.5" fontSize="4.5" fontWeight="700" textAnchor="middle" fill={CUTOUT}>Jan</text>
      <text x="12" y="18.5" fontSize="6" fontWeight="700" textAnchor="middle" fill={CUTOUT}>1st</text>
    </>
  ),
  Nationality: (
    <>
      <rect x="4" y="3" width="2" height="18" rx="1" />
      <path d="M6 4h12l-3 4.5 3 4.5H6z" />
    </>
  ),
  "Lives in": (
    <>
      <circle cx="12" cy="12" r="9" />
      <path d="M3 12h18M12 3c3 3.2 3 14.8 0 18M12 3c-3 3.2-3 14.8 0 18" stroke={CUTOUT} strokeWidth="1.5" fill="none" />
    </>
  ),
  Hometown: <path d="M2 20 9 7l4 7 2-3 7 9z" />,
  // A grafia britânica do mesmo campo.
  "Home town": <path d="M2 20 9 7l4 7 2-3 7 9z" />,
  "Job/Occupation": (
    <>
      <rect x="3" y="7" width="18" height="13" rx="2" />
      <path d="M9 7V5a1 1 0 0 1 1-1h4a1 1 0 0 1 1 1v2h-2V6h-2v1z" />
    </>
  ),
  Likes: (
    <path d="M2 10h4v11H2zM8 21V10l4-7c1.7 0 2.7 1.2 2.4 2.8L14 9h5.5c1.4 0 2.4 1.3 2 2.6l-2.2 7.5c-.3 1.1-1.2 1.9-2.4 1.9z" />
  ),
};

/** Props do `FactFile`. */
interface FactFileProps {
  /** Linhas do fact file, pela ordem em que são mostradas. */
  entries: FactFileEntry[];
}

/** Desenha o cartão do fact file: uma linha por campo, com o seu ícone. */
export const FactFile: React.FC<FactFileProps> = ({ entries }) => (
  <section lang="en" className="overflow-hidden rounded-2xl border border-white/10 bg-black/20">
    <h4 className="bg-white/15 px-4 py-2 text-base font-black uppercase tracking-wider text-white">Fact file</h4>
    <dl className="space-y-2 p-4">
      {entries.map((entry) => (
        <div key={entry.label} className="flex items-start gap-3">
          <svg
            viewBox="0 0 24 24"
            aria-hidden="true"
            focusable="false"
            className="mt-0.5 h-6 w-6 shrink-0 fill-current text-indigo-200"
          >
            {ICONS[entry.label]}
          </svg>
          <div className="min-w-0 text-lg leading-relaxed">
            <dt className="inline font-bold text-white">{entry.label}:</dt>{" "}
            <dd className="inline text-white/90">{entry.value}</dd>
          </div>
        </div>
      ))}
    </dl>
  </section>
);

/** Props do `ProfileCard`. */
interface ProfileCardProps {
  /** Título do perfil. */
  title: string;
  /** Parágrafos do texto, pela ordem. */
  paragraphs: string[];
}

/** Desenha o cartão do perfil: título a negrito e o texto em letra serifada. */
export const ProfileCard: React.FC<ProfileCardProps> = ({ title, paragraphs }) => (
  <article lang="en" className="space-y-2 rounded-2xl border border-white/10 bg-black/20 p-5">
    <h4 className="font-serif text-lg font-bold text-white">{title}</h4>
    {paragraphs.map((paragraph, index) => (
      <p key={index} className="whitespace-pre-line font-serif text-lg leading-relaxed text-white/90">
        {renderBold(paragraph)}
      </p>
    ))}
  </article>
);
