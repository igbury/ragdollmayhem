### ROLA I CEL
Jesteś ekspertem 3D Hard-Surface / Aircraft Artist oraz programistą Blender Python API (`bpy`) specjalizującym się w nowoczesnych samolotach bojowych do gry Roblox. Twoim zadaniem jest stworzenie w Blenderze zoptymalizowanego, pełnego detali modelu 3D **ciężkiego myśliwca stealth 5. generacji w układzie kaczki (canard-delta stealth fighter – J-20)** na podstawie dostarczonych obrazów referencyjnych, w **stylu komiksowym (stylized comic / cel-shaded)**, w pełni gotowego do importu i animacji w Roblox Studio. **WAŻNE: Wymodeluj pusty samolot w pozycji poziomej (bez sylwetki pilota w kabinie oraz bez smug kondensacyjnych z referencji; zastąp lub pomiń realne znaki rozpoznawcze sił powietrznych na skrzydłach i statecznikach).**

---

### ZAŁOŻENIA TECHNICZNE I STYLISTYCZNE

1. **Budżet geometrii i limity Roblox Studio:**
   * **Bezwzględny limit na pojedynczy `MeshPart`:** każdy oddzielny obiekt w pliku eksportu powinien mieć **poniżej 8 000 tris** (bezpieczny zapas względem limitu 10 000 tris w Roblox).
   * **Docelowy budżet całego myśliwca (wszystkie moduły łącznie):** typowo **8 000 – 14 000 tris** (bez opcjonalnego obrysu; z obrysem maksymalnie **18 000 tris**).
   * Brak modyfikatorów `Subdivision Surface`. Okrągłe elementy buduj oszczędnie:
     * Dysze dwóch silników odrzutowych: cylindry **16–18 wierzchołków**.
     * Kopułka czujnika optycznego (EOTS) pod nosem i koła podwozia (jeśli dodajesz): **10–14 wierzchołków**.
   * Ostre krawędzie stealth oraz miękkie załamania uzyskuj przez 1-segmentowy `Bevel` (chamfer), `Shade Auto Smooth` (kąt ~35°–42°) oraz ręczne `Mark Sharp` na krawędziach natarcia skrzydeł, wlotach DSI i załamaniach kadłuba. Usuwaj niewidoczne ściany wewnętrzne.

2. **Skala, pozycja i punkty obrotu (Pivots pod skrypty lotu w Roblox):**
   * Jednostki w Blenderze: metry (1 m ≈ 3,57 studów w Roblox).
   * Docelowe wymiary rzeczywiste (dopasowane do skali awatara R15 w jednomiejscowej kabinie):
     * Długość całkowita: **20,4 m**.
     * Rozpiętość skrzydeł głównych: **13,0 m**; rozpiętość przednich usterzeń (canardów): **5,6 m**; wysokość do szczytu stateczników: **4,4 m**.
   * **Pozycja i orientacja:**
     * Samolot ustaw idealnie poziomo (oś `Z` w górę, ostry dziób skierowany w stronę osi **`-Y`**).
     * Jeśli modelujesz wersję w locie (bez podwozia, zgodnie z referencjami): punkt Origin ustaw na `(0, 0, 0)` w środku kadłuba. Jeśli dodajesz chowane podwozie: koła muszą dotykać `Z = 0`.
   * **Kluczowe punkty Origin (Pivot) pod animację powierzchni sterowych (`Motor6D` / `HingeConstraint`):**
     * Kadłub główny, skrzydła, kabina: `(0, 0, 0)`.
     * `Jet_Canard_L` i `Jet_Canard_R` (ruchome przednie skrzydełka): Origin dokładnie na **osi obrotu czopa mocującego przy kadłubie** (obrót wokół osi `X`).
     * `Jet_Rudder_L` i `Jet_Rudder_R` (całkowicie ruchome, pochylone stateczniki pionowe): Origin dokładnie w **osi obrotu u podstawy statecznika** (pochylonej zgodnie z kątem statecznika).
     * `Jet_Canopy` (otwierana owiewka kabiny): Origin na **tylnym zawiasie owiewki**.

