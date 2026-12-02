### ROLA I CEL
Jesteś ekspertem 3D Weapon / Prop Artist oraz programistą Blender Python API (`bpy`) specjalizującym się w unikalnych narzędziach (`Tool`) do gry Roblox. Twoim zadaniem jest stworzenie w **jednym wspólnym pliku Blendera (`.blend`)** zestawu **4 zoptymalizowanych modeli broni specjalnych** na podstawie dostarczonych 4 obrazów referencyjnych:
1. **Klasyczny łuk refleksyjny ze strzałą**
2. **Wyrzutnia harpuna / kotwiczki z bębnem linki (Grappler)**
3. **Zabawkowy pistolet na wodę z fioletowym zbiornikiem**
4. **Miotacz mrozu z górną turbiną (Freeze Ray)**

Wszystkie modele muszą być **odwzorowane niemal 1:1 pod względem sylwetki, proporcji i detali**, ale wykonane w spójnym **stylu komiksowym (stylized comic / cel-shaded)** i w pełni zoptymalizowane pod Roblox Studio (niski budżet trójkątów, ruchome/oddzielne podzespoły gotowe pod animacje i skrypty). **WAŻNE: Pomiń tło (basen, koło ratunkowe, drabinkę) oraz strumień wody z trzeciego zdjęcia – wymodeluj wyłącznie same bronie.**

---

### ZAŁOŻENIA TECHNICZNE, ORGANIZACJA PLIKU I STYL

1. **Organizacja jednego pliku Blendera (`.blend`):**
   * Stwórz **4 osobne, czysto nazwane kolekcje** w jednym pliku sceny:
     * `01_Bow_Recurve`
     * `02_Grappler_Harpoon`
     * `03_WaterGun_Toy`
     * `04_FreezeRay_Gun`
   * **Rozmieszczenie w scenie (Presentation Layout):** Ustaw modele w jednym rzędzie wzdłuż osi `X` w równych odstępach co **1,0 m** (`X = -1.5 m`, `-0.5 m`, `+0.5 m`, `+1.5 m`), wszystkie wycentrowane w pionie nad `Z = 0` – zapewnia to czytelny podgląd całego pakietu bez nakładania się obiektów.
   * **Normalizacja orientacji (WAŻNE!):** Na zdjęciach referencyjnych wyrzutnia harpuna i pistolet na wodę są przechylone ukośnie. W Blenderze **wyprostuj wszystkie 4 bronie idealnie do standardowej pozycji strzeleckiej**:
     * Oś `Z` skierowana w górę (górna turbina, uchwyt transportowy, górne ramię łuku u góry).
     * Kierunek strzału (grot strzały, grot harpuna, dysza pistoletu na wodę, lufa miotacza mrozu) skierowany poziomo w przód wzdłuż osi **`-Y`**.
   * **Punkty Origin (Pivot):** Główny obiekt każdej broni (`*_Body` / `Handle`) musi mieć punkt Origin dokładnie w **środku chwytu/rękojeści**. Elementy ruchome (strzała, harpun, bęben linki, wiatrak turbiny, spust) muszą mieć własne punkty Origin dokładnie w swoich osiach ruchu lub obrotu!

2. **Budżet geometrii (Roblox Handheld Tool Optimization):**
   * Brak modyfikatorów `Subdivision Surface`. Okrągłe elementy buduj oszczędnie: główne lufy, zbiornik na wodę, bęben linki i obudowa turbiny (**16–20 wierzchołków**), mniejsze rurki, linki, promień strzały i rękojeści (**8–10 wierzchołków**).
   * Miękkość i komiksowe krawędzie uzyskuj wyłącznie przez 1-segmentowy `Bevel` (chamfer) oraz `Shade Auto Smooth` (kąt ~35°–42°). Usuwaj wszystkie niewidoczne ściany na stykach.
   * **Docelowy budżet trójkątów (bez opcjonalnego obrysu `Inverted Hull`):**
     * `01_Bow_Recurve`: **700 – 1 400 tris**
     * `02_Grappler_Harpoon`: **1 800 – 3 200 tris**
     * `03_WaterGun_Toy`: **1 400 – 2 600 tris**
     * `04_FreezeRay_Gun`: **2 200 – 3 800 tris**

