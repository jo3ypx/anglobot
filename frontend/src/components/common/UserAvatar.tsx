/**
 * src/components/common/UserAvatar.tsx
 *
 * Fotografia do utilizador ou, sem fotografia, as iniciais do nome (ver
 * `getUserInitials`). Sem nome nem username, mostra um ícone genérico.
 * Ocupa todo o contentor onde é colocado.
 */
import React from "react";
import { User } from "lucide-react";
import { getUserInitials } from "../../lib/userInitials";

/** O que o avatar precisa para se desenhar. */
interface UserAvatarProps {
  /** URL da fotografia; null ou "" mostra as iniciais. */
  src: string | null | undefined;
  /** Primeiro nome, para as iniciais. */
  firstName?: string | null;
  /** Apelido, para as iniciais. */
  lastName?: string | null;
  /** Nome de utilizador, usado nas iniciais quando não há nome próprio. */
  username?: string | null;
  /** Texto alternativo da fotografia. */
  alt: string;
  /** Classes do tamanho das iniciais (ex.: "text-2xl"). */
  initialsClassName?: string;
}

/**
 * Com `src`, mostra a imagem recortada ao contentor. Sem ela, um quadrado
 * índigo com as iniciais; sem iniciais, o ícone de pessoa. Nas duas formas
 * sem imagem, o `alt` passa a ser o nome acessível do elemento.
 */
export const UserAvatar: React.FC<UserAvatarProps> = ({
  src,
  firstName,
  lastName,
  username,
  alt,
  initialsClassName = "text-sm",
}) => {
  if (src) {
    return <img src={src} alt={alt} className="w-full h-full object-cover" />;
  }
  const initials = getUserInitials(firstName, lastName, username);
  return (
    <span
      role="img"
      aria-label={alt}
      className={`w-full h-full flex items-center justify-center bg-indigo-700 text-white font-black select-none ${initialsClassName}`}
    >
      {initials || <User size="45%" aria-hidden="true" />}
    </span>
  );
};
