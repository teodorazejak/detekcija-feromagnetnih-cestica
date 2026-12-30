# Detekcija feromagnetnih čestica

Domaći zadatak iz predmeta **Programski jezici**

**Ime i prezime:** Teodora Zejak  
**Indeks:** 18/24 C

Program pomoću OpenCV-a pronalazi feromagnetne čestice na mikroskopskim slikama i mjeri njihovu površinu, dimenzije i orijentaciju. Za svaku sliku iz direktorijuma `images` pravi po jedan CSV fajl u direktorijumu `predictions`. Svaki red nakon zaglavlja odgovara jednoj detektovanoj čestici.

## Pokretanje

Potrebni su Python, NumPy i OpenCV. Iz glavnog direktorijuma projekta pokrenuti sljedeće komande za instalaciju biblioteka i obradu svih šest slika.

```bash
python -m pip install -r requirements.txt
python src/detekcija.py
```

## Postupak obrade

1. **Izdvajanje crvenog kanala.** Čestice su uglavnom crvenkaste ili svijetle, pa se na crvenom kanalu dobro razlikuju od tamne pozadine. Gausov filter veličine 5 × 5 ublažava šum.
2. **Binarizacija.** Otsuova metoda određuje prag za cijelu sliku. Za lokalni prag se od Gausovog ponderisanog prosjeka u okolini 31 × 31 oduzima 17% razlike između srednjih intenziteta svijetlih i tamnih piksela. Tako se lokalni prag prilagođava kontrastu slike. U maski ostaju pikseli koji prelaze oba praga.
3. **Obrada maske.** Morfološko otvaranje jezgrom 7 × 7 uklanja sitne smetnje i prekida tanke veze između čestica. Zatvaranje jezgrom 3 × 3 smanjuje sitne prekide. Zatim se popunjavaju tamni regioni manji od 400 piksela.
4. **Razdvajanje spojenih čestica.** Za svaku povezanu komponentu od najmanje 1500 piksela računa se udaljenost svakog piksela od najbliže pozadine. Na osnovu više pragova udaljenosti izdvajaju se jezgra mogućih čestica. Ako postoje barem dva jezgra, ona služe kao markeri algoritmu `watershed`, koji određuje granice između čestica.
5. **Mjerenje.** Nakon razdvajanja koriste se četiri susjeda kako bi čestice koje se dodiruju samo dijagonalno ostale odvojene. Za svaku komponentu od najmanje 100 piksela funkcija `minAreaRect` određuje najmanji rotirani pravougaonik koji je obuhvata.

U CSV fajl se upisuju koordinate centra pravougaonika, površina čestice izražena brojem piksela, dužine duže i kraće stranice pravougaonika i ugao duže stranice u stepenima u opsegu [0, 180).

## Provjera rezultata

Direktorijum `gt` sa referentnim CSV fajlovima iz materijala za domaći zadatak treba smjestiti uz `grade.py`. Referentni podaci koriste se samo za ocjenjivanje.

```bash
python grade.py gt predictions
```

| Slika | Detektovano čestica | Referentni broj čestica | mean_f1 |
|:------|--------------------:|------------------------:|--------:|
| V1 | 716 | 737 | 0.7074 |
| V2 | 961 | 913 | 0.7506 |
| V3 | 490 | 463 | 0.4749 |
| V4 | 841 | 858 | 0.7436 |
| V5 | 466 | 399 | 0.5880 |
| V6 | 602 | 558 | 0.7769 |

Ukupni rezultat je **mean_f1 = 0.6736**. Svaka od šest slika ima jednak udio u konačnom prosjeku.