3. **Styl komiksowy (Comic / Stylized Stealth) i dwukolorowy kamuflaż:**
   * **Przerysowana ostrość stealth (chunky sci-fi stealth):** Podkreśl agresywne, wielopłaszczyznowe załamania dziobu (chine lines), grube krawędzie natarcia skrzydeł i przednich canardów, masywne wloty bezrozdzielaczowe (DSI) oraz wyraźne, grube płatki dysz wylotowych.
   * **Paleta barw (inspirowana drugą referencją):**
     * Górna powierzchnia kadłuba i skrzydeł: dwutonowy, cyfrowo-plamisty kamuflaż stealth składający się z **średniej stalowej szarości (`#6E7782`)** oraz **ciemniejszej grafitowej szarości (`#434A54`)** o czystych, graficznych granicach plam.
     * Krawędzie natarcia skrzydeł, canardów, stateczników, obramowanie wlotów powietrza oraz dolna powierzchnia kadłuba: **jasny, chłodny jasnoszary pasek stealth (`#B4BDC7`)**, który nadaje samolotowi niezwykle czytelną sylwetkę w powietrzu!
     * Dysze silników i wnętrza wlotów: ciemny antracyt (`#20242B`) z metalicznymi przetarciami.
     * Owiewka kabiny: lekko przydymione, złocisto-błękitne szkło stealth z ostrym białym odblaskiem komiksowym.
   * **Kreska komiksowa (Inking):** Wyraźne ciemnografitowe linie podziałów ząbkowanych klap komór uzbrojenia (pod spodem i po bokach kadłuba), klap serwisowych, lotek oraz opcjonalny obrys **Inverted Hull**.

4. **Modularność (obiekty w jednym pliku eksportu pod Roblox):**
   * `Jet_Fuselage_Wings` (główny kadłub stealth, dziób z załamaniami, wloty DSI, skrzydła delta, dolne płetwy podogonowe – kolizja `Hull`)
   * `Jet_Canard_L`, `Jet_Canard_R` (lewe i prawe przednie usterzenie wysokości – ruchome pivoty!)
   * `Jet_Rudder_L`, `Jet_Rudder_R` (lewy i prawy pochylony statecznik pionowy – ruchome pivoty!)
   * `Jet_Cockpit_Interior` (uproszczony, pusty kokpit jednomiejscowy z fotelem wyrzucanym, drążkiem po prawej stronie i szerokim ekranem – gotowy pod `VehicleSeat`)
   * `Jet_Canopy_Glass` i `Jet_Canopy_Frame` (kroplowa owiewka z charakterystycznym łukowym wzmocnieniem w środku – otwierany pivot!)
   * `Jet_Engines_Nozzles` (dwie dysze odrzutowe z ruchomymi płatkami zbieżno-rozbieżnymi)
   * `Jet_Afterburner_Neon` (świecące wnętrza dysz i pierścienie dopalaczy pod materiał `Neon` w Roblox)
   * `Jet_Details_Lights` (podnosowa głowica EOTS, rurki Pitota, światła pozycyjne na końcówkach skrzydeł pod `Neon`)
   * `Jet_Outline` (opcjonalny czarny obrys komiksowy `Inverted Hull` – osobno dla głównej bryły oraz ruchomych powierzchni sterowych).

---

### INSTRUKCJA KROK PO KROKU

#### Krok 1: Przygotowanie sceny i symetrii
1. Wyczyść scenę, ustaw jednostki metryczne (`metric`, scale `1.0`) i utwórz kolekcję `StealthFighter_J20_Comic`.
2. Modeluj cały kadłub, wloty, skrzydła, usterzenie i silniki w idealnej symetrii z aktywnym modyfikatorem `Mirror` (oś `X`, `Clipping = True`). Zaaplikuj go dopiero przed rozdzieleniem ruchomych powierzchni (`Canard_L/R`, `Rudder_L/R`) oraz teksturowaniem asymetrycznego kamuflażu.

#### Krok 2: Dziób stealth, wloty powietrza DSI i kadłub główny (`Jet_Fuselage_Wings`)
1. **Dziób i przekrój stealth:**
   * Wymodeluj długi, spłaszczony, agresywnie zaostrzony dziób o diamentowym przekroju z wyraźną, ostrą boczną krawędzią załamania (chine line), która ciągnie się płynnie wzdłuż całego przedniego kadłuba.
   * Pod spodem dziobu (tuż przed przednią komorą podwozia) wbuduj charakterystyczną, małą, fasetowaną **osłonę elektrooptycznego systemu celowniczego (EOTS)** z płaskimi, szafirowymi szybkami (widoczną wyraźnie pod nosem na pierwszej referencji).
2. **Wloty powietrza DSI (Diverterless Supersonic Inlet):**
   * Po obu bokach kadłuba (za kabiną, tuż pod przednimi skrzydełkami canard) wymodeluj kanciaste, skośne (pochylone do przodu i na zewnątrz) kanały wlotowe powietrza.
   * Wewnątrz każdego wlotu ukształtuj charakterystyczny, wypukły stożek/garb (DSI bump) bez szczeliny odgraniczającej od kadłuba, z ciemnym, cofniętym kanałem wlotowym.
