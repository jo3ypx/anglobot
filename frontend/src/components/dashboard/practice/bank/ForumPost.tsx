/**
 * src/components/dashboard/practice/bank/ForumPost.tsx
 *
 * Post de um fórum como no livro (guided_writing com forum_post): título,
 * texto, a barra \"Like · Comment · Share\" e os contadores (gostos e
 * comentários), seguidos da secção \"Comments\". A barra e os contadores são
 * texto, não botões: reproduzem a página do livro e não fazem nada. O leitor de
 * ecrã lê os contadores como \"27 likes, 9 comments\".
 *
 * ForumComment é um comentário publicado (o do aluno, o modelo ou a resposta
 * possível da chave): iniciais ou avatar, nome, \"just now\" e o texto.
 *
 * Tudo o que é parte do fórum fica em inglês (lang=\"en\"), como no livro.
 */
import React from "react";
import { MessageCircle, ThumbsUp } from "lucide-react";
import type { ForumPost as ForumPostData } from "../../../../lib/practiceBank";
import { getUserInitials } from "../../../../lib/userInitials";
import { renderBold } from "../../../chat/assessment/utils/markdown";

/** Props do `ForumPost`. */
interface ForumPostProps {
  /** O post: título, parágrafos e as contagens de gostos e comentários. */
  post: ForumPostData;
  /** A secção \"Comments\": comentários publicados e o campo do comentário. */
  children?: React.ReactNode;
}

/**
 * Desenha o post com o aspecto de uma rede social: título, texto, a barra das
 * contagens e, por baixo, a secção dos comentários com o que vier em `children`.
 */
export const ForumPost: React.FC<ForumPostProps> = ({ post, children }) => (
  <article lang="en" className="overflow-hidden rounded-2xl border border-white/10 bg-black/20">
    <div className="space-y-3 p-5">
      <h3 className="text-lg font-black uppercase tracking-wide text-white">{renderBold(post.title)}</h3>
      {post.paragraphs.map((paragraph, index) => (
        <p key={index} className="text-lg leading-relaxed text-white/90">
          {renderBold(paragraph)}
        </p>
      ))}
    </div>
    <div className="flex flex-wrap items-center justify-between gap-2 border-t border-white/10 px-5 py-2 text-sm font-bold text-white/80">
      <span aria-hidden="true">Like · Comment · Share</span>
      <span className="flex items-center gap-4">
        <span className="flex items-center gap-1">
          <ThumbsUp size={16} aria-hidden="true" />
          <span aria-hidden="true">{post.likes}</span>
        </span>
        <span className="flex items-center gap-1">
          <MessageCircle size={16} aria-hidden="true" />
          <span aria-hidden="true">{post.comments}</span>
        </span>
        <span className="sr-only">{`${post.likes} likes, ${post.comments} comments`}</span>
      </span>
    </div>
    <section aria-label="Comments" className="space-y-3 border-t border-white/10 bg-white/5 px-5 py-3">
      <h4 className="text-xs font-black uppercase tracking-widest text-white/80">Comments</h4>
      {children}
    </section>
  </article>
);

/** Props do `ForumComment`. */
interface ForumCommentProps {
  /** Nome mostrado (o do aluno, ou uma etiqueta como \"Model comment\"). */
  name: string;
  /** Nomes para as iniciais; sem eles, as iniciais saem de `name`. */
  names?: { firstName: string; lastName: string; username: string };
  /** Foto do autor; sem ela, mostra as iniciais. */
  avatar?: string | null;
  /** Texto por baixo do nome (\"just now\"). */
  meta?: string;
  /** Texto do comentário. */
  text: string;
}

/** Um comentário do post: avatar ou iniciais, nome, hora e texto. */
export const ForumComment: React.FC<ForumCommentProps> = ({ name, names, avatar, meta, text }) => {
  /** Iniciais a mostrar quando não há foto. */
  const initials = getUserInitials(names?.firstName ?? name, names?.lastName ?? "", names?.username ?? name);
  return (
    <div lang="en" className="flex gap-3">
      <Avatar avatar={avatar} initials={initials} />
      <div className="min-w-0 flex-1 rounded-xl bg-black/20 px-3 py-2">
        <p className="text-sm font-black text-white">
          {name}
          {meta && <span className="ml-2 text-xs font-bold text-white/80">{meta}</span>}
        </p>
        <p className="whitespace-pre-line text-lg leading-relaxed text-white/90">{renderBold(text)}</p>
      </div>
    </div>
  );
};

/** Avatar redondo do fórum: a foto do aluno ou as iniciais. */
export const Avatar: React.FC<{ avatar?: string | null; initials: string }> = ({ avatar, initials }) =>
  avatar ? (
    <img src={avatar} alt="" className="h-10 w-10 shrink-0 rounded-full object-cover" />
  ) : (
    <span aria-hidden="true" className="flex h-10 w-10 shrink-0 items-center justify-center rounded-full bg-indigo-700 text-sm font-black text-white">
      {initials}
    </span>
  );
