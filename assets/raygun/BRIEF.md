### ROLA I CEL
Jesteś ekspertem 3D Weapon / Sci-Fi Prop Artist oraz programistą Blender Python API (`bpy`) specjalizującym się w narzędziach (`Tool`) do gry Roblox. Twoim zadaniem jest stworzenie w Blenderze zoptymalizowanego modelu 3D **komiksowego miotacza promieni / działa energetycznego sci-fi (typu Shrink Ray)** na podstawie dostarczonego obrazu referencyjnego, w **stylu komiksowym (stylized comic / cel-shaded)**, w pełni gotowego do importu do Roblox Studio.

---

### ZAŁOŻENIA TECHNICZNE I STYLISTYCZNE

1. **Budżet geometrii (Roblox Handheld Tool Optimization):**
   * Docelowa liczba trójkątów (Tris) całej broni: **1 600 – 3 200 tris** (z opcjonalnym obrysem komiksowym do ok. **4 800 tris**).
   * Brak modyfikatorów `Subdivision Surface`. Okrągłe elementy buduj oszczędnie:
     * Główna szeroka lufa/tuba i przedni kołnierz soczewki: cylindry **20–24 wierzchołków** (duża średnica wymaga gładkiego okręgu).
     * Tylny kulisto-cylindryczny korpus i spiczasty ogon: **14–16 wierzchołków**.
     * Boczne rurki/szyny na lufie, ramiona i ergonomiczne uchwyty: **8–10 wierzchołków**.
   * Miękkość i czytelne załamania światła uzyskuj wyłącznie przez 1-segmentowy `Bevel` (chamfer) oraz `Shade Auto Smooth` (kąt ~35°–42°). Usuwaj wszystkie niewidoczne ściany na stykach.

2. **Skala i normalizacja orientacji pod Roblox `Tool`:**
   * **WAŻNE:** Na obrazie referencyjnym broń jest pochylona ukośnie w górę pod kątem ok. 45°. W Blenderze **wyprostuj cały model do standardowej pozycji poziomej**:
     * Oś `Z` skierowana w górę (górne żebra i tylny zbiorniczek u góry).
     * Główna soczewka / wylot promienia skierowany poziomo w przód wzdłuż osi **`-Y`**.
     * Uchwyty skierowane w dół (`-Z`), spiczasty ogon skierowany w tył (`+Y`).
   * Jednostki w Blenderze: metry (1 m ≈ 3,57 studów w Roblox).
   * Wymiary dopasowane do masywnej, komiksowej broni dwuręcznej (lub dużej jednoręcznej) dla awatara R15: długość całkowita **0,78 m**, średnica głównej lufy **0,30 m**, wysokość całkowita z uchwytami **0,46 m**.
   * **Origin (Pivot):** Ustaw na `(0, 0, 0)` dokładnie w **środku tylnego uchwytu (rękojeści)** – ułatwi to konfigurację `Handle` i `Grip` w obiekcie `Tool` w Roblox Studio.

3. **Styl komiksowy (Comic / Stylized Sci-Fi) i kolorystyka:**
   * **Przerysowane, kreskówkowe proporcje (chunky sci-fi):** Sama bryła z referencji ma świetne, przerysowane proporcje – podkreśl masywność przedniego pierścienia z żebrami, pogrub boczne rurki na lufie, zawiasy uchwytów oraz głębokie wcięcia na palce w rękojeściach.
   * **Paleta barw:**
     * Główny korpus, lufa, boczne rurki i tylny stożek: żywy, metaliczny **morski turkus / cyjanowo-zielony (`#1F8A8C`)** z głębokim ciemnoturkusowym cel-shadingiem (`#0D4A52`) i jasnymi, ostro zarysowanymi blikami (`#82F0EC`).
     * Przedni żebrowany pierścień, wstawki techniczne, szczeliny wentylacyjne, rękojeści i przeguby: ciemny grafit/antracyt (`#242930`) zamiast czystej czerni `#000000`, aby czarne linie komiksowe pozostały czytelne.
     * Elementy świecące: głęboka, świecąca **szmaragdowa zieleń (`#1FE074`)** dla głównej soczewki, jasna **miętowo-biała poświata (`#C7FFDA`)** dla pierścienia wskaźnika mocy oraz **limonkowo-żółty (`#D4E84A`)** dla bocznego rdzenia na tylnym korpusie.
   * **Bezpieczeństwo IP (opcjonalnie):** Jeśli publikujesz model publicznie w Roblox, zamiast oryginalnego napisu `SR-6` na boku lufy zastosuj czystą, gładką powierzchnię lub fikcyjne komiksowe oznaczenie (np. `RX-9` / `RAY-01`).

