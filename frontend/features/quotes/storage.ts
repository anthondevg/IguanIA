import { draftSchema, type Draft } from "./models";
import { emptyDraft } from "./draft";

const storageKey = "iggy-draft";

export function loadDraft(): Draft {
  try {
    const result = draftSchema.safeParse(
      JSON.parse(localStorage.getItem(storageKey) ?? "null"),
    );
    if (result.success) return result.data;
  } catch {
    // El navegador puede bloquear el almacenamiento o contener JSON dañado.
  }
  return emptyDraft;
}
export function saveDraft(draft: Draft): boolean {
  try {
    localStorage.setItem(storageKey, JSON.stringify(draft));
    return true;
  } catch {
    return false;
  }
}
