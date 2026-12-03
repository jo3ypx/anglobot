/**
 * src/context/OnboardingContext.tsx
 *
 * Provider do onboarding: dados recolhidos nos passos (língua, nome, avatar,
 * variante, voz, interesses, nível), marca de onboarding a decorrer neste
 * separador (lib/onboardingLock.ts) e reposição dos dados de um passo ao
 * voltar atrás.
 */
import {
  useEffect,
  useState,
  useCallback,
  type ReactNode,
} from "react";
import type { CEFRLevel } from "../types";
import { setOnboardingLanguage, setLearningVariant } from "../i18n/language";
import { holdOnboardingActive } from "../lib/onboardingLock";
import type { ResettableOnboardingStep } from "../lib/onboardingSteps";
import { OnboardingContext } from "./onboardingContextObject";

/* ─── TYPES ────────────────────────────────────────────────────────────────── */

/** Língua nativa escolhida no primeiro passo do onboarding. */
export type NativeLanguage = "pt-PT" | "pt-BR" | "es" | "en";
/** Variante do inglês que o aluno vai aprender. */
export type EnglishVariant = "UK" | "US";

/** Dados recolhidos nos passos do onboarding. */
export interface OnboardingData {
  /** Língua nativa escolhida; null antes do primeiro passo. */
  nativeLanguage: NativeLanguage | null;
  /** true põe a interface na língua nativa; false mantém-na em inglês. */
  useNativeUI: boolean;
  /** Primeiro nome escrito no passo do nome. */
  firstName: string;
  /** Apelido escrito no passo do nome. */
  lastName: string;
  /** Nome de utilizador escolhido, já confirmado como livre. */
  username: string;
  /** Foto escolhida, ainda por enviar; null sem foto. */
  avatar: File | null;
  /** Variante do inglês escolhida; null antes desse passo. */
  variant: EnglishVariant | null;
  /** Voz do bot escolhida; "" antes desse passo. */
  botVoice: string;
  /** Interesses escolhidos, pelos seus slugs. */
  interests: string[];
  /** Nível dado pelo teste de nivelamento; null antes de ele acabar. */
  estimatedLevel: CEFRLevel | null;
}

/** O que o provider dá aos passos do onboarding. */
export interface OnboardingContextType {
  /** Tudo o que já foi recolhido nos passos anteriores. */
  data: OnboardingData;
  /** Grava a língua nativa e muda logo a língua da interface. */
  setNativeLanguage: (lang: NativeLanguage, useNative: boolean) => void;
  /** Grava o primeiro nome. */
  setFirstName: (name: string) => void;
  /** Grava o apelido. */
  setLastName: (name: string) => void;
  /** Grava o nome de utilizador. */
  setUsername: (username: string) => void;
  /** Grava a foto escolhida. */
  setAvatar: (file: File | null) => void;
  /** Grava a variante e regista-a como variante de aprendizagem. */
  setVariant: (variant: EnglishVariant) => void;
  /** Grava a voz do bot. */
  setBotVoice: (voiceId: string) => void;
  /** Grava a lista de interesses. */
  setInterests: (interests: string[]) => void;
  /** Grava o nível dado pelo teste de nivelamento. */
  setEstimatedLevel: (level: CEFRLevel) => void;
  /** Apaga o que um passo tinha recolhido, ao voltar atrás para ele. */
  resetStep: (step: ResettableOnboardingStep) => void;
}

/** O estado com que o onboarding começa, antes de qualquer passo. */
const initialData: OnboardingData = {
  nativeLanguage: null,
  useNativeUI: false,
  firstName: "",
  lastName: "",
  username: "",
  avatar: null,
  variant: null,
  botVoice: "",
  interests: [],
  estimatedLevel: null,
};

/* ─── PROVIDER ─────────────────────────────────────────────────────────────── */

/** Guarda o que os passos do onboarding vão recolhendo, até ao registo. */
export const OnboardingProvider = ({ children }: { children: ReactNode }) => {
  const [data, setData] = useState<OnboardingData>(initialData);

  // Marca este separador como tendo um onboarding a decorrer, com batimento
  // enquanto o provider estiver montado (lib/onboardingLock.ts). A marca
  // expira sozinha se o separador fechar a meio, para não trancar fora da
  // autenticação quem entrar depois.
  useEffect(() => holdOnboardingActive(), []);

  const setNativeLanguage = useCallback(
    (lang: NativeLanguage, useNative: boolean) => {
      setData((prev) => ({
        ...prev,
        nativeLanguage: lang,
        useNativeUI: useNative,
      }));
      // Actualiza a língua da UI imediatamente
      // Se useNative=false, mantém inglês; se true, usa a língua escolhida
      // (NativeLanguage e o tipo aceite por setOnboardingLanguage têm a
      // mesma forma — "pt-PT" | "pt-BR" | "es" | "en" — sem cast.)
      setOnboardingLanguage(useNative ? lang : "en");
    },
    [],
  );

  const setFirstName = useCallback((name: string) => {
    setData((prev) => ({ ...prev, firstName: name }));
  }, []);

  const setLastName = useCallback((name: string) => {
    setData((prev) => ({ ...prev, lastName: name }));
  }, []);

  const setUsername = useCallback((username: string) => {
    setData((prev) => ({ ...prev, username }));
  }, []);

  const setAvatar = useCallback((file: File | null) => {
    setData((prev) => ({ ...prev, avatar: file }));
  }, []);

  const setVariant = useCallback((variant: EnglishVariant) => {
    setData((prev) => ({ ...prev, variant }));
    // Com a interface em inglês, a variante escolhida decide logo entre en-GB e
    // en-US, antes de o perfil existir no servidor.
    setLearningVariant(variant);
  }, []);

  const setBotVoice = useCallback((voiceId: string) => {
    setData((prev) => ({ ...prev, botVoice: voiceId }));
  }, []);

  const setInterests = useCallback((interests: string[]) => {
    setData((prev) => ({ ...prev, interests }));
  }, []);

  const setEstimatedLevel = useCallback((level: CEFRLevel) => {
    setData((prev) => ({ ...prev, estimatedLevel: level }));
  }, []);

  const resetStep = useCallback(
    (step: ResettableOnboardingStep) => {
      setData((prev) => {
        switch (step) {
          case "native-language":
            // Ao voltar para native-language, limpa língua e repõe UI em inglês
            setOnboardingLanguage("en");
            return { ...prev, nativeLanguage: null, useNativeUI: false };
          case "avatar-name":
            return {
              ...prev,
              firstName: "",
              lastName: "",
              username: "",
              avatar: null,
            };
          case "english-variant":
            return { ...prev, variant: null };
          case "voice-selection":
            return { ...prev, botVoice: "" };
          default:
            return prev;
        }
      });
    },
    [],
  );

  return (
    <OnboardingContext.Provider
      value={{
        data,
        setNativeLanguage,
        setFirstName,
        setLastName,
        setUsername,
        setAvatar,
        setVariant,
        setBotVoice,
        setInterests,
        setEstimatedLevel,
        resetStep,
      }}
    >
      {children}
    </OnboardingContext.Provider>
  );
};
