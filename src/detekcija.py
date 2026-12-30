import csv
from pathlib import Path

import cv2
import numpy as np

ROOT = Path(__file__).resolve().parents[1]
KOLONE = ("centroid_x", "centroid_y", "area_px", "major_axis_px",
          "minor_axis_px", "orientation_deg")
MIN_POVRSINA = 100
MIN_ZA_PODJELU = 1500
MAX_RUPA = 400
FAKTOR_JEZGRA = 1.6
UDIO_KONTRASTA = 0.17


def napravi_masku(slika):
    # OpenCV čuva kanale redom B, G, R
    crveni = slika[:, :, 2]
    glatka = cv2.GaussianBlur(crveni, (5, 5), 0)

    # globalni prag uklanja tamnu pozadinu
    _, globalna = cv2.threshold(glatka, 0, 255, cv2.THRESH_BINARY + cv2.THRESH_OTSU)

    # lokalni prag izdvaja tamnije granice između susjednih čestica
    svijetlo = cv2.mean(glatka, globalna)[0]
    tamno = cv2.mean(glatka, 255 - globalna)[0]
    pomak = round(UDIO_KONTRASTA * (svijetlo - tamno))
    lokalna = cv2.adaptiveThreshold(glatka, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                    cv2.THRESH_BINARY, 31, pomak)
    maska = cv2.bitwise_and(globalna, lokalna)
    jezgro = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (7, 7))
    maska = cv2.morphologyEx(maska, cv2.MORPH_OPEN, jezgro)
    malo = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (3, 3))
    maska = cv2.morphologyEx(maska, cv2.MORPH_CLOSE, malo)

    # male tamne regione unutar čestica popunjavamo prije podjele
    _, oznake, podaci, _ = cv2.connectedComponentsWithStats(255 - maska)
    povrsine = podaci[:, cv2.CC_STAT_AREA]
    maska[povrsine[oznake] < MAX_RUPA] = 255
    return maska


def razdvoji(dio):
    # crni rub obezbjeđuje pozadinu i za čestice uz ivicu isječka
    dio = np.pad(dio, 1)
    udaljenost = cv2.distanceTransform(dio, cv2.DIST_L2, 5)
    jezgra = np.zeros_like(dio)

    # tražimo unutrašnjost krupnijih, pa sitnijih čestica
    for prag in (55, 38, 26, 18, 12, 8, 5):
        if prag > udaljenost.max():
            continue
        unutra = (udaljenost >= prag).astype(np.uint8)
        broj, oznake = cv2.connectedComponents(unutra)

        # region mora imati dovoljno duboku tačku i ne smije već sadržati jezgro
        izbor = np.zeros(broj, dtype=np.uint8)
        izbor[oznake[udaljenost >= prag * FAKTOR_JEZGRA]] = 1
        izbor[oznake[jezgra > 0]] = 0
        izbor[0] = 0
        jezgra |= izbor[oznake]

    broj, markeri = cv2.connectedComponents(jezgra)
    if broj >= 3:  # pozadina i najmanje dva jezgra
        # logaritam naglašava promjene blizu ivice
        reljef = np.clip(40 * np.log1p(udaljenost), 0, 255).astype(np.uint8)
        slika = cv2.cvtColor(reljef, cv2.COLOR_GRAY2BGR)
        granice = cv2.watershed(slika, markeri)
        dio[granice == -1] = 0

    return dio[1:-1, 1:-1]


def razdvoji_velike(maska):
    broj, oznake, podaci, _ = cv2.connectedComponentsWithStats(maska, connectivity=8)
    for i in range(1, broj):
        x, y, w, h, povrsina = podaci[i]
        if povrsina < MIN_ZA_PODJELU:
            continue
        pripada = oznake[y:y+h, x:x+w] == i
        rezultat = razdvoji(pripada.astype(np.uint8) * 255)
        isjecak = maska[y:y+h, x:x+w]
        isjecak[pripada] = rezultat[pripada]
    return maska


def izmjeri(maska):
    broj, oznake, podaci, _ = cv2.connectedComponentsWithStats(maska, connectivity=4)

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

    maska = razdvoji_velike(napravi_masku(slika))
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
