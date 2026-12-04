### ROLA I CEL
Jesteś ekspertem 3D Hard-Surface / Prop Artist oraz programistą Blender Python API (`bpy`) specjalizującym się w interaktywnych maszynach do gry Roblox. Twoim zadaniem jest stworzenie w Blenderze zoptymalizowanego modelu 3D **czterokolumnowej prasy hydraulicznej** na podstawie dostarczonego obrazu referencyjnego, w **stylu komiksowym (stylized comic / cel-shaded)**, w pełni gotowego do importu i animacji zgniatania w Roblox Studio.

---

### ZAŁOŻENIA TECHNICZNE I STYLISTYCZNE

1. **Budżet geometrii (Roblox Optimization):**
   * Docelowa liczba trójkątów (Tris) całej prasy: **1 200 – 2 400 tris** (z opcjonalnym obrysem komiksowym łącznie do ok. **3 800 tris**).
   * Brak modyfikatorów `Subdivision Surface`. Okrągłe elementy buduj oszczędnie:
     * Główny żółty siłownik hydrauliczny: cylinder **16–18 wierzchołków**.
     * Pionowy tłok roboczy i dwa dolne żółte pręty boczne: cylindry **12 wierzchołków**.
     * Boczny żółty przewód hydrauliczny i śruby/kapsle na szczytach kolumn: **8–10 wierzchołków**.
   * Czytelne, komiksowe krawędzie uzyskuj wyłącznie przez 1-segmentowy `Bevel` (chamfer) oraz `Shade Auto Smooth` (kąt ~35°–42°). Usuwaj niewidoczne ściany na stykach i od spodu podstawy (`Z = 0`).

2. **Skala, orientacja i modularność pod animację zgniatania w Roblox:**
   * Jednostki w Blenderze: metry (1 m ≈ 3,57 studów w Roblox).
   * Docelowe wymiary maszyny (dopasowane do skali awatara R15 – monumentalna, czytelna prasa warsztatowa/tycoonowa): szerokość **2,2 m**, głębokość **1,8 m**, wysokość całkowita (do szczytu siłownika) **3,6 m** (sama rama kolumn ok. **2,5 m**).
   * **Orientacja:** Oś `Z` w górę, przód prasy skierowany w stronę osi **`-Y`** (boczny żółty przewód hydrauliczny po prawej stronie `+X`).
   * **Kluczowy podział na obiekty (aby prasa mogła działać w grze!):**
     * `Press_Static_Frame` (ciężka podstawa z centralnym kowadłem/stołem roboczym, 4 pionowe kolumny z żółtymi opaskami, 2 dolne żółte drążki boczne, górne belki poprzeczne ze skośnymi wspornikami, górny żółty siłownik z przewodem – w Roblox podstawa i kolumny z kolizją lub proste niewidzialne klocki `Box`, aby środek stołu był dostępny!).
     * `Press_Ram_Movable` (**ruchoma głowica prasy wraz z długim pionowym tłokiem** – oddzielny obiekt z punktem Origin na dolnej powierzchni płyty zgniatającej, umożliwiający płynny ruch w dół i w górę za pomocą `TweenService` lub `PrismaticConstraint` w Roblox!).
     * `Press_Outline_Static` i `Press_Outline_Ram` (opcjonalne, rozdzielone czarne obrysy komiksowe `Inverted Hull`, dzięki czemu obrys porusza się razem z głowicą prasy – `CanCollide = false`, `DoubleSided = false`).

