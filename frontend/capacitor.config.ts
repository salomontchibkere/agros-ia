/**
 * Configuration Capacitor pour empaquetage Application Mobile Android native (.apk) — Section 31.
 * Voir docs/03_exploitation/GUIDE_BUILD_ANDROID_ET_RESEAU.md pour générer l'APK.
 */
const config = {
  appId: "td.agrosmart.ai",
  appName: "AGROSMART AI",
  webDir: "dist",
  bundledWebRuntime: false,
  server: {
    androidScheme: "https",
    cleartext: false,
  },
  android: {
    allowMixedContent: false,
  },
};

export default config;

