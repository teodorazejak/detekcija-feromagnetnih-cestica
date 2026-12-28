import csv
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
KOLONE = ("centroid_x", "centroid_y", "area_px", "major_axis_px",
          "minor_axis_px", "orientation_deg")
MIN_POVRSINA = 100


def napravi_masku(slika):
    # OpenCV čuva kanale redom B, G, R
    crveni = slika[:, :, 2]
    glatka = cv2.GaussianBlur(crveni, (5, 5), 0)

    # globalni prag uklanja tamnu pozadinu
    _, globalna = cv2.threshold(glatka, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # lokalni prag izdvaja tamnije granice između susjednih čestica
    lokalna = cv2.adaptiveThreshold(glatka, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                    cv2.THRESH_BINARY, 31, 20)
    maska = cv2.bitwise_and(globalna, lokalna)
    jezgro = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    return cv2.morphologyEx(maska, cv2.MORPH_OPEN, jezgro)


def izmjeri(maska):
    broj, oznake, podaci, _ = cv2.connectedComponentsWithStats(maska, connectivity=8)

    # oznaka 0 pripada pozadini
    for i in range(1, broj):
        x, y, w, h, povrsina = podaci[i]
        if povrsina < MIN_POVRSINA:
            continue

        # posmatramo samo piksele ove komponente u njenom isječku
        dio = oznake[y:y+h, x:x+w]
        tacke = cv2.findNonZero((dio == i).astype(np.uint8))
        (cx, cy), (a, b), ugao = cv2.minAreaRect(tacke)
        if a < b:
            a, b = b, a
            ugao += 90

        # centar okvira vraćamo u koordinatni sistem cijele slike
        yield (round(float(cx) + int(x), 2), round(float(cy) + int(y), 2),
               int(povrsina), round(a, 2), round(b, 2), round(ugao, 2) % 180)


def obradi(putanja):
    slika = cv2.imread(str(putanja))
    if slika is None:
        raise ValueError(f"Ne mogu da učitam {putanja}")

    maska = napravi_masku(slika)
    redovi = list(izmjeri(maska))
    izlaz = ROOT / "predictions" / (putanja.stem + ".csv")
    with izlaz.open("w", newline="", encoding="utf-8") as fajl:
        pisac = csv.writer(fajl)
        pisac.writerow(KOLONE)
        pisac.writerows(redovi)

    for cx, cy, _, a, b, ugao in redovi:
        okvir = cv2.boxPoints(((cx, cy), (a, b), ugao))
        cv2.polylines(slika, [np.rint(okvir).astype(np.int32)], True, (0, 255, 0), 2)

    for naziv, prikaz in [("maska", maska), ("okviri", slika)]:
        put = ROOT / "pregled" / f"{putanja.stem}_{naziv}.png"
        if not cv2.imwrite(str(put), prikaz):
            raise OSError(f"Ne mogu da sačuvam {put}")
    print(f"{putanja.name}  {len(redovi)} čestica")


def main():
    slike = sorted((ROOT / "images").glob("*.jpg"))
    if not slike:
        raise FileNotFoundError("U folderu images nema JPG slika.")
    (ROOT / "predictions").mkdir(exist_ok=True)
    (ROOT / "pregled").mkdir(exist_ok=True)
    for putanja in slike:
        obradi(putanja)


if __name__ == "__main__":
    main()