3. **Styl komiksowy (Comic / Stylized 1:1):**
   * **Czytelna grubość detali (chunky shapes):** Delikatnie pogrub najcieńsze elementy (cięciwę łuku, lotki strzały, druciany kabłąk miotacza mrozu oraz nity), aby nie znikały w widoku z trzeciej osoby w Roblox.
   * **Zasada czystych kolorów (bez fotorealistycznego szumu i bez `#000000`):** Używaj żywych, kontrastowych barw z płaskim cel-shadingiem, ostrymi pasmami komiksowych odblasków i ręcznie rysowaną czarną kreską (inking) na łączeniach segmentów. Dla najciemniejszych elementów (uchwyt grapplera, wąż miotacza mrozu) stosuj głęboki grafit (`#22262E`), aby czarne linie obrysu pozostały widoczne.

---

### INSTRUKCJA MODELOWANIA KROK PO KROKU (4 BRONIE W JEDNYM PLIKU)

#### Krok 1: Konfiguracja sceny i kolekcji
1. Wyczyść scenę, ustaw jednostki metryczne (`metric`, scale `1.0`) i utwórz 4 kolekcje (`01_Bow_Recurve` do `04_FreezeRay_Gun`).
2. Dla symetrycznych części pracuj z modyfikatorem `Mirror` (oś `X`), a zaaplikuj go przed dodaniem elementów asymetrycznych (np. ekran `-100` na lewym boku miotacza mrozu, boczne mocowanie bębna w grapplerze).

---

#### Krok 2: Broń 1 – Klasyczny łuk refleksyjny ze strzałą (`01_Bow_Recurve`)
*Wymiary pod awatara R15: wysokość łuku **1,15 m**, długość strzały **0,78 m**.*
*Podział na obiekty pod animację:* `Bow_Body` (łęczysko i owijka), `Bow_String` (cięciwa – osobny obiekt pod animację naciągu lub podmianę), `Bow_Arrow` (strzała – osobny obiekt/pocisk).
1. **Łęczysko (`Bow_Body`):**
   * Wymodeluj pionowy, idealnie symetryczny łuk o charakterystycznym, podwójnie wygiętym profilu refleksyjnym (kształt fali „3” z zaokrąglonymi, masywnymi gryfami/kulkami na obu końcach ramion).
   * Nadaj ramionom lekko spłaszczony, owalno-prostokątny przekrój (8–10 boków) zwężający się ku końcom.
   * Na samym środku (`(0, 0, 0)`) wymodeluj pogrubioną, ciemnobrązową **owijkę rękojeści** z dwoma jasnobrązowymi pierścieniami/opaskami na górze i dole.
   * Przy obu zakręconych końcówkach dodaj małe, ciemnobrązowe węzły/opaski mocowania cięciwy.
2. **Cięciwa (`Bow_String`):**
   * Poprowadź pogrubioną cięciwę (6-kątna linka o średnicy ok. `0,012 m`, aby była widoczna w Robloxie) między końcami ramion.
   * *Uwaga pod animację:* Zrób cięciwę albo lekko napiętą w pozycji gotowej (prosta linia lub lekkie „V” jak na zdjęciu, z 3-wierzchołkowym podziałem na środku ułatwiającym dodanie `Shape Key` / kości naciągu w Roblox).
3. **Strzała (`Bow_Arrow`):**
   * Prosty, drewniany promień (8-kątny cylinder) spoczywający poziomo na wysokości rękojeści (skierowany grotem w `-Y`).
   * **Grot:** masywny, ostro zarysowany, srebrnoszary grot trójkątny ze ściętymi zadziorami i wyraźnym środkowym grzbietem (fasetowany profil komiksowy).
   * **Lotki:** 3 promieniste (układ co 120° – w 3D wygląda znacznie lepiej niż płaskie 2D), lekko pogrubione, zaokrąglone **czerwone pióra z nacięciami i czarnymi paskami** na teksturze.

