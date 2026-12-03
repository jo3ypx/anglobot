/**
 * src/i18n/dashboard/profile/interests.ts
 *
 * Secção de interesses da página de perfil, incluindo o alerta de sucesso ao
 * gravar.
 */
import type { SupportedLanguage } from "../../language";

/** Textos da secção de interesses da página de perfil. */
export const profileInterestsTranslations: Record<
  string,
  Record<SupportedLanguage, string>
> = {
  myInterests: {
    "en-GB": "My interests",
    "en-US": "My interests",
    "pt-PT": "Os meus interesses",
    "pt-BR": "Meus interesses",
    es: "Mis intereses",
  },
  addInterests: {
    "en-GB": "Add interests",
    "en-US": "Add interests",
    "pt-PT": "Adicionar interesses",
    "pt-BR": "Adicionar interesses",
    es: "Añadir intereses",
  },
  removeInterest: {
    "en-GB": "Click to remove",
    "en-US": "Click to remove",
    "pt-PT": "Clica para remover",
    "pt-BR": "Clique para remover",
    es: "Haz clic para eliminar",
  },
  noInterestsYet: {
    "en-GB": "No interests added yet",
    "en-US": "No interests added yet",
    "pt-PT": "Ainda não foram adicionados interesses",
    "pt-BR": "Ainda não foram adicionados interesses",
    es: "Aún no se han añadido intereses",
  },
  saveChanges: {
    "en-GB": "Save changes",
    "en-US": "Save changes",
    "pt-PT": "Guardar alterações",
    "pt-BR": "Salvar alterações",
    es: "Guardar cambios",
  },
  savingChanges: {
    "en-GB": "Saving changes...",
    "en-US": "Saving changes...",
    "pt-PT": "A guardar as alterações...",
    "pt-BR": "Salvando as alterações...",
    es: "Guardando los cambios...",
  },
  interestsSavedModalTitle: {
    "en-GB": "Interests updated",
    "en-US": "Interests updated",
    "pt-PT": "Interesses atualizados",
    "pt-BR": "Interesses atualizados",
    es: "Intereses actualizados",
  },
  interestsSavedModalBody: {
    "en-GB": "Your interests were saved successfully",
    "en-US": "Your interests were saved successfully",
    "pt-PT": "Os teus interesses foram guardados com sucesso",
    "pt-BR": "Seus interesses foram salvos com sucesso",
    es: "Tus intereses se han guardado correctamente",
  },
};
