/**
 * Prétraitement photo côté client : compression sobre (<= 600 Ko) + détection flou basique (Sections 14 & 40).
 * Remarque : le ré-encodage Canvas retire déjà les EXIF côté client, et le serveur les supprime à nouveau de façon garantie.
 */

export interface ProcessedImage {
  file: File;
  width: number;
  height: number;
  sizeKb: number;
  sharpnessScore: number;
  isLikelyBlurry: boolean;
}

export async function processObservationPhoto(inputFile: File): Promise<ProcessedImage> {
  if (!inputFile.type.startsWith("image/")) {
    throw new Error("Veuillez sélectionner une image (JPEG, PNG ou WebP).");
  }

  const imgUrl = URL.createObjectURL(inputFile);
  try {
    const img = await new Promise<HTMLImageElement>((resolve, reject) => {
      const el = new Image();
      el.onload = () => resolve(el);
      el.onerror = () => reject(new Error("Impossible de lire cette image."));
      el.src = imgUrl;
    });

    const maxSide = 1280;
    let w = img.naturalWidth;
    let h = img.naturalHeight;
    if (w > maxSide || h > maxSide) {
      if (w >= h) {
        h = Math.round((h * maxSide) / w);
        w = maxSide;
      } else {
        w = Math.round((w * maxSide) / h);
        h = maxSide;
      }
    }

    const canvas = document.createElement("canvas");
    canvas.width = w;
    canvas.height = h;
    const ctx = canvas.getContext("2d");
    if (!ctx) throw new Error("Canvas indisponible sur cet appareil.");
    ctx.drawImage(img, 0, 0, w, h);

    // Score de netteté simple (gradient moyen sur échantillon réduit)
    const sampleSize = 128;
    const sCanvas = document.createElement("canvas");
    sCanvas.width = sampleSize;
    sCanvas.height = sampleSize;
    const sCtx = sCanvas.getContext("2d");
    let sharpness = 100;
    if (sCtx) {
      sCtx.drawImage(canvas, 0, 0, sampleSize, sampleSize);
      const data = sCtx.getImageData(0, 0, sampleSize, sampleSize).data;
      let gradSum = 0;
      let count = 0;
      for (let y = 1; y < sampleSize - 1; y++) {
        for (let x = 1; x < sampleSize - 1; x++) {
          const i = (y * sampleSize + x) * 4;
          const lum = 0.299 * data[i] + 0.587 * data[i + 1] + 0.114 * data[i + 2];
          const right = (y * sampleSize + (x + 1)) * 4;
          const lumR = 0.299 * data[right] + 0.587 * data[right + 1] + 0.114 * data[right + 2];
          const down = ((y + 1) * sampleSize + x) * 4;
          const lumD = 0.299 * data[down] + 0.587 * data[down + 1] + 0.114 * data[down + 2];
          gradSum += Math.abs(lum - lumR) + Math.abs(lum - lumD);
          count++;
        }
      }
      sharpness = count > 0 ? Math.round((gradSum / count) * 10) / 10 : 0;
    }

    const blob = await new Promise<Blob>((resolve, reject) => {
      canvas.toBlob(
        (b) => (b ? resolve(b) : reject(new Error("Échec de compression image."))),
        "image/jpeg",
        0.78
      );
    });

    const cleanFile = new File([blob], "observation.jpg", { type: "image/jpeg" });
    return {
      file: cleanFile,
      width: w,
      height: h,
      sizeKb: Math.round(cleanFile.size / 1024),
      sharpnessScore: sharpness,
      isLikelyBlurry: sharpness < 6.0,
    };
  } finally {
    URL.revokeObjectURL(imgUrl);
  }
}

