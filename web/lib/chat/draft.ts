const KEY = "draft";

export function readDraft(): string {
  return sessionStorage.getItem(KEY) ?? "";
}

export function keepDraft(draft: string): void {
  if (draft) sessionStorage.setItem(KEY, draft);
  else deleteDraft();
}

export function deleteDraft(): void {
  sessionStorage.removeItem(KEY);
}