---

#### Krok 3: Broń 2 – Wyrzutnia harpuna / kotwiczki (`02_Grappler_Harpoon`)
*Wymiary pod awatara R15: długość całkowita z harpunem **0,62 m**, wysokość **0,36 m**.*
*Podział na obiekty pod animację:* `Grappler_Body` (korpus, lufa, rękojeść, przyrządy), `Grappler_Harpoon` (masywny grot kotwiczki z trzonkiem – oddzielny obiekt do wystrzeliwania!), `Grappler_Reel` (dolny bęben z nawiniętą linką – Origin w osi obrotu `X`!), `Grappler_RopeLoop` (zewnętrzna pętla żółto-pomarańczowej liny), `Grappler_Trigger` (spust).
1. **Korpus i podwójny układ lufy (`Grappler_Body`):**
   * Wymodeluj masywną, metaliczną (ciemny gunmetal) górną tubę główną (cylinder 16 wierzchołków) z lekko zwężoną, schodkową przednią nasadą wylotową, oddzieloną wyrazistym **pomarańczowo-żółtym pierścieniem/kołnierzem**.
   * Bezpośrednio pod górną lufą umieść cieńszy, równoległy dolny cylinder zakończony z przodu **dwoma małymi, ciemnymi, żebrowanymi korkami/zatyczkami** obok siebie.
   * Na górze obudowy wymodeluj kanciastą, masywną muszkę z przodu oraz blokową szczerbinkę/osłonę z tyłu, a na samym tylnym końcu korpusu dodaj wystające, okrągłe, **radełkowane pokrętło**.
   * **Rękojeść i kabłąk:** Ergonomiczny, ciemny, teksturowany chwyt pistoletowy (wycentrowany w `(0, 0, 0)`) z wyrazistym, **jaskrawopomarańczowym dolnym ochraniaczem/stopką** (ze srebrną śrubką po boku) oraz kanciastym, metalowym kabłąkiem spustowym.
2. **Gigantyczny grot harpuna (`Grappler_Harpoon`):**
   * Z przedniego wylotu lufy wyprowadź gruby metalowy trzonek (12 wierzchołków) zakończony potężnym, trójkątnym, komiksowo przerysowanym **grotem z ostrymi krawędziami i charakterystycznymi, półokrągłymi wycięciami/zadziorami (hakami)** po bokach podstawy.
3. **Dolny bęben i gruba linka (`Grappler_Reel`, `Grappler_RopeLoop`):**
   * Pod dolnym cylindrem (tuż przed kabłąkiem spustowym) zamontuj ciemny, metalowy wspornik/widełki trzymające duży, okrągły **bęben kołowrotka (`Grappler_Reel`)** (dwie boczne tarcze 16-kątne z centralną śrubą + szeroki środek z wymodelowanymi 4–5 grubymi pierścieniami nawiniętej pomarańczowo-brązowej liny).
   * Od bębna do małego kolanka pod przednią lufą poprowadź grubą, swobodnie zwisającą w kształt litery „U” **pomarańczowo-żółtą pętlę liny/przewodu (`Grappler_RopeLoop`)** (8-kątna rurka wzdłuż krzywej).

---

