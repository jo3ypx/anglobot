/**
 * src/i18n/dashboard/profile/settings/name.ts
 *
 * Secção "Nome" das definições do perfil: campos, validação e alerta de
 * sucesso.
 */
import type { SupportedLanguage } from "../../../language";

/** Campos, validação e aviso de sucesso da secção do nome, nas definições do perfil. */
export const settingsNameTranslations: Record<string, Record<SupportedLanguage, string>> = {
  nameSetting: {
    "en-GB": "Change your name",
    "en-US": "Change your name",
    "pt-PT": "Alterar o teu nome",
    "pt-BR": "Alterar o seu nome",
    es: "Cambiar tu nombre",
  },
  nameSettingHint: {
    "en-GB": "The name AngloBot calls you by, shown across the app",
    "en-US": "The name AngloBot calls you by, shown across the app",
    "pt-PT": "O nome por que o AngloBot te trata, mostrado em toda a aplicação",
    "pt-BR": "O nome pelo qual o AngloBot te chama, exibido em todo o aplicativo",
    es: "El nombre por el que AngloBot te llama, visible en toda la aplicación",
  },
  firstNamePlaceholder: {
    "en-GB": "First name",
    "en-US": "First name",
    "pt-PT": "Nome próprio",
    "pt-BR": "Primeiro nome",
    es: "Primer nombre",
  },
  lastNamePlaceholder: {
    "en-GB": "Last name (optional)",
    "en-US": "Last name (optional)",
    "pt-PT": "Apelido (opcional)",
    "pt-BR": "Sobrenome (opcional)",
    es: "Apellido (opcional)",
  },
  nameRequired: {
    "en-GB": "This field is required",
    "en-US": "This field is required",
    "pt-PT": "Este campo é obrigatório",
    "pt-BR": "Este campo é obrigatório",
    es: "Este campo es obligatorio",
  },
  nameTooShort: {
    "en-GB": "Must be at least 2 characters",
    "en-US": "Must be at least 2 characters",
    "pt-PT": "Tem de ter, pelo menos, 2 caracteres",
    "pt-BR": "Deve ter pelo menos 2 caracteres",
    es: "Debe tener al menos 2 caracteres",
  },
  nameInvalidChars: {
    "en-GB": "Only letters, spaces, hyphens and apostrophes are allowed",
    "en-US": "Only letters, spaces, hyphens and apostrophes are allowed",
    "pt-PT": "Só são permitidas letras, espaços, hífens e apóstrofos",
    "pt-BR": "Só são permitidas letras, espaços, hífens e apóstrofos",
    es: "Solo se permiten letras, espacios, guiones y apóstrofos",
  },
  nameSavedModalTitle: {
    "en-GB": "Name updated",
    "en-US": "Name updated",
    "pt-PT": "Nome atualizado",
    "pt-BR": "Nome atualizado",
    es: "Nombre actualizado",
  },
  nameSavedModalBody: {
    "en-GB": "Your name was saved successfully",
    "en-US": "Your name was saved successfully",
    "pt-PT": "O teu nome foi guardado com sucesso",
    "pt-BR": "Seu nome foi salvo com sucesso",
    es: "Tu nombre se ha guardado correctamente",
  },
};