3. **Styl komiksowy (Comic / Cel-Shaded) i kolorystyka 1:1 z referencji:**
   * **Masywne, wyraziste kształty (chunky industrial):** Referencja jest już utrzymana w czystym stylu komiksowym – dokładnie zachowaj jej grube, kanciaste proporcje, szerokie opaski na słupach, skośne kliny wzmacniające w narożnikach i gruby kontur.
   * **Paleta barw (czysta, dwutonowa, wysoki kontrast):**
     * Konstrukcja stalowa (podstawa, kowadło, 4 kolumny, górne belki, tłok, głowica prasy): chłodna, czysta **przemysłowa szarość (`#8C929A`)** z wyraźnym, płaskim cel-shadingiem (`#5D636C`) na ścianach zacienionych i jaśniejszym tonem (`#B0B6BE`) na górnych płaszczyznach.
     * Akcenty hydrauliczne (siłownik górny, górna głowica z przewodem, 4 opaski kolumn, 2 dolne drążki boczne): żywa, nasycona **żółć przemysłowa (`#FFD11A`)** z ciepłym, złoto-ochrowym cieniowaniem (`#D69B00`).
     * Kreska komiksowa (Inking): wyraźne, równe, czarne linie (`#111318`) wzdłuż wszystkich głównych krawędzi, nitów i łączeń elementów.

---

### INSTRUKCJA KROK PO KROKU

#### Krok 1: Przygotowanie sceny i symetrii
1. Wyczyść scenę z domyślnych obiektów, ustaw jednostki metryczne (`metric`, scale `1.0`) i utwórz kolekcję `HydraulicPress_Comic_Roblox`.
2. Podstawe, 4 kolumny, górne belki i wsporniki modeluj z aktywnym modyfikatorem `Mirror` w obu osiach (`X` i `Y`), a zaaplikuj go przed dodaniem asymetrycznego przewodu hydraulicznego po prawej stronie (`+X`).

#### Krok 2: Ciężka podstawa i centralny stół roboczy (`Press_Static_Frame`)
1. **Płyta bazowa:** Utwórz gruby, prostokątny blok o wymiarach **2,2 m × 1,8 m × 0,34 m** (spód na `Z = 0`, usuń niewidoczną dolną ścianę), z lekkim 1-segmentowym `Bevel`.
2. **Stopy kolumn:** W 4 narożnikach górnej powierzchni podstawy dodaj płaskie, kwadratowe płytki mocujące (stopy) wystające na ok. `0,05 m` ponad płytę.
3. **Dolny stół roboczy / kowadło:** Na samym środku podstawy wymodeluj masywną, kwadratową, lekko podniesioną **stalową płytę roboczą** (`0,95 m × 0,95 m × 0,16 m`), osadzoną na nieco szerszym, niższym kołnierzu mocującym z dwoma wystającymi stopkami/uchwytami po lewej i prawej stronie.

#### Krok 3: Cztery kolumny, żółte obejmy, drążki i górna rama (`Press_Static_Frame`)
1. **4 pionowe kolumny:**
   * Na narożnych stopach postaw 4 grube, kwadratowe słupy (`0,24 m × 0,24 m`, wysokość **2,2 m** od podstawy, z 1-segmentowym `Bevel`).
   * Na samym szczycie każdej z 4 kolumn dodaj mały, okrągły **stalowy trzpień/nakrętkę** (cylinder 10 wierzchołków).
   * Na wysokości ok. **1/3 od dołu** (`Z ≈ 1,05 m`) otocz każdą kolumnę grubą, lekko wystającą, kwadratową **żółtą obejmą/kołnierzem** (`0,30 m × 0,30 m × 0,18 m`).
2. **Dolne żółte drążki boczne (2 szt.):**
   * Po lewej i prawej stronie prasy (nisko, tuż nad płytą podstawy) połącz przednią kolumnę z tylną za pomocą grubego, poziomego **żółtego drążka/wałka** (cylinder 12 wierzchołków, średnica ok. `0,11 m`). Przód (`-Y`) i tył (`+Y`) zostaw całkowicie otwarte dla dostępu do stołu roboczego!
