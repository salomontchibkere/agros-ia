/**
 * Utilitaires d'accessibilité vocale (Lecture audio Web Speech API) pour les producteurs sur le terrain (Section 41).
 */

export function canSpeak(): boolean {
  return typeof window !== "undefined" && "speechSynthesis" in window;
}

export function speakText(text: string, lang: "fr" | "ar" = "fr"): void {
  if (!canSpeak()) return;
  window.speechSynthesis.cancel();
  const utter = new SpeechSynthesisUtterance(text);
  utter.lang = lang === "ar" ? "ar-SA" : "fr-FR";
  utter.rate = 0.95;
  window.speechSynthesis.speak(utter);
}

export function stopSpeaking(): void {
  if (!canSpeak()) return;
  window.speechSynthesis.cancel();
}