4. **Modularność (obiekty w jednym pliku eksportu pod `Tool`):**
   * `RayGun_Body` (główna tuba, przedni żebrowany kołnierz, boczne rurki, tylny moduł z ogonem, oba uchwyty – główny `Handle`).
   * `RayGun_Energy_Neon` (przednia soczewka emitera, świecący segmentowany pasek wokół podstawy tuby oraz boczne świecące rdzenie – oddzielny obiekt pod materiał `Neon` w Roblox Studio).
   * `RayGun_Outline` (opcjonalny czarny obrys komiksowy typu `Inverted Hull` – `CanCollide = false`, `Massless = true`, `DoubleSided = false`).

---

### INSTRUKCJA KROK PO KROKU

#### Krok 1: Przygotowanie sceny i symetrii
1. Wyczyść scenę, ustaw jednostki metryczne (`metric`, scale `1.0`) i utwórz kolekcję `RayGun_Comic_Roblox`.
2. Modeluj cały korpus w idealnej symetrii lewo–prawo z aktywnym modyfikatorem `Mirror` (oś `X`, `Clipping = True`).

#### Krok 2: Główna lufa cylindryczna, przedni kołnierz i boczne rurki (`RayGun_Body`)
1. **Główna tuba emitera:**
   * Utwórz gruby cylinder (**22–24 wierzchołki**, średnica **0,30 m**, długość ok. **0,34 m**) zorientowany poziomo wzdłuż osi `Y`.
   * Na przedniej krawędzi (`-Y`) uformuj zaokrąglony, lekko wystający, turkusowy rant z 1-segmentowym `Bevel`.
   * Na tylnej krawędzi (`+Y`) utwórz wyraźny uskok/zwężenie z głębokim, ciemnym rowkiem obwodowym (miejsce na świecący pierścień wskaźnika mocy).
2. **Przedni żebrowany pierścień (Bezel):**
   * Z przodu tuby wymodeluj masywny, zaokrąglony, ciemnografitowy pierścień zwężający się ku przodowi (średnica zewnętrzna `0,27 m` -> wewnętrzna `0,19 m`), z głębokim wgłębieniem w środku na soczewkę.
   * Wokół zewnętrznego skośnego obwodu pierścienia zaznacz **12–16 wyraźnych, masywnych nacięć/żeberek promienistych** (poprzez `Inset` / płytki `Extrude` naprzemiennych ścianek) – to kluczowy detal sylwetki.
3. **Boczne pary rurek/szyn prowadzących:**
   * Wzdłuż górnej i dolnej (lub 4 symetrycznych) krawędzi głównej turkusowej tuby wymodeluj **podwójne, równoległe, podłużne rurki** (cylindry 8-kątne w lekko pogrubionych turkusowych osłonach) biegnące przez ok. 2/3 długości tuby i zakończone z przodu krótkimi, ciemnografitowymi dyszami/końcówkami lekko wystającymi poza rant.

