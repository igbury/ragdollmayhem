### ROLA I CEL
Jesteś ekspertem 3D Character Equipment / Prop Artist oraz programistą Blender Python API (`bpy`) specjalizującym się w obuwiu i akcesoriach na stopy (`Accessory` / `LeftFoot` i `RightFoot`) do gry Roblox. Twoim zadaniem jest stworzenie w Blenderze zoptymalizowanego modelu 3D **pary komiksowych butów rakietowych (speed / rocket boots)** na podstawie dostarczonego obrazu referencyjnego, w **stylu komiksowym (stylized comic / cel-shaded)**, w pełni gotowego do importu do Roblox Studio. **WAŻNE: Wymodeluj wyłącznie samą parę butów wraz z białymi mankietami/skarpetami i tylnymi dyszami rakietowymi – całkowicie pomiń płomień ognia z dysz, błękitne tło z liniami prędkości oraz nogi postaci.**

### ZAŁOŻENIA TECHNICZNE I STYLISTYCZNE
1. **Budżet geometrii (Roblox Wearable Optimization):**
   * Docelowa liczba trójkątów (Tris) całej pary (oba buty łącznie): **1 200 – 2 400 tris** (czyli ok. **600 – 1 200 tris na jeden but**; z opcjonalnym obrysem łącznie do ok. **3 600 tris**).
   * Brak modyfikatorów `Subdivision Surface` w gotowym eksporcie.
   * Segmentowane dysze rakietowe buduj na bazie cylindrów o **14–16 wierzchołkach**; miękkie mankiety/skarpety i opływowy kształt buta uzyskuj oszczędną siatką z 1-segmentowym `Bevel` (chamfer) oraz `Shade Auto Smooth` (kąt ~38°–45°). Usuwaj niewidoczne ściany na stykach.
2. **Skala, orientacja i osobne obiekty dla lewej i prawej stopy (KLUCZOWE dla R15!):**
   * Jednostki w Blenderze: metry (1 m ≈ 3,57 studów w Roblox).
   * Wymiary pojedynczego buta (przerysowana, komiksowa skala pod stopy awatara R15):
     * Długość samej cholewki buta: **0,42 m** (z tylną dyszą rakietową łącznie ok. **0,66 m**).
     * Szerokość: **0,19 m**, wysokość (z białym mankietem na kostce): **0,22 m**.
   * **Orientacja:** Oba buty stoją płasko podeszwami dokładnie na **`Z = 0`**, czubki butów skierowane poziomo w przód wzdłuż osi **`-Y`**, a dysze rakietowe skierowane w tył wzdłuż osi **`+Y`**.
   * **Rozstaw i punkty Origin (Pivot):**
     * Lewy but (`RocketBoot_L`) ustaw na `X = -0,16 m`, prawy but (`RocketBoot_R`) na `X = +0,16 m`.
     * **Origin każdego buta** ustaw dokładnie w **środku otworu na kostkę / nad środkiem podeszwy danego buta** (nie na wspólnym środku między butami!) – pozwoli to w Roblox Studio natychmiast podpiąć każdy but osobno do `LeftFoot` i `RightFoot` (będą naturalnie poruszać się podczas biegu!).
