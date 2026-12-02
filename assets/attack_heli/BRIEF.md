### ROLA I CEL
Jesteś ekspertem 3D Hard-Surface / Aircraft Artist oraz programistą Blender Python API (`bpy`) specjalizującym się w pojazdach lotniczych do gry Roblox. Twoim zadaniem jest stworzenie w Blenderze zoptymalizowanego, pełnego detali modelu 3D **śmigłowca szturmowego (w układzie AH-64 Apache bez radaru nadwirnikowego)** na podstawie dostarczonych obrazów referencyjnych, w **stylu komiksowym (stylized comic / cel-shaded)**, w pełni gotowego do importu i animacji w Roblox Studio. **WAŻNE: Wymodeluj wyłącznie pusty śmigłowiec w pozycji spoczynkowej na kołach (`Z = 0`) – pomiń sylwetki pilotów w kabinie (fotele muszą być puste pod awatary Roblox) oraz zastąp lub pomiń realne napisy armijne na belce ogonowej.**

---

### ZAŁOŻENIA TECHNICZNE I STYLISTYCZNE

1. **Budżet geometrii i limity Roblox Studio:**
   * **Bezwzględny limit na pojedynczy `MeshPart`:** każdy oddzielny obiekt w pliku eksportu musi mieć **poniżej 8 000 tris** (bezpieczny zapas względem limitu 10 000 tris w Roblox).
   * **Docelowy budżet całego śmigłowca (wszystkie moduły łącznie):** **12 000 – 18 000 tris** (bez opcjonalnego obrysu; z obrysem maksymalnie **23 000 tris**).
   * Brak modyfikatorów `Subdivision Surface`. Okrągłe elementy buduj oszczędnie:
     * Gondole silników, koła główne i zasobniki rakietowe: **16–18 wierzchołków**.
     * Głowica optyczna na nosie i pociski kierowane: **10–14 wierzchołków**.
     * Lufa działka, golenie podwozia, anteny, przecinaki lin: **6–8 wierzchołków**.
   * Miękkie, czytelne krawędzie uzyskuj wyłącznie przez 1-segmentowy `Bevel` (chamfer) oraz `Shade Auto Smooth` (kąt ~35°–42°). Usuwaj wszystkie niewidoczne ściany na stykach.

2. **Skala, pozycja i punkty obrotu (Pivots pod skrypty lotu w Roblox):**
   * Jednostki w Blenderze: metry (1 m ≈ 3,57 studów w Roblox).
   * Docelowe wymiary rzeczywiste (dopasowane do skali awatara R15 w dwuosobowej kabinie):
     * Długość samego kadłuba (od głowicy nosowej po koniec ogona): **15,0 m**.
     * Średnica wirnika głównego: **14,6 m**; rozpiętość skrzydełek (pylonów uzbrojenia): **5,2 m**; wysokość do szczytu statecznika/wirnika: **4,1 m**.
   * **Pozycja:** Wszystkie 3 koła podwozia (dwa główne z przodu i kółko ogonowe) muszą spoczywać równo na płaszczyźnie **`Z = 0`** (nie kopiuj zwisającego w locie podwozia ze zdjęć!).
   * **Orientacja:** Oś `Z` w górę, nos śmigłowca skierowany w stronę osi **`-Y`**.
   * **Kluczowe punkty Origin (Pivot) pod animację (`Motor6D` / `HingeConstraint`):**
     * Kadłub, skrzydełka, uzbrojenie, kabina, podwozie: `(0, 0, 0)` na poziomie gruntu pod środkiem ciężkości maszyny.
     * `Heli_MainRotor`: Origin dokładnie na **pionowej osi wału wirnika głównego** `(0, Y_mast, Z_mast)` (obrót wokół osi `Z`).
     * `Heli_TailRotor`: Origin dokładnie w **środku piasty wirnika ogonowego** po lewej stronie statecznika (obrót wokół osi `X`).
     * `Heli_ChinGun`: Origin dokładnie na **przegubie zawieszenia działka pod nosem** (obrót w poziomie i pionie).
     * `Heli_NoseTADS`: Origin dokładnie w **osi obrotu głowicy optycznej na nosie**.