#### Krok 3: Tylny korpus bębnowy i spiczasty ogon (`RayGun_Body`)
1. **Środkowo-tylny korpus (Hub):**
   * Bezpośrednio za tylnym pierścieniem tuby wymodeluj węższą, masywną, zaokrągloną bryłę bębnowo-kulistą (średnica ok. **0,18 m**), płynnie spiętą z główną tubą.
   * Na obu bokach (`+X` i `-X`) tej bryły uformuj **okrągłe, lekko wystające gniazda (tarcze boczne)** z grubym turkusowym obramowaniem i wewnętrznym ciemnografitowym pierścieniem z 8–10 ząbkami, otaczającym centralny okrągły rdzeń świetlny.
2. **Górny tylny zbiorniczek:**
   * Na górnej tylnej krawędzi korpusu bębnowego dodaj krótki, pochylony do tyłu, poprzecznie żebrowany cylindryczny moduł/nakładkę (12 wierzchołków, 3–4 grube pierścienie żebrowania).
3. **Spiczasty ogon (Tail Cone):**
   * Z samego tyłu korpusu (`+Y`) wyprowadź charakterystyczny, lekko zakrzywiony w dół, **ostro zakończony stożek ogonowy** (długość ok. **0,18 m**).
   * Podziel go na masywną górną i boczne turkusowe osłony pancerne oraz cofnięte, ciemnografitowe, żebrowane wstawki wentylacyjne po bokach i od spodu.

#### Krok 4: Dwa ergonomiczne uchwyty (`RayGun_Body`)
1. **Tylna rękojeść główna (wycentrowana w `(0, 0, 0)`):**
   * Od dolnej tylnej części korpusu bębnowego poprowadź w dół i lekko do przodu/tyłu (ergonomiczny kąt chwytu ok. 15°–20°) masywne, turkusowo-grafitowe **ramię przegubowe z 4–5 wyraźnymi żebrami**, zakończone okrągłym turkusowym zawiasem.
   * Od zawiasu wyprowadź **ciemnografitowy uchwyt pistoletowy** (przekrój owalny, 10 wierzchołków) z wyraźnie zaznaczonymi **3–4 głębokimi, miękkimi wyprofilowaniami na palce** (falisty profil z przodu uchwytu) oraz zaokrągloną stopką na dole.
2. **Przedni uchwyt stabilizujący (pod lufą):**
   * Pod przednią/środkową częścią głównej turkusowej tuby wymodeluj krótkie, wygięte, ciemnografitowe ramię mocujące z zawiasem oraz drugi, lekko pochylony ku przodowi **uchwyt z wyprofilowaniami na palce**, umożliwiający chwyt dwuręczny.
3. Zaaplikuj modyfikator `Mirror` i połącz całą nieświecącą obudowę w jeden obiekt `RayGun_Body`.

#### Krok 5: Elementy energetyczne i świecące (`RayGun_Energy_Neon`)
1. **Główna soczewka przednia:** We wnęce przedniego żebrowanego kołnierza utwórz dużą, gładką, lekko wklęsłą lub wypukłą tarczę soczewki (**22–24 wierzchołki**, `Shade Smooth`).
2. **Świecący pierścień wskaźnika mocy:** W tylnym ciemnym rowku głównej tuby umieść wąski pierścień świetlny (24 segmenty), delikatnie wystający na zewnątrz, z podziałem na krótkie świecące segmenty (możesz zrobić ciągły pierścień i nałożyć na niego ciemne kreski podziału w teksturze).
3. **Boczne rdzenie świetlne:** W środku obu bocznych tarcz na tylnym korpusie umieść płaskie lub lekko wypukłe okrągłe dyski świetlne (14 wierzchołków).
4. Połącz te elementy w jeden obiekt `RayGun_Energy_Neon` (lub użyj 2 slotów materiałów: `Mat_Neon_Green` dla soczewki/paska i `Mat_Neon_YellowGreen` dla bocznych rdzeni).

#### Krok 6: Komiksowy obrys – Inverted Hull (`RayGun_Outline`) [Opcjonalnie]
1. Zduplikuj `RayGun_Body` i nazwij kopię `RayGun_Outline` (**pomiń** `RayGun_Energy_Neon`, aby obrys nie zasłonił świecącej soczewki ani cienkiego paska LED).
2. Dodaj modyfikator `Solidify`:
   * `Thickness`: `-0.004` do `-0.006 m` (wyraźna, czysta kreska komiksowa dopasowana do skali broni).
   * Zaznacz `Flip Normals = True`, zaaplikuj modyfikator i usuń wewnętrzną (pierwotną) siatkę. Usuń ewentualne poligony wchodzące we wnękę przed soczewką.