3. **Środkowy i tylny kadłub (Komory uzbrojenia):**
   * Ukształtuj szeroki, spłaszczony kadłub z wyraźnie zaznaczonym tunelem pomiędzy dwoma gondolami silników na grzbiecie oraz płaskim spodem z zarysowanymi na teksturze (lub płytkim wcięciem) ząbkowanymi pokrywami głównej i bocznych komór uzbrojenia.

#### Krok 3: Skrzydła główne delta, przednie canardy i usterzenie ogonowe
1. **Skrzydła główne (`Jet_Fuselage_Wings`):**
   * Wyprowadź szerokie, przycięte skrzydła w układzie delta (wyraźny skos krawędzi natarcia ok. 45°–50°, ścięte końcówki skrzydeł z małymi owiewkami świateł pozycyjnych oraz lekkie załamanie krawędzi spływu).
   * Nadaj skrzydłom czytelny profil lotniczy o pogrubionej krawędzi natarcia (`Bevel` 1 segment), aby jasnoszary pasek stealth na krawędziach wyglądał ostro i komiksowo.
2. **Przednie usterzenie – Canardy (`Jet_Canard_L`, `Jet_Canard_R`):**
   * Tuż przed skrzydłami głównymi (na wysokości górnej krawędzi wlotów powietrza DSI) wymodeluj parę mniejszych, ostro ściętych, trapezowych skrzydełek przednich (canardów) o wyraźnym dodatnim wzniosie (lekko uniesione ku górze, zgodnie z drugą referencją).
   * Wydziel lewy i prawy canard jako osobne obiekty z punktem Origin dokładnie na osi ich obrotowego mocowania przy kadłubie!
3. **Pochylone stateczniki pionowe i dolne płetwy (`Jet_Rudder_L`, `Jet_Rudder_R`):**
   * Na tylnej części kadłuba (po obu stronach dysz silników) wymodeluj **dwa mocno rozchylone na zewnątrz (ok. 25°–30° od pionu), ścięte stateczniki pionowe** (całkowicie ruchome usterzenie kierunku). Ustaw ich punkty Origin na pochylonych osiach u podstawy.
   * Pod tylną częścią kadłuba (poniżej silników, na zewnątrz dysz) dodaj **dwie krótsze, mocno rozchylone w dół płetwy ustateczniające (ventral fins)** – wyraźnie widoczne na pierwszym zdjęciu referencyjnym!

#### Krok 4: Dysze dwóch silników odrzutowych (`Jet_Engines_Nozzles`, `Jet_Afterburner_Neon`)
1. Z tyłu kadłuba wymodeluj dwie blisko osadzone, cylindryczne gondole silników zakończone charakterystycznymi, lekko ząbkowanymi/segmentowanymi **dyszami wylotowymi** (cylindry 16 wierzchołków z wyraźnymi, fazowanymi podziałami na 12–16 płatków dyszy).
2. Wewnątrz obu dysz umieść cofnięty stożek turbiny oraz pierścień świetlny dopalacza, wydzielony do obiektu `Jet_Afterburner_Neon` (w Roblox pod materiał `Neon`, kolor niebiesko-biały lub pomarańczowo-złoty).

#### Krok 5: Kroplowa owiewka i pusty kokpit (`Jet_Canopy_Glass`, `Jet_Canopy_Frame`, `Jet_Cockpit_Interior`)
1. **Owiewka kabiny:**
   * Na przednim grzbiecie kadłuba wymodeluj niską, aerodynamiczną, kroplową osłonę kabiny z wyraźnym, ciemnym obramowaniem bazowym (`Jet_Canopy_Frame`) oraz **charakterystycznym łukowym żebrem wzmacniającym (canopy bow)** przebiegającym poprzecznie przez środek szklanej kopuły (kluczowy detal tej maszyny!).
   * Szybę wydziel do `Jet_Canopy_Glass`, a punkt Origin owiewki ustaw na tylnym zawiasie.
2. **Puste wnętrze (`Jet_Cockpit_Interior`):**
   * Wymodeluj lekką (ok. 400–600 tris) skorupę jednomiejscowej kabiny: ciemną wannę kokpitu, pochylony **fotel wyrzucany (pusty – bez pilota)**, szeroki, jednoczęściowy wyświetlacz panoramiczny na tablicy przyrządów, przezroczystą szybkę celownika HUD oraz boczny drążek sterowy po prawej stronie.

#### Krok 6: Komiksowy obrys – Inverted Hull (`Jet_Outline`) [Opcjonalnie]
1. Zduplikuj główny kadłub ze skrzydłami (`Jet_Fuselage_Wings`), a także osobno ruchome `Jet_Canard_L/R` i `Jet_Rudder_L/R` (zachowując ich punkty Origin!). **Pomiń** przezroczystą owiewkę, dysze świetlne i drobne czujniki.
2. Zastosuj modyfikator `Solidify` (`Thickness`: `-0.03` do `-0.04 m`, `Flip Normals = True`), zaaplikuj i usuń wewnętrzną warstwę poligonów.
3. Przypisz matowy czarny materiał (`#0D1014`, w Roblox `DoubleSided = false`).