3. **Styl komiksowy (Comic / Stylized Military):**
   * **Przerysowana czytelność (chunky hard-surface):** Kanciasta, fasetowana sylwetka śmigłowca idealnie pasuje do komiksu – lekko pogrub ramy płaskich szyb kabiny, krawędzie bocznych zasobników awioniki, golenie podwozia, lufę działka oraz łopaty wirników, aby bryła była wyrazista z dużej odległości w powietrzu.
   * **Paleta barw (czysta, komiksowa, bez fotorealistycznego szumu):**
     * Główny lakier kadłuba, gondol i pylonów: matowa, lekko ciepła wojskowa oliwkowo-brązowa zieleń (`#4E523B`) z chłodniejszym, ciemnym cel-shadingiem (`#2F3324`).
     * Łopaty wirników, opony, lufa działka, wloty powietrza, wyrzutnie pocisków, ramy okienne: głęboki antracyt/grafit (`#22262C`), a nie czysta czerń `#000000`, aby czarne linie komiksowe pozostały czytelne.
     * Szyby kabiny i soczewki głowicy nosowej: przyciemniony błękitno-granatowy odcień z ostrymi, ukośnymi białymi pasami komiksowego połysku.
   * **Kreska komiksowa (Inking):** Wyraźne czarne linie podziałów blach poszycia, klap serwisowych, kratki wylotów spalin, stylizowane nity, lekki graficzny ślad sadzy za wylotami silników oraz opcjonalny obrys zewnętrzny **Inverted Hull**.

4. **Modularność (obiekty w jednym pliku eksportu pod Roblox):**
   * `Heli_Fuselage` (kadłub, boczne komory awioniki EFAB, gondole silników z tłumikami spalin, belka ogonowa, statecznik pionowy i poziomy – kolizja `Hull`)
   * `Heli_Cockpit_Interior` (uproszczone, puste, schodkowe wnętrze dwuosobowe: 2 fotele w układzie tandem, konsole, drążki – gotowe pod `VehicleSeat` i `Seat` w Roblox)
   * `Heli_Canopy_Glass` (płaskie, kanciaste szyby kabiny jako osobny obiekt pod półprzezroczystość)
   * `Heli_Wings_Pylons` (krótkie, skośne skrzydełka boczne z 4 pylonami podwieszeń)
   * `Heli_Weapons_Pods` (cylindryczne wyrzutnie rakiet niekierowanych oraz czteroprowadnicowe belki z pociskami kierowanymi – osobny obiekt ułatwiający ukrywanie/odpalanie uzbrojenia)
   * `Heli_LandingGear` (dwie przednie golenie z kołami oraz tylne kółko ogonowe)
   * `Heli_MainRotor` (głowica piasty bez radaru + 4 długie łopaty – ruchomy pivot!)
   * `Heli_TailRotor` (piasta + 4 łopaty w układzie nożycowym „X” – ruchomy pivot!)
   * `Heli_ChinGun` (podkadłubowe działko automatyczne 30 mm – ruchomy pivot!)
   * `Heli_NoseTADS` (nosowa głowica celowniczo-obserwacyjna – ruchomy pivot!)
   * `Heli_Details_Lights` (antena na stateczniku, przecinaki lin, sondy pomiarowe, uchwyty, światła nawigacyjne pod `Neon`)
   * `Heli_Outline` (opcjonalny czarny obrys komiksowy `Inverted Hull` wyłącznie dla statycznego kadłuba, gondol i skrzydełek – bez wirników!).

---

### INSTRUKCJA KROK PO KROKU

