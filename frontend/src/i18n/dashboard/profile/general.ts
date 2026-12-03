/**
 * src/i18n/dashboard/profile/general.ts
 *
 * Textos gerais da página de perfil (título, descrição, editar fotografia,
 * nível QECR, nome e avatar por omissão, "Saved!") e alerta de falha a
 * gravar, partilhado pelas definições e pelos interesses.
 */
import type { SupportedLanguage } from "../../language";

/** Textos gerais da página de perfil e o aviso de falha a gravar. */
export const profileGeneralTranslations: Record<
  string,
  Record<SupportedLanguage, string>
> = {
  profileDesc: {
    "en-GB": "Manage your learning journey and personal details",
    "en-US": "Manage your educational history and personal information",
    "pt-PT": "Gere o teu percurso de aprendizagem e dados pessoais",
    "pt-BR": "Gerencie sua trajetória de aprendizagem e dados pessoais",
    es: "Gestiona tu trayectoria formativa y datos personales",
  },
  editPhoto: {
    "en-GB": "Edit photo",
    "en-US": "Edit photo",
    "pt-PT": "Editar foto",
    "pt-BR": "Editar foto",
    es: "Editar foto",
  },
  saveFailedModalTitle: {
    "en-GB": "Changes not saved",
    "en-US": "Changes not saved",
    "pt-PT": "Alterações não guardadas",
    "pt-BR": "Alterações não salvas",
    es: "Cambios no guardados",
  },
  saveFailedModalBody: {
    "en-GB": "We couldn't save your changes. Please try again",
    "en-US": "We couldn't save your changes. Please try again",
    "pt-PT": "Não foi possível guardar as tuas alterações. Por favor, tenta novamente",
    "pt-BR": "Não foi possível salvar suas alterações. Por favor, tente novamente",
    es: "No hemos podido guardar tus cambios. Por favor, inténtalo de nuevo",
  },
  studentFallbackName: {
    "en-GB": "Student",
    "en-US": "Student",
    "pt-PT": "Aluno",
    "pt-BR": "Aluno",
    es: "Estudiante",
  },
  avatarWrongType: {
    "en-GB": "Choose a JPEG, PNG, WebP or GIF image",
    "en-US": "Choose a JPEG, PNG, WebP or GIF image",
    "pt-PT": "Escolhe uma imagem em formato JPEG, PNG, WebP ou GIF",
    "pt-BR": "Escolha uma imagem no formato JPEG, PNG, WebP ou GIF",
    es: "Elige una imagen en formato JPEG, PNG, WebP o GIF",
  },
  avatarTooLarge: {
    "en-GB": "The image is larger than 2 MB. Choose a smaller one",
    "en-US": "The image is larger than 2 MB. Choose a smaller one",
    "pt-PT": "A imagem tem mais de 2 MB. Escolhe uma imagem mais pequena",
    "pt-BR": "A imagem tem mais de 2 MB. Escolhe uma menor",
    es: "La imagen supera los 2 MB. Elige una más pequeña",
  },
  avatarUploadFailed: {
    "en-GB": "The photo could not be saved. Your previous photo is still there - try again",
    "en-US": "The photo could not be saved. Your previous photo is still there - try again",
    "pt-PT": "Não foi possível guardar a fotografia. A fotografia anterior ainda está lá - tenta novamente",
    "pt-BR": "Não foi possível salvar a foto. A foto anterior ainda está lá - tente novamente",
    es: "No se ha podido guardar la foto. La foto anterior sigue ahí; inténtalo de nuevo",
  },
  avatarAlt: {
    "en-GB": "Avatar",
    "en-US": "Avatar",
    "pt-PT": "Avatar",
    "pt-BR": "Avatar",
    es: "Avatar",
  },
  cefrLevelBadge: {
    "en-GB": "CEFR {level}",
    "en-US": "CEFR {level}",
    "pt-PT": "QECR {level}",
    "pt-BR": "QECR {level}",
    es: "MCER {level}",
  },
};
