# Mapa Arena 3.0: cztery poziomy zamiast płaskiej płyty

Stan na 5.12.2026. Gałąź `arena-rebuild`, tylko dev build (`src/`). Poprzednia wersja: `docs/mapa-arena-v2.md` (jej układ i legowiska bossów już nie obowiązują, opis ArenaKit i bossów tak).

Zdjęcia: przed `assets/arena/przed-restauracja/`, po `assets/arena/po-restauracja/`.

![Z góry](../assets/arena/po-restauracja/1-z-gory.jpg)

## Poziomy

x rośnie na wschód, **-z to północ**. Mapa to kwadrat -256..256 i wysunięty na zachód pas hazardu (x -432..-256, z -80..80).

| Wysokość | Co |
| --- | --- |
| -10 | krater bossów (północ), dno jeziora |
| 0 | hub, pętla drogowa, las, baza przemysłowa, tor skoku |
| +5 i +10 | taras farmy i jego dwa wzgórza |
| +15 | płaskowyż downtown na murach oporowych |
| +35 i wyżej | góry i krater wulkanu |

## Strefy (`Workspace.Map.*`)

| Folder | Gdzie (x, z) | Co stoi |
| --- | --- | --- |
| `CentralHub` | ±96 | ośmiokątny plac, prasa (-60, 0), ring (60, 0), park z fontanną (SW), miasteczko (NE), agregat mrożący (-64, -58), budowa (SE) |
| `Roads` | pierścień 96..112 | zamknięta pętla, 6 drogowskazów, latarnie |
| `Downtown` | SE | wieżowce w L przy krawędzi, lądowisko (166, 73), dachy do biegania, fontanna; dwa zjazdy na pętlę |
| `Industrial` | NE | hangar (184, -203), suwnica, kontenery, palety, ciężarówki |
| `BossArena` | x -256..96, z -256..-128 | wulkan (-196, -196), meteor (0, -214), lawowe szczeliny, dwie ruiny, głowa Talosa |
| `Farm` | SW | stodoła, pole, wiatrak, chaty, byk z małym lądowiskiem, labirynt, jezioro |
| `HazardZone` | pas na zachodzie | rampa, trzy baseny na wspólnej kratownicy, piasek z rzeczami do rozbicia |
| `Terrain` | wszędzie | płyty podłogi, skarpy, mury, góry, las |

W `Map` leży też Times Square, osobna mapa. Jej nie ruszałem.

Legowiska bossów stawia `Monsters` w `workspace.MythYard` (klient szuka tej nazwy): Cyklop (-94, -180) i Talos (54, -180) w kraterze, Minotaur (-51, 170) przy labiryncie.

## Kod

- `ArenaGround`: wysokości, płyty, skarpy, mury, góry, las, wulkan. `height(x, z)` mówi, jak wysoko jest grunt; `way(at, goal)` podaje rampę, którą trzeba przejść na inny poziom (używają jej bossowie).
- `ArenaWorld`: co stoi w każdej strefie. `ArenaFarm`: farma. `MilitaryBase`: baza.
- `Arena2Solids`, `Arena2Voxels`: wygenerowane z Blendera (kolizje i kostki do rozpadu). Nie edytować ręcznie.
- `client/LaunchRamp`: rampa rozpędza pojazd do 120 studs/s (atrybut `Launch` na płycie), inaczej wolniejsze wpadają do lawy.
- Korony drzew, płoty, ławki, latarnie i drogowskazy nie kolidują, dopóki stoją (`SOFT` w `Map`).
- Rzecz, która się psuje, to `Model` z atrybutem `Origin` prosto w folderze strefy. Co się nie psuje, leży folder głębiej.

## Modele z Blendera

`assets/arena2/build.py`, potem `export.py`, oba w otwartym Blenderze przez MCP. Wynik: `Arena2Kit.glb` (26 elementów, 181 siatek, 84 tys. trójkątów, najwięcej 6,2 tys. na siatkę), `manifest.json`, `install.luau` i dwa pliki Luau wyżej.

**Wdrożenie do wspólnego place (zrobione 5.12.2026: kod z main przez Rojo, kit zaimportowany jako grupa, 181 z 181 siatek w `ReplicatedStorage.Arena2Kit`; przy nowej wersji kitu powtórzyć):**
1. File > Import 3D, `assets/arena2/Arena2Kit.glb`, do Workspace jako jeden model. Twórca: **grupa** 1109456163, jak przy starym ArenaKit. Rig Type: No Rig, File Dimensions: Studs, Merge Meshes wyłączone, Anchored i Insert Using Scene Position włączone.
2. W trybie edycji uruchom `assets/arena2/install.luau` (znajdzie model o nazwie `Arena2Kit`, `Arena2` albo `Scene`). Siatki trafią do `ReplicatedStorage.Arena2Kit`.
3. Zapisz place.

W lokalnym pliku testowym kit jest już zaimportowany (5.12.2026, siatki na koncie Agora, nie grupy): 181 z 181 siatek, rozmiary zgodne, w grze wczytują się wszystkie.

Bez kitu mapa działa na zapasowych klockach.

## Sprawdzone (lokalny plik, Studio)

- Pętla, rampy, tor farmy i brama bazy: bez dziur i progów dla pojazdów.
- 25 wybuchów i reset: liczby części w strefach wróciły do punktu wyjścia.
- Wszystkie 10 katastrof: 0 błędów, średnia klatka serwera 16–17 ms, najgorsza 116 ms.
- Prasa, agregat, baseny, lawa, walka w ringu, samouczek, wyjście trzech bossów z dołów.
- Skok Monster Truckiem i Moto, helikopter z lądowiska.
- Części Areny: 11 959 (kolidujących 6,5 tys.). Stara miała 9 009 (kolidujących 8,2 tys.).

**Koszt rysowania, nowa / stara mapa** (Studio, pełna grafika, godzina 13, te same kamery, bez kukieł):

| Kamera | Wywołania rysowania | Trójkąty (tys.) |
| --- | --- | --- |
| plac, na północ | 432 / 154 | 359 / 258 |
| plac, na wschód | 221 / 216 | 242 / 326 |
| plac, na południe | 277 / 238 | 329 / 447 |
| plac, na zachód | 275 / 144 | 326 / 224 |
| z góry, SE (230, 120, 230) | 723 / 251 | 1083 / 514 |
| z góry, SW (-230, 120, 230) | 667 / 384 | 1049 / 786 |

Z placu trójkątów jest średnio tyle samo, a wywołań o ok. 60% więcej. Z lotu ptaka nowa mapa jest wyraźnie cięższa. Najwięcej trójkątów z nowych modeli dają kępy jodeł (59 tys.) i panele murów (42 tys.), połowa z tego to czarne kontury.

**Jeszcze nie sprawdzone:** pełna lista testów, w tym telefon, wydajność, streaming i wielu graczy, jest w `docs/testy-arena-v3.md`.
