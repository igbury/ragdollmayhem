# Arena 3.0: testy przed wypuszczeniem

Stan na 5.12.2026. Opis mapy: `docs/mapa-arena-v3.md`. Metoda pomiarów FPS jak w `docs/raport-fps-2026-12-01.md` (stamtąd też liczby starej mapy do porównania).

## Zanim cokolwiek da się przetestować poza Studio

Nowa Arena jest tylko na gałęzi `arena-rebuild`, niezacommitowana. Wspólny place (Ragdoll Clash) nie ma ani jej kodu, ani modeli, więc publikacja w tym stanie niczego z niej nie wypuszcza.

1. Zacommitować gałąź i wmergować ją do `main`.
2. Rojo do wspólnego place (najpierw sprawdzić, czy w place nie ma niewypchniętych skryptów kolegi).
3. We wspólnym place: File > Import 3D `assets/arena2/Arena2Kit.glb`, twórca **grupa** 1109456163, potem `assets/arena2/install.luau` w trybie Edit. Zapisać i opublikować.
4. Poza Studio nowy kod (`src/`) dostaje **tylko konto nxmv3** (`TESTER` w `src/WhichBuild.luau`). Testy na telefonie robi więc nxmv3, chyba że zmienimy `TESTER`.

## Co już sprawdzone (Studio, lokalny plik)

- Przejazdy, rampy, skok nad basenami, prasa, agregat, baseny, ring, samouczek, 3 bossów, helikopter z lądowiska.
- 10 katastrof bez błędów. Serwer: średnia klatka 16–17 ms, najgorsza 116 ms (bez dummies poza areną, jeden gracz).
- 25 wybuchów + reset: wszystko wraca.
- Prawdziwe siatki (181) wczytują się w grze.
- Streaming jak we wspólnym place (min 64, cel 320): po teleportach w skrajne rogi nikt nie spada pod mapę. Góry (68 szczytów) są zawsze, bo są `Persistent`.
- Tryb wydajności na poziomie 3 chowa 4,7 tys. drobiazgów nowej mapy.

## Testy wydajności

### 1. Telefon (najważniejsze, nikt jeszcze nie sprawdził)

Słaby Android i iPhone, konto nxmv3, grafika automatyczna, tryb wydajności AUTO.

| Scenariusz | Co mierzyć |
| --- | --- |
| Wejście na Arenę z menu | czas od PLAY do grywalnej mapy, czy coś „doskakuje” |
| 2 min chodzenia po placu i parku | FPS, poziom trybu wydajności (Toolbox, SETTINGS) |
| Lot helikopterem nad całą mapą | FPS; to najgorszy widok (z góry do 1,08 mln trójkątów i 723 wywołań rysowania) |
| Downtown i krater | FPS, dziury w podłodze przy wjeździe |
| Tornado i Tsunami z 30 dummies | FPS, zacięcia, czy telefon nie wyrzuca z gry |
| 10 minut gry | pamięć klienta (konsola deweloperska, „Memory”), czy telefon się grzeje |

Progi (propozycja): 30+ FPS na słabym telefonie przy zwykłej grze, pamięć klienta poniżej ok. 1 GB, zero wyrzuceń z gry.

### 2. Komputer (Studio na pierwszym planie, w tle Studio trzyma 15 FPS)

Te same 24 scenariusze co w raporcie z 1.12, na nowej mapie, z porównaniem: FPS, 1% low, czas CPU i GPU renderu, krok fizyki. Cel: 60 FPS w zwykłej grze, czas CPU renderu poniżej 8 ms.

Koszt rysowania, nowa / stara mapa (pełna grafika, godz. 13, te same kamery):

| Kamera | Wywołania rysowania | Trójkąty (tys.) |
| --- | --- | --- |
| plac, średnio z 4 stron | 301 / 188 | 314 / 314 |
| z góry, SE | 723 / 251 (430 na poziomie 3) | 1083 / 514 (848 na poziomie 3) |
| z góry, SW | 667 / 384 | 1049 / 786 |

### 3. Serwer

Katastrofy z 30 dummies jak w raporcie: częstotliwość Heartbeat, prędkość symulacji (cel 1,00x), krok fizyki, kontakty.

Uwaga na **Tsunami**: w jednym przebiegu rozbiło 24 887 cegieł, kilka razy więcej niż inne katastrofy. Już na starej mapie było najgorsze (0,77–0,85x).

### 4. Wielu graczy

Studio, Test > Clients and Servers, 4–8 graczy: czas wejścia, ruch sieciowy (KB/s) przy katastrofie i resecie mapy (R), czy u drugiego gracza mapa się odbudowuje.

### 5. Streaming

Na urządzeniu, przejazd całej pętli autem na pełnej prędkości i lot helikopterem:
- czy nie ma dziur w ziemi i nikt nie spada,
- co znika w oddali.

Z piasku na zachodzie z downtown wczytuje się tylko 141 z 1118 części, więc skyline z daleka jest niepełny. Jeśli to razi, rozwiązaniem jest `LevelOfDetail = StreamingMesh` na wieżowcach i hangarze (uproszczona bryła z daleka).

## Inne testy, jeszcze niezrobione

- Odrzutowiec, UFO i helikopter szturmowy: start z lądowiska i z placu bazy (w lokalnym pliku nie ma ich modeli).
- Buty rakietowe w ściany nowych budynków, taran pojazdami (Tank, MegaDozer) w nowe strefy.
- Każdy pojazd na obu zjazdach z downtown i rampie do krateru (Scooter, Bike, Tank).
- Normalny gracz, nie admin, na publicznym buildzie: czy siatki należące do grupy wczytują się wszystkim.
- `Lighting.Technology`: teraz Voxel. Przejście na Future albo ShadowMap (jak w specyfikacji) dopiero po teście na telefonie, bo cienie z mapy kosztują najwięcej na słabym sprzęcie. To zmienia też publiczną wersję.

## Gdyby zabrakło wydajności (od najtańszego)

1. Tryb wydajności: obniżyć progi chowania drobiazgów na tej mapie (`client/PerfMode`).
2. Czarne kontury na kępach jodeł i panelach murów: to połowa ich trójkątów (ok. 50 tys. na mapie). Zdjąć je z rzeczy w tle.
3. `CastShadow = false` na górach i lesie za krawędzią mapy (ważne, jeśli przejdziemy na cienie Future/ShadowMap).
4. `LevelOfDetail = StreamingMesh` na wieżowcach i hangarze.
5. Mniej rzędów gór i jodeł za krawędzią (teraz 8 rzędów szczytów i gęsty las).
