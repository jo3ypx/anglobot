/**
 * src/i18n/auth/terms.ts
 *
 * A caixa de aceitação dos termos no registo e o erro de os não ter aceitado
 * (pages/auth/RegisterForm.tsx).
 */
import type { SupportedLanguage } from "../language";

/** As quatro chaves da aceitação dos termos. */
export const authTermsTranslations: Record<string, Record<SupportedLanguage, string>> = {
  iAccept: {
    "en-GB": "I accept the",
    "en-US": "I accept the",
    "pt-PT": "Aceito os",
    "pt-BR": "Aceito os",
    es: "Acepto los",
  },
  termsAndConditions: {
    "en-GB": "Terms and Conditions",
    "en-US": "Terms and Conditions",
    "pt-PT": "Termos e Condições",
    "pt-BR": "Termos e Condições",
    es: "Términos y Condiciones",
  },
  acceptTerms: {
    "en-GB": "Accept",
    "en-US": "Accept",
    "pt-PT": "Aceitar",
    "pt-BR": "Aceitar",
    es: "Aceptar",
  },
  termsSection1: {
    "en-GB": "By creating an account, you agree to use AngloBot for personal, non-commercial English learning purposes. You are responsible for keeping your login credentials secure.",
    "en-US": "By creating an account, you agree to use AngloBot for personal, non-commercial English learning purposes. You are responsible for keeping your login credentials secure.",
    "pt-PT": "Ao criares uma conta, aceitas usar o AngloBot para aprender inglês, com fins pessoais e não comerciais. És responsável por manter seguros os teus dados de acesso.",
    "pt-BR": "Ao criar uma conta, você concorda em utilizar o AngloBot para fins pessoais e não comerciais de aprendizado de inglês. Você é responsável por manter suas credenciais de acesso seguras.",
    es: "Al crear una cuenta, aceptas usar AngloBot con fines personales y no comerciales de aprendizaje de inglés. Eres responsable de mantener seguras tus credenciales de acceso.",
  },
  termsSection2: {
    "en-GB": "AngloBot uses your practice data (messages, answers, progress and voice recordings) to personalise your lessons and improve the quality of the service. Recordings you make in lessons and in Practice are kept until you delete them, and you can listen to them or export them at any time; recordings made during an exam or a progress check are used only to mark your pronunciation and are deleted as soon as the mark is given. We do not sell your personal data to third parties.",
    "en-US": "AngloBot uses your practice data (messages, answers, progress and voice recordings) to personalize your lessons and improve the quality of the service. Recordings you make in lessons and in Practice are kept until you delete them, and you can listen to them or export them at any time; recordings made during an exam or a progress check are used only to mark your pronunciation and are deleted as soon as the mark is given. We do not sell your personal data to third parties.",
    "pt-PT": "O AngloBot usa os teus dados de prática (mensagens, respostas, progresso e gravações de voz) para personalizar as tuas lições e melhorar o serviço. As gravações que fazes nas lições e no Practice ficam guardadas até as apagares, e podes ouvi-las ou exportá-las quando quiseres; as gravações feitas num exame ou numa avaliação de progresso servem só para avaliar a tua pronúncia e são apagadas assim que a nota é dada. Não vendemos os teus dados pessoais a terceiros.",
    "pt-BR": "O AngloBot utiliza seus dados de prática (mensagens, respostas, progresso e gravações de voz) para personalizar suas lições e melhorar a qualidade do serviço. As gravações que você faz nas lições e no Practice ficam guardadas até você apagá-las, e pode ouvi-las ou exportá-las quando quiser; as gravações feitas em um exame ou em uma avaliação de progresso servem apenas para avaliar sua pronúncia e são apagadas assim que a nota é dada. Não vendemos seus dados pessoais a terceiros.",
    es: "AngloBot utiliza tus datos de práctica (mensajes, respuestas, progreso y grabaciones de voz) para personalizar tus lecciones y mejorar la calidad del servicio. Las grabaciones que haces en las lecciones y en Practice se guardan hasta que las elimines, y puedes escucharlas o exportarlas cuando quieras; las grabaciones hechas en un examen o en una evaluación de progreso solo sirven para evaluar tu pronunciación y se eliminan en cuanto se da la nota. No vendemos tus datos personales a terceros.",
  },
  termsSection3: {
    "en-GB": "All tests must be completed honestly and without external assistance. Attempting to circumvent the exam integrity checks (fullscreen, tab switching, copy/paste blocks) may result in the attempt being invalidated.",
    "en-US": "All tests must be completed honestly and without external assistance. Attempting to circumvent the exam integrity checks (fullscreen, tab switching, copy/paste blocks) may result in the attempt being invalidated.",
    "pt-PT": "Todos os testes devem ser feitos de forma honesta e sem ajuda externa. Tentar contornar as verificações de integridade do exame (ecrã inteiro, mudança de separador, bloqueio de copiar/colar) pode resultar na anulação da tentativa.",
    "pt-BR": "Todos os testes devem ser feitos de forma honesta e sem ajuda externa. Tentar contornar as verificações de integridade do exame (tela cheia, troca de aba, bloqueio de copiar/colar) pode resultar na anulação da tentativa.",
    es: "Todas las pruebas se deben realizar honestamente y sin ayuda externa. Intentar eludir las comprobaciones de integridad del examen (pantalla completa, cambio de separador, bloqueo de copiar/colar) puede anular el intento.",
  },
  termsSection4: {
    "en-GB": "You may request deletion of your account and associated data at any time. AngloBot reserves the right to update these terms; continued use of the service after changes constitutes acceptance.",
    "en-US": "You may request deletion of your account and associated data at any time. AngloBot reserves the right to update these terms; continued use of the service after changes constitutes acceptance.",
    "pt-PT": "Podes pedir a eliminação da tua conta e dos dados associados a qualquer momento. O AngloBot pode atualizar estes termos; continuar a usar o serviço depois de uma alteração significa que a aceitas.",
    "pt-BR": "Você pode solicitar a exclusão da sua conta e dos dados associados a qualquer momento. O AngloBot reserva o direito de atualizar estes termos; o uso continuado do serviço após alterações constitui aceitação.",
    es: "Puedes solicitar la eliminación de tu cuenta y datos asociados en cualquier momento. AngloBot se reserva el derecho de actualizar estos términos; el uso continuado del servicio tras los cambios constituye aceptación.",
  },
  mustAcceptTerms: {
    "en-GB": "You must accept the Terms and Conditions to create an account",
    "en-US": "You must accept the Terms and Conditions to create an account",
    "pt-PT": "Tens de aceitar os Termos e Condições para criar uma conta",
    "pt-BR": "Você precisa aceitar os Termos e Condições para criar uma conta",
    es: "Debes aceptar los Términos y Condiciones para crear una cuenta",
  },
};