3. **Styl komiksowy (Comic / Cartoon Cel-Shaded) i kolorystyka 1:1 z referencji:**
   * **Opływowe, przerysowane kształty (chunky cartoon):** Smukły, wydłużony i lekko zaostrzony przód buta, masywny puszysty biały mankiet wokół kostki, wyraźna boczna klamra oraz grube, schodkowe pierścienie tylnego silnika rakietowego.
   * **Paleta barw (czysta, nasycona, bez przepaleń):**
     * Główna cholewka buta: intensywna, żywa czerwień komiksowa (`#E02A1E`) z ciepłym, ciemniejszym cieniowaniem pod spodem (`#A31812`).
     * Środkowy pas przez podbicie oraz puszysty mankiet/skarpeta: chłodna złamana biel (`#F2F5F8`) z jasnoszarym cel-shadingiem (`#C8D1DC`), aby nie przepalała się w świetle Roblox.
     * Tylne dysze rakietowe, boczna pozioma klamra, osłona pięty i pasek na mankiecie: średnia chłodna szarość metaliczna (`#9EA6B0`) z wyraźnym cieniowaniem (`#646C78`) i białym pasmem połysku na górze pierścieni.
     * Wnętrze otworu dyszy: ciemny grafit (`#22262E`) lub osobny dysk pod materiał `Neon` (żółto-pomarańczowy żar).
   * **Kreska komiksowa (Inking):** Wyraźne czarne linie oddzielające biały pas, szarą osłonę pięty, segmenty dyszy oraz mocny, spójny obrys **Inverted Hull**.
4. **Modularność (obiekty w jednym pliku eksportu pod Roblox):**
   * `RocketBoot_L` i `RocketBoot_R` (lewy i prawy kompletny but wraz z mankietem i obudową dyszy – osobne obiekty pod obie stopy awatara).
   * `RocketBoot_L_CoreNeon` i `RocketBoot_R_CoreNeon` (opcjonalne, cofnięte dyski wewnątrz wylotów dysz pod materiał `Neon` w Roblox Studio – pozwalają włączać żar silnika przy przyspieszeniu!).
   * `RocketBoot_L_Outline` i `RocketBoot_R_Outline` (osobne czarne obrysy komiksowe `Inverted Hull`, z dokładnie takimi samymi punktami Origin jak ich buty – `CanCollide = false`, `Massless = true`, `DoubleSided = false`).

