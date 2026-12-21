import { getCurrentScope, onScopeDispose, ref } from "vue";

import { useNotify } from "./useNotify";

export function useClipboard() {
  const copied = ref(false);
  const { toast } = useNotify();
  let resetTimer: ReturnType<typeof setTimeout> | null = null;

  function clearResetTimer(): void {
    if (resetTimer !== null) {
      clearTimeout(resetTimer);
      resetTimer = null;
    }
  }

  if (getCurrentScope()) {
    onScopeDispose(clearResetTimer);
  }

  async function copy(text: string): Promise<void> {
    try {
      await navigator.clipboard.writeText(text);
      copied.value = true;
      toast("Copied to clipboard", "success");
      clearResetTimer();
      resetTimer = setTimeout(() => {
        copied.value = false;
        resetTimer = null;
      }, 2000);
    } catch {
      toast("Failed to copy", "error");
    }
  }

  return { copied, copy };
}
