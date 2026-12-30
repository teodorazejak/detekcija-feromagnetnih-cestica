# Detekcija feromagnetnih čestica

Program obrađuje mikroskopske slike iz direktorijuma `images` i za svaku sliku upisuje mjerenja u odgovarajući CSV fajl u direktorijumu `predictions`. Binarne maske i slike sa ucrtanim okvirima čuvaju se u direktorijumu `pregled`.

## Pokretanje

Testirano sa Python 3.12. Komande se pokreću iz korijenskog direktorijuma projekta.

```bash
python -m pip install -r requirements.txt
python src/detekcija.py
```

## Postupak

Crveni kanal se filtrira Gausovim filterom 5 × 5. Za izdvajanje čestica koriste se Otsuova metoda i adaptivna binarizacija. Za lokalni prag se od Gausovog prosjeka u okolini 31 × 31 oduzima 17% razlike srednjih intenziteta svijetle i tamne klase, zaokruženo na cijeli broj. Zadržavaju se pikseli koji zadovoljavaju oba praga. Morfološko otvaranje eliptičnim jezgrom 7 × 7 uklanja sitne smetnje i prekida tanke veze između čestica.

Morfološko zatvaranje jezgrom 3 × 3 i popunjavanje tamnih regiona manjih od 400 piksela smanjuju broj rupa unutar čestica. Za komponente površine najmanje 1500 piksela računa se udaljenost od pozadine. Na više pragova udaljenosti izdvajaju se unutrašnji regioni kao markeri. Kada postoje barem dva markera, algoritam watershed određuje granice između njih na logaritamski skaliranoj mapi udaljenosti. Nakon razdvajanja koristi se povezanost sa četiri susjeda kako se dijagonalno susjedne čestice ne bi ponovo spojile.

Za svaku povezanu komponentu površine najmanje 100 piksela računa se najmanji rotirani pravougaonik koji je obuhvata. U CSV se upisuju centar pravougaonika, broj piksela komponente, dužine duže i kraće stranice i ugao duže stranice u opsegu [0, 180).

## Evaluacija

Za provjeru je potreban direktorijum `gt` sa referentnim CSV fajlovima iz materijala za domaći. Smješta se uz `grade.py` i koristi samo za ocjenjivanje.

```bash
python grade.py gt predictions
```

Rezultat na slikama V1–V6 iznosi `mean_f1 = 0.6736`.