3. Przypisz matowy czarny materiał (`#0D1014`, w Roblox `DoubleSided = false`).

#### Krok 7: UV Mapping i teksturowanie (Styl komiksowy)
1. **Atlas tekstur (`1024×1024 px`, PNG) dla `RayGun_Body`:**
   * **Metaliczny turkus w stylu komiksowym:** Zastosuj wyrazisty, stylizowany efekt lakierowanego metalu – wyraźne, ostre pasma rozjaśnień (specular bands w odcieniu jasnego cyjanu) i głębokie ciemnoturkusowe cienie cel-shaded wzdłuż zaokrągleń tuby i korpusu.
   * **Kreska komiksowa (Inking):** Wyraźne czarne linie na łączeniach paneli, obrysach bocznych rurek, żebrach przedniego kołnierza, nacięciach ogona oraz w zagłębieniach między palcami na ciemnografitowych uchwytach.
   * **Oznaczenie boczne:** Na boku głównej tuby umieść czysty, jasny napis szablonowy w stylu sci-fi (np. `RX-9` dla pełnego bezpieczeństwa prawnego lub oryginalny styl czcionki z referencji, jeśli model jest wyłącznie na własny użytek).
2. **Tekstura / materiał soczewki (`RayGun_Energy_Neon`):**
   * Jeśli nie używasz czystego, jednolitego `Neon` w Roblox, możesz nałożyć na soczewkę teksturę z głębokim szmaragdowo-zielonym gradientem od ciemnych krawędzi ku jasnemu, niemal białemu centrum z ostrym, komiksowym półksiężycem odblasku.

#### Krok 8: Finalizacja i eksport do Roblox
1. Upewnij się, że środek tylnego uchwytu leży dokładnie w punkcie `(0, 0, 0)` i wykonaj `Ctrl + A` -> **Apply All Transforms** (Location, Rotation, Scale).
2. Dla `RayGun_Body` i `RayGun_Energy_Neon` przelicz normalne na zewnątrz (`Shift + N`), usuń duplikaty wierzchołków (`Merge by Distance`) i sprawdź budżet trójkątów (cel: **1 600 – 3 200 tris** bez obrysu).
3. Włącz triangulację przy eksporcie i wyeksportuj zestaw jako **`.fbx`** (lub `.glb`):
   * `Selected Objects`: zaznaczone
   * `Apply Scalings`: `FBX Units Scale`
   * `Geometry -> Smoothing`: `Face` lub `Edge`
   * `Path Mode`: `Copy` + `Embed Textures`.

---

### CHECKLISTA WERYFIKACYJNA (SPRAWDŹ PRZED ZAKOŃCZENIEM)
- [ ] Model jest wyprostowany poziomo (wylot soczewki skierowany w przód `-Y`, uchwyty w dół `-Z`, punkt Origin w środku tylnej rękojeści).
- [ ] Odwzorowano wszystkie charakterystyczne detale ze zdjęcia: grubą turkusową lufę z podwójnymi rurkami bocznymi, żebrowany ciemny kołnierz przedni z wielką zieloną soczewką, świecący pasek wskaźnika mocy za lufą, tylny bębnowy moduł z bocznymi rdzeniami, spiczasty żebrowany ogon oraz dwa wyprofilowane uchwyty.
- [ ] Elementy świecące (`RayGun_Energy_Neon`) są wydzielone jako osobny obiekt pod materiał `Neon` w Roblox Studio.
- [ ] Łączna liczba trójkątów mieści się w limicie **1 600 – 3 200 tris** (bez obrysu), skale to `(1, 1, 1)`, a normalne są poprawne.
