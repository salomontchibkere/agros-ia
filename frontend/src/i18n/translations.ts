/**
 * Traductions FR (simple) et AR (RTL préparatoire — à faire relire par un locuteur agronome avant pilote, Section 41).
 */

export type AppLang = "fr" | "ar";

export const translations: Record<
  AppLang,
  {
    dir: "ltr" | "rtl";
    countryBadge: string;
    safetyBanner: string;
    arNotice?: string;
    online: string;
    offlineShort: string;
    offlineLong: string;
    tabs: {
      dashboard: string;
      farms: string;
      rain_prev: string;
      soil_water: string;
      atlas: string;
      observations: string;
      knowledge: string;
      map_visits: string;
      weather: string;
      sync: string;
      governance: string;
    };
  }
> = {
  fr: {
    dir: "ltr",
    countryBadge: "Tchad (TD) • UTC+1",
    safetyBanner:
      "Prudence agronomique : cette application aide à observer, mesurer la pluie et prévenir. Elle ne remplace pas un agronome et ne prescrit aucun pesticide.",
    online: "En ligne",
    offlineShort: "Hors ligne",
    offlineLong: "Hors ligne — vos saisies sont enregistrées sur ce téléphone",
    tabs: {
      dashboard: "Accueil & Alertes",
      farms: "Parcelles & Carnet",
      rain_prev: "Pluviométrie & Prévention",
      soil_water: "Sols & Irrigation",
      atlas: "Atlas Visuel (Sain vs Malade)",
      observations: "Observations & Télé-conseil",
      knowledge: "Bibliothèque Validée",
      map_visits: "Carte Privée & Visites",
      weather: "Météo Sourcée",
      sync: "Sync Hors Ligne",
      governance: "Profil, Expert & Audit",
    },
  },
  ar: {
    dir: "rtl",
    countryBadge: "تشاد (TD) • UTC+1",
    safetyBanner:
      "تنبيه زراعي: هذا التطبيق يساعد في الملاحظة وقياس الأمطار والوقاية، ولا يغني عن المهندس الزراعي ولا يصف مبيدات تلقائياً.",
    arNotice: "نسخة عربية تجريبية للواجهة — تتطلب مراجعة لغوية وزراعية محلية قبل الإطلاق الميداني.",
    online: "متصل",
    offlineShort: "دون اتصال",
    offlineLong: "وضع دون اتصال — يتم حفظ بياناتك محلياً على الهاتف",
    tabs: {
      dashboard: "الرئيسية والتنبيهات",
      farms: "الحقول والسجل",
      rain_prev: "الأمطار والوقاية",
      soil_water: "التربة والري",
      atlas: "الأطلس المصور (سليم / مريض)",
      observations: "الملاحظات والاستشارة",
      knowledge: "المكتبة الزراعية",
      map_visits: "الخريطة والزيارات",
      weather: "الطقس الموثق",
      sync: "المزامنة",
      governance: "الحساب والخبير",
    },
  },
};