3. **Górna rama (most) i wsporniki narożne:**
   * Blisko szczytu kolumn (ok. `0,15 m` poniżej górnych końców słupów) połącz wszystkie 4 kolumny grubymi, prostokątnymi **poziomymi belkami stalowymi** (wysokość belki ok. `0,32 m`), a środek zamknij poziomą płytą nośną pod siłownik.
   * Bezpośrednio pod każdym narożnikiem łączenia belek z kolumnami wymodeluj charakterystyczne, płaskie **trójkątne kliny wzmacniające (gusset plates)** z zaznaczonymi na teksturze (lub drobnymi wypukłościami) nitami na czołach belek.

#### Krok 4: Górny żółty siłownik i boczny przewód hydrauliczny (`Press_Static_Frame`)
1. **Korpus siłownika:**
   * Dokładnie pośrodku górnej ramy wymodeluj pionowy, masywny **żółty cylinder hydrauliczny** (16–18 wierzchołków, średnica ok. **0,40 m**, wysokość ok. **0,90 m**):
     * U podstawy (na górnej belce): szerszy, fazowany żółty kołnierz/podstawa montażowa.
     * Pod górną belką (wystający w dół w stronę stołu): krótki, węższy **żółty dławnik/kołnierz prowadzący** tłok.
     * Na szczycie siłownika: masywny, kanciasto-cylindryczny **żółty blok głowicy** z małą okrągłą nakrętką na samej górze oraz bocznym ramieniem (kolektorem) wystającym w prawą stronę (`+X`).
2. **Boczny żółty przewód hydrauliczny:**
   * Z prawego górnego ramienia głowicy siłownika wyprowadź w dół gruby, **żółty przewód/rurkę** (przekrój 8–10-kątny, średnica ok. `0,07 m` z jednym wyraźnym pierścieniem złączki w górnej części).
   * Poprowadź przewód pionowo w dół wzdłuż prawego boku siłownika, przez/obok górnej belki, a następnie łagodnym, estetycznym łukiem skieruj go do środka w stronę dolnego dławnika (nie łącz go z ruchomą głowicą, aby podczas animacji w Roblox przewód nie rozrywał się w powietrzu!).

#### Krok 5: Ruchomy tłok i głowica zgniatająca (`Press_Ram_Movable`)
*(KLUCZOWY OBIEKT POD ANIMACJĘ W ROBLOX)*
1. **Głowica zgniatająca (Ram):**
   * Pośrodku, zawieszony dokładnie nad dolnym stołem roboczym, wymodeluj ciężki, masywny, **szary prostopadłościan głowicy prasy** (`0,90 m × 0,90 m × 0,34 m`, z 1-segmentowym `Bevel`), zakończony od spodu nieco węższą, płaską płytą dociskową (`0,82 m × 0,82 m × 0,06 m`).
   * Na górnej powierzchni głowicy wymodeluj **dwie schodkowe, kwadratowe płytki adaptera** zwężające się ku środkowi.
2. **Wydłużony tłok roboczy (ważny trik pod animację!):**
   * Ze środka górnego adaptera wyprowadź pionowo w górę **szary, cylindryczny tłok** (12 wierzchołków, średnica ok. **0,18 m**), sięgający **głęboko w górę aż do wnętrza żółtego siłownika** (długość tłoka ok. **1,5 m**, schowana wewnątrz cylindra w pozycji górnej).
   * *Dlaczego:* Gdy w Roblox Studio zjedziesz obiektem `Press_Ram_Movable` w dół aż do samego stołu roboczego, tłok płynnie wysunie się z siłownika i nigdy nie oderwie się od maszyny!
3. Ustaw **Origin (Pivot)** obiektu `Press_Ram_Movable` dokładnie na środku jego dolnej płyty zgniatającej (ułatwia precyzyjne obliczenie dystansu zgniatania w skryptach Luau).

#### Krok 6: Komiksowe obrysy – Inverted Hull (`Press_Outline_Static`, `Press_Outline_Ram`) [Zalecane!]
1. Utwórz dwa osobne obrysy odpowiadające części statycznej i ruchomej:
   * Zduplikuj `Press_Static_Frame` -> nazwij `Press_Outline_Static`.
   * Zduplikuj `Press_Ram_Movable` -> nazwij `Press_Outline_Ram` (z tym samym punktem Origin!).