#### Krok 1: Przygotowanie sceny i symetrii
1. Wyczyść scenę, ustaw jednostki metryczne (`metric`, scale `1.0`) i utwórz kolekcję `AttackHeli_Comic_Roblox`.
2. Główne elementy kadłuba, gondol, skrzydełek, uzbrojenia i podwozia głównego modeluj z aktywnym modyfikatorem `Mirror` (oś `X`, `Clipping = True`). Zaaplikuj go przed dodaniem elementów asymetrycznych (wirnik ogonowy po lewej stronie, asymetryczne wzierniki i czujniki).

#### Krok 2: Kadłub główny, boczne komory awioniki i belka ogonowa (`Heli_Fuselage`)
1. **Przedni i środkowy kadłub:**
   * Wymodeluj smukły, agresywnie kanciasty kadłub o trapezoidalnym przekroju (wąska góra w strefie kabiny, znacznie szersza, masywna podstawa).
   * Wzdłuż obu dolnych boków przedniej i środkowej części kadłuba ukształtuj charakterystyczne, długie, wielopłaszczyznowe **komory awioniki (EFAB)** z wyraźnymi, fazowanymi krawędziami i płytkimi wnękami klap inspekcyjnych.
2. **Belka ogonowa i usterzenie:**
   * Od tylnej części kadłuba wyprowadź długą, zwężającą się belkę ogonową o lekko owalno-kanciastym przekroju (ze wzmacniającymi żebrami/uchwytami i płetwą grzbietową pod wał napędowy).
   * Na końcu belki wymodeluj wysoki, wyraźnie pochylony do tyłu **statecznik pionowy** (z pogrubioną krawędzią natarcia i zgrubieniem przekładni kątowej u szczytu).
   * Nisko, tuż u podstawy statecznika pionowego (jak na referencjach), umieść masywny, prosty **statecznik poziomy** (jednolita powierzchnia sterowa o przekroju profilu lotniczego).

#### Krok 3: Dwie boczne gondole silników (`Heli_Fuselage`)
1. Wysoko po obu stronach środkowej części kadłuba (za tylną kabiną, dokładnie nad nasadą skrzydełek) wymodeluj dwie masywne, cylindryczno-kanciaste **gondole turbinowych silników**:
   * **Przód gondoli:** okrągły, cofnięty wlot powietrza (cylinder 16 wierzchołków) z grubą, zaokrągloną krawędzią i centralnym stożkiem/kopułką w środku.
   * **Środek i tył gondoli:** kanciasta, poszerzona obudowa z charakterystycznym, bocznym, prostokątnym **tłumikiem promieniowania podczerwonego (wylotem spalin)** skierowanym na zewnątrz i lekko do tyłu (ciemna, cofnięta wnęka z poziomymi żebrami).

#### Krok 4: Kanciasta kabina tandem i płaskie szyby (`Heli_Cockpit_Interior`, `Heli_Canopy_Glass`)
1. **Rama kabiny (`Heli_Fuselage`) i szyby (`Heli_Canopy_Glass`):**
   * Zbuduj charakterystyczną, całkowicie **płaskościenną (fasetowaną) osłonę kabiny** – bez żadnych wypukłych bąbli! Składa się ona z ostrych, płaskich paneli przednich, bocznych i górnych, rozdzielonych grubymi, ciemnymi ramami konstrukcyjnymi.
   * Zaznacz wyraźny **układ schodkowy (tandem)**: przednia część dla strzelca jest niższa, a tylna dla pilota wyraźnie podniesiona, dając mu widok ponad głową strzelca.
   * Wydziel wszystkie płaskie szyby do osobnego obiektu `Heli_Canopy_Glass` (lekko cofnięte w ramy).
2. **Puste wnętrze (`Heli_Cockpit_Interior`):**
   * Wymodeluj lekką (ok. 500–700 tris) skorupę dwuosobowej kabiny z wyraźną przegrodą pancerną między przednim a tylnym stanowiskiem, dwoma stylizowanymi fotelami pancernymi (**puste – bez postaci pilotów**), kanciastymi tablicami przyrządów z zielonymi ekranami MFD i drążkami sterowymi.

