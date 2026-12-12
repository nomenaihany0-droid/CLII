import { useCallback, useEffect, useRef, useState } from 'react';

export interface ClipboardStatus {
  copiedKey: string | null;
  errorKey: string | null;
  errorMessage: string | null;
}

export function useClipboardCopy() {
  const [status, setStatus] = useState<ClipboardStatus>({
    copiedKey: null,
    errorKey: null,
    errorMessage: null,
  });
  const timerRef = useRef<number | null>(null);

  useEffect(() => {
    return () => {
      if (timerRef.current !== null) {
        window.clearTimeout(timerRef.current);
      }
    };
  }, []);

  const scheduleReset = useCallback(() => {
    if (timerRef.current !== null) {
      window.clearTimeout(timerRef.current);
    }
    timerRef.current = window.setTimeout(() => {
      setStatus({ copiedKey: null, errorKey: null, errorMessage: null });
      timerRef.current = null;
    }, 2400);
  }, []);

  const copyText = useCallback(
    async (key: string, text: string): Promise<boolean> => {
      if (typeof navigator !== 'undefined' && navigator.clipboard?.writeText) {
        try {
          await navigator.clipboard.writeText(text);
          setStatus({ copiedKey: key, errorKey: null, errorMessage: null });
          scheduleReset();
          return true;
        } catch {
          // Repli vers sélection manuelle si le navigateur refuse le presse-papiers
        }
      }

      setStatus({
        copiedKey: null,
        errorKey: key,
        errorMessage: 'Accès au presse-papiers bloqué par le navigateur. Sélectionnez la commande ci-dessous pour la copier.',
      });
      scheduleReset();
      return false;
    },
    [scheduleReset],
  );

  return { status, copyText };
}