#### Krok 4: Broń 3 – Zabawkowy pistolet na wodę (`03_WaterGun_Toy`)
*Wymiary pod awatara R15: długość całkowita **0,46 m**, wysokość **0,22 m**.*
*Podział na obiekty pod materiał/animację:* `WaterGun_Body` (pomarańczowy plastikowy korpus, uchwyt górny, żółta dysza i nakrętka), `WaterGun_Tank` (tylny, **półprzezroczysty fioletowy zbiornik na wodę** – osobny obiekt pod materiał `Glass`/`SmoothPlastic` z `Transparency` w Roblox!), `WaterGun_Trigger` (czerwony spust przesuwny).
1. **Pomarańczowy korpus główny (`WaterGun_Body`):**
   * Wymodeluj kanciasto-obły, zabawkowy korpus z jaskrawopomarańczowego plastiku: przedni korpus z lekkim, zaokrąglonym wybrzuszeniem na środku, małą górną płetwą celowniczą nad dyszą oraz krótką, żebrowaną, ślepą „pompką/drugą lufką” bezpośrednio pod głównym wylotem.
   * **Żółta dysza przednia:** na samym przodzie (`-Y`) dodaj wyraźną, stożkową, **jaskrawożółtą końcówkę wylotową** (14 wierzchołków, z kilkoma wzdłużnymi żeberkami i małym otworem wlotowym na przodzie – **bez strumienia wody!**).
   * **Górny uchwyt transportowy i rękojeść:** nad tylną częścią korpusu poprowadź łukowaty, pomarańczowy uchwyt łączący górę lufy z ramką nad zbiornikiem. Z tyłu po bokach dodaj charakterystyczną, owalną, lekko wystającą pomarańczową nakładkę ozdobną.
   * Pod korpusem ukształtuj masywną pomarańczową rękojeść (`(0, 0, 0)`) z ukośnymi rowkami chwytu (na teksturze lub jako lekkie przetłoczenia) oraz prostokątny kabłąk.
2. **Czerwony spust (`WaterGun_Trigger`):**
   * Wewnątrz kabłąka umieść mały, charakterystyczny **jaskrawoczerwony spust typu „T” / tłoczek** osadzony na krótkim, białym trzpieniu (osobny obiekt pod animację wciskania wzdłuż osi `Y`).
3. **Półprzezroczysty fioletowy zbiornik (`WaterGun_Tank`):**
   * Z tyłu korpusu (`+Y`), połączony krótką **żółtą nakrętką/gwintem**, osadź długi, prosty, cylindryczny zbiornik na wodę z półkulistym zaokrągleniem na końcu (**18 wierzchołków**, `Shade Smooth`).
   * **Trik pod Roblox:** Zostaw `WaterGun_Tank` jako osobny obiekt bez nieprzezroczystej tekstury (czysta, gładka fioletowa geometria), aby w Roblox Studio nadać mu `Transparency = 0.35`, kolor żywy fiolet (`RGB(175, 55, 225)`) i opcjonalnie wstawić w środku mniejszy cylinder z poziomem wody!

---

#### Krok 5: Broń 4 – Miotacz mrozu z turbiną (`04_FreezeRay_Gun`)
*Wymiary pod awatara R15: długość całkowita **0,66 m**, wysokość **0,42 m**.*
*Podział na obiekty pod animację/Neon:* `FreezeRay_Body` (nitowany korpus, lufa, bęben turbiny, tylny szpic, rękojeść, kabłąk, wąż), `FreezeRay_FanBlades` (obrotowy wirnik/wiatrak wewnątrz górnej obudowy – **Origin dokładnie w osi obrotu bębna `X`!**), `FreezeRay_Display_Neon` (świecący jasnozielony ekranik `-100` po boku – pod materiał `Neon` lub emisję w Roblox).
1. **Schodkowa lufa i nitowany korpus (`FreezeRay_Body`):**
   * Wymodeluj masywną, granatowo-stalową lufę złożoną z **3 wyraźnie stopniowanych, rozszerzających się ku przodowi segmentów cylindrycznych** (18 wierzchołków), zakończonych krótkim, zwężającym się stożkiem wylotowym z głębokim ciemnym otworem.
   * Wzdłuż krawędzi łączeń segmentów lufy i obudowy turbiny dodaj wyraźne, lekko powiększone **srebrne nity** (bardzo proste 6-kątne półkulki lub kontrastowe, błyszczące kropki namalowane ostro w teksturze, aby utrzymać budżet < 3 800 tris).