#### Krok 5: Skrzydełka boczne i podwieszone uzbrojenie (`Heli_Wings_Pylons`, `Heli_Weapons_Pods`)
1. **Skrzydełka (`Heli_Wings_Pylons`):**
   * Z obu boków środkowego kadłuba (poniżej gondol silników) wyprowadź krótkie, grube, lekko opadające w dół skrzydełka o skośnej krawędzi natarcia.
   * Pod każdym skrzydełkiem zawieś po **2 masywne pylony** (wewnętrzny i zewnętrzny) z fazowanymi krawędziami.
2. **Uzbrojenie (`Heli_Weapons_Pods`):**
   * **Wyrzutnie rakiet niekierowanych (2 szt. – po jednej na stronę):** cylindryczne zasobniki (16 wierzchołków, długość ok. `1,8 m`, średnica `0,42 m`) z wyraźnymi opaskami wzmacniającymi. **OPTYMALIZACJA:** Nie modeluj 19 głębokich otworów 3D w każdej wyrzutni! Zastosuj płaską, lekko cofniętą przednią tarczę i namaluj wyraźny, kontrastowy wzór 19 ciemnych otworów rakietowych (z wystającymi głowicami) na teksturze.
   * **Pociski przeciwpancerne (8 szt. – po 4 na stronę):** pod każdym skrzydełkiem wymodeluj charakterystyczny czteroprowadnicowy wieszak (układ 2 × 2) z **4 smukłymi pociskami kierowanymi** (cylindry 8–10-kątne z zaokrąglonym noskiem optycznym, 4 cienkimi statecznikami przednimi i 4 tylnymi, ciemny korpus z żółtym paskiem bojowym na teksturze).

#### Krok 6: Nosowa głowica optyczna i działko 30 mm (`Heli_NoseTADS`, `Heli_ChinGun`)
1. **Głowica optyczna (`Heli_NoseTADS`):**
   * Na samym czubku nosa wymodeluj charakterystyczny, dwupoziomowy moduł sensorów (TADS/PNVS):
     * Dolna, większa, zaokrąglono-kanciasta głowica podzielona asymetrycznie na dwie komory optyczne (duży ciemny okrągły obiektyw po jednej stronie i podwójne pionowe szybki po drugiej).
     * Mniejsza, kompaktowa kopułka noktowizora (PNVS) osadzona bezpośrednio nad dolną głowicą.
   * Ustaw Origin w osi obrotu modułu.
2. **Podkadłubowe działko 30 mm (`Heli_ChinGun`):**
   * Bezpośrednio pod przednią częścią kabiny (pomiędzy goleniami głównego podwozia) wymodeluj kanciastą podstawę obrotową, korpus zamka z dwoma bocznymi podajnikami/uchwytami i długą, prostą lufę (cylinder 8-kątny, długość ok. `1,5 m`) zakończoną prostym, pogrubionym tłumikiem płomienia.
   * Ustaw Origin dokładnie na przegubie mocowania pod kadłubem.

#### Krok 7: Podwozie kołowe w pozycji postojowej (`Heli_LandingGear`)
1. **Podwozie główne (2 szt.):** Z boków przedniego kadłuba wyprowadź po obu stronach masywne, ukośnie skierowane w przód i w dół golenie główne z dodatkowymi skośnymi zastrzałami amortyzatorów. Na końcach osadź szerokie, stylizowane opony (cylindry **18 wierzchołków**, wyraźna felga z piastą, lekki `Bevel`) dotykające dokładnie `Z = 0`.
2. **Kółko ogonowe (1 szt.):** Pod samym końcem belki ogonowej (tuż za statecznikiem poziomym) wymodeluj krótką, wygiętą do tyłu goleń z małym, zwrotnym kółkiem (14 wierzchołków) również dotykającym dokładnie `Z = 0`.