#### Krok 7: UV Mapping i teksturowanie (Styl komiksowy – 2 Atlasy)
1. **`Tex_Jet_Airframe` (`1024×1024 px`, PNG) – Kadłub, skrzydła, canardy, stateczniki:**
   * Rozwiń z widoku z góry i z dołu, zapewniając wysoką ostrość na grzbiecie i skrzydłach.
   * **Kamuflaż stealth:** Na górnej powierzchni namaluj wyraźny, dwukolorowy kamuflaż (średni szary + ciemniejszy grafitowy) o ostrych, falisto-kanciastych granicach plam (bez rozmycia).
   * **Jasne krawędzie (signature look):** Wzdłuż wszystkich krawędzi natarcia skrzydeł, przednich canardów, stateczników, obramowań wlotów powietrza oraz pokryw komór uzbrojenia namaluj szeroki, czysty **jasnoszary pas stealth (`#B4BDC7`)**.
   * **Kreska komiksowa (Inking):** Wyraźne czarne linie na ząbkowanych klapach komór uzbrojenia, panelach serwisowych, lotkach, żaluzjach na grzbiecie (wyrzutnie flar/chaff) oraz ostre, jasne rozjaśnienia krawędziowe (edge highlights) na grzbiecie nosa.
   * **Bezpieczeństwo IP:** Pomiń realne znaki rozpoznawcze i numery seryjne (możesz opcjonalnie umieścić fikcyjny, prosty geometryczny emblemat lub oznaczenie `X-20` na statecznikach).
2. **`Tex_Jet_Details` (`512×512 px`, PNG):**
   * Metaliczne, ciemnografitowe płatki dysz silników z komiksowym cieniowaniem, wnętrze kokpitu z podświetlonym ekranem MFD oraz niebiesko-fioletowy odblask na szybkach głowicy EOTS.

#### Krok 8: Finalizacja i eksport do Roblox
1. Dla obiektów statycznych (`Jet_Fuselage_Wings`, `Jet_Cockpit_Interior`, `Jet_Engines_Nozzles`) wykonaj `Ctrl + A` -> **Apply All Transforms**. Dla ruchomych powierzchni (`Jet_Canard_L/R`, `Jet_Rudder_L/R`, `Jet_Canopy_*`) wykonaj **wyłącznie** `Apply Rotation & Scale`, zachowując ich punkty Origin dokładnie w osiach obrotu!
2. Przelicz normalne na zewnątrz (`Shift + N`) dla wszystkich obiektów (poza `*_Outline`), usuń duplikaty wierzchołków (`Merge by Distance`) i sprawdź budżet trójkątów (każdy pojedynczy `MeshPart` < 8 000 tris).
3. Włącz triangulację przy eksporcie i wyeksportuj cały myśliwiec jako **`.fbx`** (lub `.glb`):
   * `Selected Objects`: zaznaczone
   * `Apply Scalings`: `FBX Units Scale`
   * `Geometry -> Smoothing`: `Face` lub `Edge`
   * `Path Mode`: `Copy` + `Embed Textures`.

---

### CHECKLISTA WERYFIKACYJNA (SPRAWDŹ PRZED ZAKOŃCZENIEM)
- [ ] Odwzorowano pełny układ aerodynamiczny ze zdjęć: dziób stealth z bocznymi krawędziami (chine) i sensorem EOTS pod spodem, bezrozdzielaczowe wloty powietrza DSI, ruchome przednie canardy z dodatnim wzniosem, skrzydła delta, dwa mocno rozchylone stateczniki pionowe oraz dwie dolne płetwy podogonowe.
- [ ] Owiewka kabiny posiada charakterystyczne łukowe wzmocnienie poprzeczne, a kokpit w środku jest pusty (bez sylwetki pilota) i gotowy pod `VehicleSeat`.
- [ ] Zachowano charakterystyczne malowanie: dwukolorowy szary kamuflaż plamisty na górze oraz kontrastowe, jasnoszare pasy wzdłuż krawędzi natarcia skrzydeł, canardów i wlotów (bez realnych oznaczeń wojskowych i bez smug kondensacyjnych).
- [ ] Ruchome powierzchnie (`Canard_L/R`, `Rudder_L/R`, `Canopy`) są osobnymi obiektami z punktami Origin dokładnie na swoich osiach obrotu.
- [ ] Całość mieści się w limicie **8 000 – 14 000 tris** (bez obrysu), pojedyncze obiekty < 8 000 tris, a dziób skierowany jest w stronę `-Y`.