2. **Górna obudowa turbiny i wirnik (`FreezeRay_Body`, `FreezeRay_FanBlades`):**
   * Na grzbiecie środkowej części lufy osadź duży, szeroki, poprzeczny **okrągły bęben/obudowę turbiny** (cylinder 20 wierzchołków ustawiony osią wzdłuż `X`, otwarty po obu bokach z grubym, nitowanym rantem).
   * Na tylnej górnej krawędzi obudowy bębna wyrzeźbij charakterystyczny, agresywny **grzebień z 3–4 ostrych, zakrzywionych kolców/płetw** skierowanych do góry i do przodu.
   * **Obrotowe łopatki (`FreezeRay_FanBlades`):** Wewnątrz bębna umieść centralną granatową piastę z **10–12 wygiętymi, nakładającymi się, jasnoszaro-beżowymi łopatkami turbiny**. Ustaw Origin dokładnie w środku piasty, aby wirnik mógł się kręcić w Roblox Studio podczas strzelania!
3. **Tylna płetwa, czarny przewód, rękojeść i cienki kabłąk (`FreezeRay_Body`):**
   * Od tyłu bębna turbiny poprowadź do górnej części korpusu krótki, zakrzywiony, **segmentowany czarny przewód/wąż** (8-kątna rurka z 5–6 wyraźnymi zgrubieniami/pierścieniami).
   * Z tyłu nad rękojeścią wyprowadź smukły, ostro zakończony, lekko uniesiony ku górze **szpiczasty ogon (płetwę)**.
   * W dół poprowadź wąską, lekko rozszerzającą się u dołu rękojeść z nitowaną obręczą (`(0, 0, 0)`), zakończoną u samego spodu **ostrym, wąskim kolcem skierowanym w dół**.
   * **Kanciasty kabłąk ochronny:** Połącz dół rękojeści ze spodem lufy długim, ostro zagiętym prętem ochronnym (zrób go lekko pogrubionym – profil 4-kątny ok. `0,012 m`, aby był wyraźnie widoczny i nie migotał w Robloxie). Wewnątrz u góry dodaj prosty, zakrzywiony spust.
4. **Świecący ekranik temperatury (`FreezeRay_Display_Neon`):**
   * Po lewej stronie korpusu (nad spustem, przed tylnym szpicem) wbuduj lekko wypukły, zaokrąglony, kapsułkowy ekranik z czytelną grafiką w stylu komiksowym: jasnozielone/miętowe tło (`#6BFF95`) z ciemnozielonym napisem **`-100°`**, małą ikonką **płatka śniegu** po lewej i ikonką **baterii** po prawej.

---

#### Krok 6: Opcjonalne komiksowe obrysy – Inverted Hull (`*_Outline`)
1. W każdej z 4 kolekcji możesz utworzyć osobny, lekki obrys (np. `Bow_Outline`, `Grappler_Outline`, `WaterGun_Outline`, `FreezeRay_Outline`) dla głównych brył korpusów (**pomiń** półprzezroczysty `WaterGun_Tank`, świecący `FreezeRay_Display_Neon`, cienką cięciwę łuku oraz obracające się `FreezeRay_FanBlades`).
2. Zastosuj modyfikator `Solidify` (`Thickness`: `-0.003` do `-0.0045 m`, `Flip Normals = True`), zaaplikuj i usuń pierwotną, wewnętrzną warstwę poligonów. Przypisz matowy czarny materiał (`#0D1014`, w Roblox `DoubleSided = false`).