#### Krok 8: Wirnik główny i nożycowy wirnik ogonowy (`Heli_MainRotor`, `Heli_TailRotor`)
1. **Wirnik główny (`Heli_MainRotor`):**
   * Nad środkiem kadłuba wymodeluj solidny, krótki wał z kanciastą, bogato uformowaną **4-ramienną głowicą wirnika** (masywne okucia przegubów, drążki sterujące i płaski kapturek na samym szczycie – **bez kopuły radaru Longbow**, zgodnie ze zdjęciami!).
   * Wyprowadź **4 długie, proste, lekko wygięte w dół (zwis grawitacyjny ok. 1°–2°) łopaty** (prosty profil lotniczy o grubości ok. `0,07 m` i szerokości `0,52 m`, ze ściętymi końcówkami).
   * Ustaw Origin dokładnie na pionowej osi obrotu wału!
2. **Wirnik ogonowy w układzie nożycowym „X” (`Heli_TailRotor`):**
   * Po **lewej stronie** górnej części statecznika pionowego wymodeluj piastę napędową i **4 łopaty ułożone w dwóch przesuniętych względem siebie parach pod kątem nożycowym ok. 60° / 120°** (charakterystyczny kształt wydłużonej litery „X”, a NIE zwykły krzyż 90° – kluczowy detal tej maszyny!).
   * Ustaw Origin dokładnie na osi obrotu wału wirnika ogonowego (`X`).

#### Krok 9: Drobne detale i światła nawigacyjne (`Heli_Details_Lights`)
1. **Detale militarne:**
   * **Przecinaki lin (Wire Cutters):** Dwie wyraźne, ostre, kanciaste płetwy – jedna na szczycie ramy kabiny przed wirnikiem, druga pod spodem kadłuba przed działkiem.
   * **Anteny i czujniki:** Wysoka, lekko pogrubiona antena prętowa na szczycie statecznika pionowego (6-kątny stożek, min. grubość `0,02 m`), dwie charakterystyczne, wygięte sondy ciśnienia (air-data probes) wystające u góry gondol silników oraz mała płetwa anteny pod tylną belką ogonową.
   * Uchwyty/stopnie dla załogi po bokach kabiny (pogrubione klamry 4-kątne).
2. **Światła (`Mat_NavLight_Neon`):** Małe, wypukłe klosze świateł pozycyjnych (czerwone na lewym skrzydełku, zielone na prawym, białe na tyle statecznika oraz czerwone światło antykolizyjne na grzbiecie/spodzie), przygotowane pod materiał `Neon` w Roblox.

#### Krok 10: Komiksowy obrys – Inverted Hull (`Heli_Outline`) [Opcjonalnie]
1. Zduplikuj wyłącznie główne, statyczne bryły sylwetkowe: `Heli_Fuselage` oraz `Heli_Wings_Pylons` (**pomiń** obracające się wirniki `Heli_MainRotor`/`Heli_TailRotor`, przezroczyste szyby, cienkie anteny i drobne pociski, aby uniknąć wizualnego bałaganu podczas lotu).
2. Zastosuj modyfikator `Solidify` (`Thickness`: `-0.03` do `-0.04 m`, `Flip Normals = True`), zaaplikuj i usuń wewnętrzną warstwę poligonów.
3. Przypisz matowy czarny materiał (`#0D1014`, w Roblox `DoubleSided = false`).