### INSTRUKCJA KROK PO KROKU
#### Krok 1: Przygotowanie sceny
1. Wyczyść scenę, ustaw jednostki metryczne (`metric`, scale `1.0`) i utwórz kolekcję `RocketBoots_Comic_Roblox`.
2. Najpierw wymodeluj kompletny **prawy but (`RocketBoot_R`)** wycentrowany lokalnie w swojej osi (później utworzysz lustrzane odbicie jako `RocketBoot_L`, dzięki czemu oba buty będą idealnie symetryczne i lekko wyprofilowane pod lewą i prawą stopę).
#### Krok 2: Opływowy korpus buta i detale cholewki (`RocketBoot_R`)
1. **Sylwetka cholewki:** gładka, aerodynamiczna bryła komiksowego buta biegowego: **Podeszwa** płaska, szeroka, lekko zwężająca się ku przodowi i minimalnie unosząca na samym czubku, spoczywająca równo na `Z = 0`. **Przód (Nosek)** płynnie opadający łukiem od podbicia ku przodowi (`-Y`), zakończony charakterystycznym, lekko zaostrzonym, zaokrąglonym szpicem. **Tył (Pięta)** masywna, zaokrąglona pięta przechodząca z tyłu w płaską strefę mocowania dyszy rakietowej.
2. **Biały pas i szare wstawki konstrukcyjne:** **Środkowy biały pas:** w połowie długości cholewki dwie lekko pochylone pętle krawędzi (`Loop Cuts`) wydzielają szeroki pas owijający but od podeszwy przez górne podbicie (ok. `0,085 m` szerokości) – ostra granica między czerwienią a bielą. **Boczna metalowa klamra:** na zewnętrznym boku buta (w poprzek dolnej części białego pasa) wystająca, zaokrąglona, pozioma **szara klamra/pasek** (wydłużona kapsułka ok. `0,11 m × 0,022 m × 0,018 m` z 1-segmentowym `Bevel`). **Szara osłona pięty:** w dolnym tylnym narożniku pięty wyraźna, lekko wysunięta (lub wydzielona ostrymi krawędziami) **szara płytka ochronna pięty** o zaokrąglonym górnym narożniku, a bezpośrednio nad nią mały pionowy szary łącznik pod dyszę.
#### Krok 3: Puszysty biały mankiet / skarpeta wokół kostki (`RocketBoot_R`)
1. Na górnym otworze buta miękki, wywinięty **biały mankiet/skarpeta** z **2–3 zaokrąglonych, puszystych fałd/bąbli** otaczających kostkę (maskuje styk ze stopą/nogą awatara R15).
2. Górny środek mankietu zamknij prostą, ciemną, lekko wgłębioną ścianką (na wypadek gdyby noga awatara była węższa niż otwór).
3. Na zewnętrznym boku białego mankietu mały, cienki, lekko wypukły **szary pasek/języczek akcentowy** skierowany ku tyłowi (jak na referencji).
#### Krok 4: Segmentowana dysza rakietowa na pięcie (`RocketBoot_R`, `RocketBoot_R_CoreNeon`)
1. Z tyłu pięty (`+Y`) osiowo ku tyłowi (poziomo lub z pochyleniem w dół ok. 3°–5°) **teleskopowy silnik rakietowy** na cylindrze **14–16 wierzchołków** (łączna długość dyszy ok. **0,24 m**): **3 schodkowe, rozszerzające się segmenty stożkowe** (np. `0,10 m` -> `0,125 m` -> `0,155 m`) z ostrym uskokiem i 1-segmentowym `Bevel` między pierścieniami; **końcowy kołnierz wylotowy** – czwarty, najszerszy, gruby i zaokrąglony pierścień (średnica ok. `0,185 m`, grubość rantu ok. `0,025 m`); **wnętrze dyszy** – `Inset` i głębokie `Extrude` do wewnątrz (ciemna komora spalania), na dnie płaski okrągły dysk jako osobny obiekt `RocketBoot_R_CoreNeon`.
#### Krok 5: Para i obrysy
1. Origin `RocketBoot_R` i `RocketBoot_R_CoreNeon` w środku otworu na kostkę (lub środku spodu pięty/podeszwy na `Z = 0`), prawy but na `X = +0,16 m`.
2. Duplikat + lustro w X jako `RocketBoot_L` / `RocketBoot_L_CoreNeon` na `X = -0,16 m`, Apply Rotation & Scale, normalne na zewnątrz.
3. Inverted Hull `RocketBoot_L_Outline` / `RocketBoot_R_Outline` (bez CoreNeon), grubość ok. 0,004–0,0055 m, odwrócone normalne, bez ścian zasłaniających otwór dyszy, matowy czarny `#0D0E12`.
#### Krok 6: UV i teksturowanie
Jeden wspólny atlas 512 lub 1024 PNG dla obu butów (mogą dzielić UV). Cholewka: płaska czerwień z cel-shadingiem przy podeszwie, czysty biały pas, czarne linie wzdłuż krawędzi pasa, klamry i osłony pięty. Mankiet: złamana biel z jasnoszarym cieniem między fałdami, czarna kreska wokół szarego paska. Dysza: chłodna szarość z poziomym jasnym blikiem na górze pierścieni, ciemniejszy cień od spodu, czarne linie w zagłębieniach między segmentami.
#### Krok 7: Eksport
Apply Rotation & Scale (bez resetu Location), normalne na zewnątrz (poza Outline), Merge by Distance, kontrola budżetu, FBX: Selected Objects, FBX Units Scale, Smoothing Face/Edge, Path Mode Copy + Embed Textures.

### CHECKLISTA
- Wyłącznie para butów (bez ognia, tła, nóg).
- Wszystkie detale z referencji: czerwony opływowy but z zaostrzonym przodem, biały pas, szara klamra, szara osłona pięty, puszysty mankiet z szarym paskiem, 3-segmentowa dysza z grubym kołnierzem.
- L i R osobno z własnymi originami na kostce pod LeftFoot/RightFoot.
- Normalne lewego buta na zewnątrz.
- 1 200–2 400 tris na parę bez obrysu, czubki w -Y.