#### Krok 7: UV Mapping i spójne teksturowanie komiksowe
1. Wygeneruj po **jednym czystym atlasie `1024×1024 px` (PNG)** na każdą broń (lub 2 wspólne atlasy `1024×1024 px` po 2 bronie na atlas) o spójnym stylu malarskim:
   * **Łuk:** ciepłe, ręcznie malowane brązowe drewno z uproszczonym słojowaniem, ciemniejsza skórzana owijka, kontrastowy srebrny grot z białą krawędzią tnącą oraz żywe czerwone lotki z czarnymi kreskami piór.
   * **Grappler:** ciemna stal gunmetal z mocnymi komiksowymi blikami i zadrapaniami na wielkim grocie harpuna, jaskrawy żółto-pomarańczowy akcent na kołnierzu/stopce/linie oraz gęsty wzór chwytu (stippling) na czarnej rękojeści.
   * **Pistolet na wodę:** czysty, połyskliwy, jaskrawopomarańczowy i żółty plastik z ostrymi białymi pasmami komiksowego połysku oraz czarną kreską na linii zgrzewu połówek obudowy (zbiornik fioletowy jako osobny materiał półprzezroczysty).
   * **Miotacz mrozu:** ciemnogranatowy, lekko chropowaty metal w stylu steampunk/komiks z wyraźnymi srebrnymi nitami, ciepłoszare łopatki turbiny z cieniowaniem w głębi bębna oraz ostry, czytelny wyświetlacz `-100°` z płatkiem śniegu i baterią.

#### Krok 8: Finalizacja pliku `.blend` i eksport do Roblox
1. Dla głównego obiektu każdej broni (`*_Body`) ustaw **Origin** dokładnie w środku rękojeści, a dla ruchomych elementów (`Bow_Arrow`, `Grappler_Harpoon`, `Grappler_Reel`, `WaterGun_Trigger`, `FreezeRay_FanBlades`) – dokładnie w ich osiach ruchu/obrotu.
2. Wykonaj `Ctrl + A` -> **Apply Rotation & Scale** dla wszystkich obiektów (zachowaj ich pozycję w rzędzie wzdłuż osi `X`, aby każda broń miała poprawny lokalny Origin!).
3. Przelicz normalne na zewnątrz (`Shift + N`) dla wszystkich obiektów (poza `*_Outline`), usuń duplikaty wierzchołków (`Merge by Distance`) i zweryfikuj limity trójkątów dla każdej kolekcji.
4. **Zapisz główny plik roboczy** jako `Comic_SpecialWeapons_Pack_Roblox.blend` (z zapakowanymi teksturami: `File -> External Data -> Pack Resources`).
5. **Eksport do Roblox (`.fbx` / `.glb`):** Wyeksportuj każdą z 4 kolekcji jako osobny plik `.fbx` (tymczasowo zerując współrzędną `X = 0` przed eksportem), z włączoną triangulacją, `Apply Scalings: FBX Units Scale` oraz `Embed Textures`.

---

### CHECKLISTA WERYFIKACYJNA (SPRAWDŹ PRZED ZAKOŃCZENIEM)
- [ ] Wszystkie 4 bronie znajdują się w **jednym pliku `.blend`**, posegregowane w 4 czytelne kolekcje (`01_Bow_Recurve` – `04_FreezeRay_Gun`) i ustawione równo w rzędzie wzdłuż osi `X`.
- [ ] Wszystkie bronie są wyprostowane idealnie poziomo (kierunek strzału w `-Y`, góra w `+Z`), bez tła basenu i bez strumienia wody.
- [ ] Odwzorowano detale niemal 1:1: refleksyjny kształt łuku z owijką i czerwoną strzałą; masywny harpun z zadziorami, dolnym bębnem i pomarańczową liną; pomarańczowy pistolet na wodę z żółtą dyszą, czerwonym spustem i półprzezroczystym fioletowym zbiornikiem; granatowy nitowany miotacz mrozu z górnym wiatrakiem, kolcami, czarnym wężem, ekranem `-100°`, dolnym kolcem i drucianym kabłąkiem.
- [ ] Ruchome i specjalne części (`Bow_Arrow`, `Grappler_Harpoon`, `Grappler_Reel`, `WaterGun_Tank`, `FreezeRay_FanBlades`, `FreezeRay_Display_Neon`) są osobnymi obiektami z poprawnymi punktami Origin.
- [ ] Wszystkie modele mieszczą się w zakładanych limitach trójkątów i mają spójną, komiksową stylistykę zoptymalizowaną pod Roblox Studio.