#### Krok 11: UV Mapping i teksturowanie (Styl komiksowy – 2–3 Atlasy)
1. **`Tex_Heli_Fuselage` (`1024×1024 px`, PNG):**
   * Matowa, wojskowa oliwkowo-brązowa zieleń z płaskim cel-shadingiem w załamaniach gondol i pod skrzydełkami.
   * Wyraźne, ręcznie rysowane czarne linie podziałów blach (panel lines), stylizowane nity, ciemne żaluzje i wloty chłodzenia oraz graficzny, komiksowy smugowaty ślad spalin za wylotami obu silników.
   * Zamiast realnego napisu „UNITED STATES ARMY” dodaj opcjonalnie prosty, fikcyjny ciemnoszary napis szablonowy (np. `AIR CORPS` / `042`) oraz żółto-czarne mikrooznaczenia ostrzegawcze przy wlotach silników.
2. **`Tex_Heli_GearWeapons` (`1024×1024 px`, PNG):**
   * Ciemny antracyt z jasnymi, ręcznie malowanymi rozjaśnieniami krawędzi dla łopat wirników, działka, opon i wyrzutni.
   * Przednia tarcza wyrzutni rakiet z ostrym, komiksowym wzorem 19 rur i głowic; żółte i białe paski taktyczne na pociskach przeciwpancernych; optyczny, głęboko błękitny odblask z białą kreską na obiektywach głowicy TADS.
3. **Szyby (`Heli_Canopy_Glass`):** Osobny, lekki materiał półprzezroczysty z delikatnym niebieskawym tonem (w Roblox ustaw niską `Transparency` ok. `0,35–0,5` lub teksturę z namalowanymi komiksowymi blikami w narożnikach szyb).

#### Krok 12: Finalizacja i eksport do Roblox
1. Dla wszystkich obiektów statycznych wykonaj `Ctrl + A` -> **Apply All Transforms**. Dla 4 obiektów ruchomych (`Heli_MainRotor`, `Heli_TailRotor`, `Heli_ChinGun`, `Heli_NoseTADS`) wykonaj **wyłącznie** `Apply Rotation & Scale`, zachowując ich punkty Origin dokładnie w osiach obrotu!
2. Przelicz normalne na zewnątrz (`Shift + N`) dla wszystkich obiektów (poza `Heli_Outline`), usuń duplikaty wierzchołków (`Merge by Distance`) i sprawdź budżet trójkątów (każdy pojedynczy `MeshPart` < 8 000 tris).
3. Włącz triangulację przy eksporcie i wyeksportuj cały śmigłowiec jako **`.fbx`** (lub `.glb`):
   * `Selected Objects`: zaznaczone
   * `Apply Scalings`: `FBX Units Scale`
   * `Geometry -> Smoothing`: `Face` lub `Edge`
   * `Path Mode`: `Copy` + `Embed Textures`.

---

### CHECKLISTA WERYFIKACYJNA (SPRAWDŹ PRZED ZAKOŃCZENIEM)
- [ ] Odwzorowano wszystkie ikoniczne detale ze zdjęć: płaskościenną, schodkową kabinę tandem (bez pilotów), dwupoziomową głowicę optyczną TADS/PNVS na nosie, działko 30 mm pod kadłubem, boczne zasobniki EFAB, dwie boczne gondole silników z tłumikami spalin, skrzydełka z wyrzutniami rakiet i pociskami kierowanymi oraz nisko osadzony statecznik poziomy.
- [ ] Wirnik główny ma 4 łopaty bez radaru nadwirnikowego, a wirnik ogonowy po lewej stronie statecznika ma charakterystyczny, **4-łopatowy układ nożycowy „X” (60°/120°)**.
- [ ] Wszystkie 3 koła podwozia stoją równo na poziomie gruntu `Z = 0`.
- [ ] Punkty Origin (Pivot) dla `Heli_MainRotor`, `Heli_TailRotor`, `Heli_ChinGun` i `Heli_NoseTADS` leżą idealnie na ich osiach obrotu.
- [ ] Każdy pojedynczy `MeshPart` ma poniżej **8 000 tris** (całość 12 000 – 18 000 tris bez obrysu), skale to `(1, 1, 1)`, a nos skierowany jest w stronę `-Y`.
