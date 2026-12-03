/**
 * src/hooks/dashboard/profile/settings/useDataExport.ts
 *
 * Secção "Exportar dados" das definições do perfil: descarrega o ficheiro
 * de `GET /api/auth/export-data/`. O pedido precisa de autenticação, por
 * isso o ficheiro é descarregado como blob e guardado através de um link
 * temporário.
 *
 * Com `withRecordings`, o servidor devolve um ZIP com o JSON e o áudio das
 * gravações do aluno; sem ele, só o JSON. São dois pedidos separados porque o
 * áudio pode ser centenas de MB, e quem só quer ver o que a app sabe de si não
 * tem de esperar por ele.
 *
 * O endpoint tem limite próprio de três por hora (ExportDataThrottle), e um
 * 429 tem mensagem própria: dizer "erro de rede" a quem acabou de descarregar
 * o ficheiro põe a pessoa a tentar outra vez sem saber que só tem de esperar.
 */
import { useState, useCallback } from "react";
import { useAuthFetch } from "../../../auth/useAuthFetch";
import { useTranslation } from "../../../i18n/useTranslation";

/** Nome do ficheiro guardado no computador do utilizador, por formato. */
const EXPORT_FILE_NAME = {
  json: "anglobot_data_export.json",
  zip: "anglobot_data_export.zip",
} as const;

/** O que o hook devolve à secção das definições. */
export interface UseDataExportReturn {
  /** O pedido está a decorrer. */
  isExportingData: boolean;
  /** Mensagem de erro traduzida; null quando não houve erro. */
  exportDataError: string | null;
  /**
   * Pede o ficheiro e desencadeia a descarga. Com `withRecordings`, vem um ZIP
   * com o áudio das gravações lá dentro.
   */
  handleExportData: (withRecordings?: boolean) => Promise<void>;
}

/**
 * Traz o ficheiro como blob, cria um endereço temporário para ele, acrescenta
 * uma âncora escondida ao documento, carrega nela e desfaz tudo a seguir. Uma
 * resposta com erro e uma falha de rede dão a mesma mensagem.
 */
export function useDataExport(): UseDataExportReturn {
  const authFetch = useAuthFetch();

  const { t } = useTranslation();

  const [isExportingData, setIsExportingData] = useState(false);
  const [exportDataError, setExportDataError] = useState<string | null>(null);

  const handleExportData = useCallback(async (withRecordings = false) => {
    setExportDataError(null);
    setIsExportingData(true);
    try {
      const res = await authFetch(
        `/api/auth/export-data/${withRecordings ? "?recordings=1" : ""}`,
      );
      if (!res.ok) {
        setExportDataError(t(res.status === 429 ? "tooManyAttempts" : "networkError"));
        return;
      }
      const blob = await res.blob();
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = EXPORT_FILE_NAME[withRecordings ? "zip" : "json"];
      document.body.appendChild(a);
      a.click();
      a.remove();
      window.URL.revokeObjectURL(url);
    } catch {
      setExportDataError(t("networkError"));
    } finally {
      setIsExportingData(false);
    }
  }, [t, authFetch]);

  return { isExportingData, exportDataError, handleExportData };
}