2. Na obu zastosuj modyfikator `Solidify`:
   * `Thickness`: **`-0.018` do `-0.025 m`** (wyraźna, grubsza kreska nawiązująca bezpośrednio do estetyki referencji).
   * Zaznacz `Flip Normals = True` i `Even Thickness = True`, zaaplikuj modyfikator i usuń wewnętrzną (pierwotną) warstwę poligonów.
3. Przypisz jednolity, czysto czarny materiał (`#111318`). W Roblox Studio właściwość `DoubleSided` obu obrysów musi pozostać wyłączona (`false`).

#### Krok 7: UV Mapping i teksturowanie (Styl komiksowy)
1. Stwórz jeden czysty **Atlas tekstur (`1024×1024 px`, PNG)** wspólny dla `Press_Static_Frame` i `Press_Ram_Movable`:
   * **Styl malarski 1:1 z referencji:** Czyste, niemal płaskie pola chłodnej szarości i żywej żółci z wyraźnym, schodkowym cel-shadingiem (ciemniejsze boki i cienie pod belkami oraz pod głowicą prasy).
   * **Kreska komiksowa (Inking):** Ostre, cienkie czarne linie podkreślające wszystkie krawędzie zewnętrzne, łączenia kolumn z obejmami, kontury trójkątnych wsporników oraz drobne czarne kropki nitów w narożnikach górnej belki poprzecznej. Zero fotorealistycznego brudu i szumu.

#### Krok 8: Finalizacja i eksport do Roblox
1. Dla `Press_Static_Frame` i `Press_Outline_Static` wykonaj `Ctrl + A` -> **Apply All Transforms** (Origin w `(0, 0, 0)` na poziomie gruntu). Dla `Press_Ram_Movable` i `Press_Outline_Ram` wykonaj **wyłącznie** `Apply Rotation & Scale`, zachowując ich punkt Origin na dolnej płycie zgniatającej!
2. Przelicz normalne na zewnątrz (`Shift + N`) dla obu głównych obiektów (poza `*_Outline_*`), usuń duplikaty wierzchołków (`Merge by Distance`) i sprawdź budżet trójkątów (cel: **1 200 – 2 400 tris** bez obrysów).
3. Włącz triangulację przy eksporcie i wyeksportuj cały zestaw jako **`.fbx`** (lub `.glb`):
   * `Selected Objects`: zaznaczone
   * `Apply Scalings`: `FBX Units Scale`
   * `Geometry -> Smoothing`: `Face` lub `Edge`
   * `Path Mode`: `Copy` + `Embed Textures`.

---

### CHECKLISTA WERYFIKACYJNA (SPRAWDŹ PRZED ZAKOŃCZENIEM)
- [ ] Odwzorowano wszystkie charakterystyczne detale ze zdjęcia: grubą szarą podstawę ze stopniowanym centralnym stołem roboczym, 4 kwadratowe kolumny z okrągłymi śrubami na szczycie i żółtymi opaskami w dolnej 1/3, 2 dolne żółte drążki boczne, górne belki z trójkątnymi wspornikami i nitami, żółty siłownik z górną głowicą i prawym bocznym przewodem oraz masywną, stopniowaną głowicę prasy na tłoku.
- [ ] Ruchoma głowica (`Press_Ram_Movable`) jest osobnym obiektem i posiada odpowiednio długi tłok schowany w siłowniku, dzięki czemu można ją bezpiecznie animować aż do samego stołu bez rozrywania modelu.
- [ ] Komiksowy obrys jest rozdzielony na `Press_Outline_Static` i `Press_Outline_Ram`, aby poruszał się razem z prasą.
- [ ] Całość mieści się w limicie **1 200 – 2 400 tris** (bez obrysów), skale to `(1, 1, 1)`, a kolorystyka to czysta przemysłowa szarość i żywa żółć bez fotorealistycznego brudu.
