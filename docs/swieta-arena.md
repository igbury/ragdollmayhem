# Arena: wersja świąteczna (wersja deweloperska)

Stan na 5.12.2026. Wersja świąteczna działa tylko w `src/`, czyli w Studio i dla nxmv3. Do publicznej wersji trafi dopiero po `promote.py`.

## Co jest

- `server/Christmas.luau`: trawa we wszystkich dzielnicach zamienia się w śnieg (biel i dwa odcienie, materiał Snow), także po resecie mapy.
- Śnieg na wszystkim, co stoi: dachy (także wieżowców), mury, żywopłoty, płoty, korony drzew, piętra jodeł. Działa to tak:
  - każda część, której góra jest pod gołym niebem, dostaje białą kopię, trochę mniejszą i podniesioną, przyspawaną do niej, więc pęka i spada razem z nią;
  - na jodłach małe podniesienie bieli całą górną stronę każdego piętra;
  - kopia czarnego konturu z kitu zostaje czarna, więc śnieg też ma kontur.

  Bez śniegu zostają:
  - drogi i posadzki na poziomach mapy,
  - szkło, neon,
  - góry, wulkan i lawa, baseny,
  - ring, lądowisko, fontanna.

  To ok. 10,6 tys. dodatkowych części w całym place (6,4 tys. na Arenie): **sprawdzić FPS na telefonie**. Tryb wydajności chowa je z daleka razem z resztą mapy.
- Zimowe światło: `Lighting.XmasGrade`, lekko chłodniejszy odcień. Modele z `ReplicatedStorage.XmasKit` stawia tylko tam, gdzie ziemia jest płaska, nic nie stoi i nie jest wyżej niż 37 (wyżej są tylko dachy):
  - choinka na środku placu (z niewidzialnym pniem do zderzeń) i 3 prezenty pod nią. Choinka nie rzuca cienia, a u jej dołu świeci ciepłe światło. Stoi na starym miejscu odrodzenia (0, 5, 0), więc gracze Areny pojawiają się 24 studów od niej po stronie +X, przodem do niej (`Christmas.spawn`, ustawiane w `init.server.luau`; klient po menu i tak obraca gracza w stronę -X). Choinka stoi też w środku klatki samouczka, więc nowy gracz staje w jej rogu (15, 15), a manekin w sąsiednim (-15, 15) i nie odchodzi dalej niż 4 study (`Christmas.tutorial` → `Tutorial.spot`);
  - sanie z czterema reniferami na polanie przy lesie na zachodzie (-166, -22), renifery ciągną w stronę placu; miejsce musi być całe płaskim śniegiem (`snowFlat`), bo na skrzyniach przy placu sanie wisiały w powietrzu;
  - drogowskazy (`Map.Roads.Sign*`) nie dostają kopii śniegu na tablice (dublowała napisy), tylko kupkę śniegu na szczycie słupka; laski cukrowe nie stoją w rogach drogi, gdzie są drogowskazy, ani na dachu bloku;
  - 4 łuki MERRY XMAS nad pętlą, po jednym na stronę, na osi drogi (±104);
  - wielkie bombki i laski cukrowe wokół placu, za latarniami;
  - bałwany i zaspy rozrzucone losowo po śniegu (stałe ziarno, więc zawsze te same miejsca).
- Światełka: 512 neonowych żarówek:
  - girlanda między 8 latarniami placu,
  - linie od latarni do szczytu choinki,
  - spirala na choince,
  - spirale na 8 latarniach przy pętli,
  - ciepłe światło w gwieździe choinki.
- `client/Snow.luau`: pada śnieg wokół kamery, a żarówki (tag `XmasBulb`) migają w czterech kolorach. Oba efekty wyłączają się od poziomu 2 trybu wydajności.
- Wyłączanie: atrybut Workspace `Christmas = false` w place albo `ON = false` w `server/Christmas.luau`.

## Modele (Blender przez MCP)

- `assets/xmas/build.py`, 9 modeli, narzędzia z `assets/arena2/build.py`, ten sam styl z czarnymi konturami:
  - X_Tree (choinka z bombkami i gwiazdą), X_Gifts, X_Snowman, X_CandyCane,
  - X_Sleigh, X_Reindeer,
  - X_Arch (łuk z napisem i żarówkami),
  - X_Baubles (wielkie bombki),
  - X_SnowPile.
- `assets/xmas/export.py`: `XmasKit.glb` (59 siatek, 16,3 tys. trójkątów), `manifest.json`, `install.luau`, `xmas.blend`.

## Wdrożenie do place (kit zrobiony 5.12.2026: zaimportowany jako grupa, 59 z 59 siatek w `ReplicatedStorage.XmasKit` w Ragdoll Clash; kod wszedł przez Rojo z gałęzi xmas-arena)

1. File > Import 3D `assets/xmas/XmasKit.glb`, z ustawieniami jak przy Arena2Kit: twórca **grupa** 1109456163, No Rig, Studs, Merge Meshes wyłączone, Anchored i Insert Using Scene Position włączone.
2. `assets/xmas/install.luau` w trybie Edit (znajdzie model o nazwie `XmasKit`, `Xmas` albo `Scene`). Zapisać.
3. Bez kitu jest tylko śnieg; serwer pisze wtedy ostrzeżenie `[Christmas]`.

## Sprawdzone (lokalny plik, Studio, klocki zastępcze zamiast siatek)

- Śnieg: 499 części trawy, żadnej zielonej nie zostało.
- Stoi wszystko:
  - choinka (0, 0) i 3 prezenty,
  - sanie z 4 reniferami,
  - 4 łuki,
  - 3 zestawy bombek,
  - 8 lasek,
  - 11 bałwanów,
  - 15 zasp,
  - 512 żarówek.
- Na zrzucie z placu widać śnieg, girlandy i linie do choinki.

## Zrzuty

`assets/xmas/zrzuty/`: cała mapa, park, domy, downtown (Studio, lokalny plik, 5.12.2026; bez siatek XmasKit).

- Ragdoll Clash, Play w Studio, prawdziwe siatki: stanęło wszystko jak wyżej. Zrzut `assets/xmas/zrzuty/5-plac-z-modelami.jpg`.

## Niesprawdzone

- Telefon i FPS. Na telefonie warto sprawdzić 512 żarówek i padający śnieg.
- Girlanda placu wisi nisko, bo latarnie są niskie.

## Śnieg: materiał i sople (5.12.2026)

- Czapki śniegu mają materiał Snow (wcześniej gładki plastik), więc mają fakturę jak ośnieżona ziemia.
- Własna tekstura śniegu: `assets/xmas/snow_texture.py` robi `assets/xmas/snow/{color,normal,roughness}.png` (1024 px, kafelkowe: miękkie wypukłości, chłodne zagłębienia, drobne iskry), wysłane do grupy 5.12.2026 (101115035574762, 115784111421309, 123605867910764). Z nich jest MaterialVariant `MaterialService.XmasSnow` (w `default.project.json`; skrypt w grze nie może go utworzyć, więc jest w place). Nosi go tylko to, co zmienia `Christmas`: czapki i ośnieżona trawa. Reszta gry, w tym publiczna wersja, ma zwykły Snow Robloxa. Bez wariantu w place moduł zostaje przy zwykłym Snow.
- Sople pod okapami: na górnych krawędziach płaskich dachów budynków (wyżej niż 9, szerokość od 4), tylko tam, gdzie obok nie ma ściany, a pod spodem jest spadek. Lodowe patyczki 0,32 × 0,6–3,4, przyspawane do dachu. Najwyżej 1600 na mapie i 60 na budynek.
