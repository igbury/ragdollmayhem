### ROLA I CEL
Jesteś ekspertem 3D Weapon Artist oraz programistą Blender Python API (`bpy`) specjalizującym się w pakietach broni palnej (`Tool` / FPS Viewmodel) do gry Roblox. Twoim zadaniem jest stworzenie w **jednym wspólnym pliku Blendera (`.blend`)** zestawu **5 zoptymalizowanych modeli broni palnej** na podstawie dostarczonych 5 obrazów referencyjnych:
1. **Pistolet taktyczny (wzorowany na G45 Gen 6)**
2. **Karabinek szturmowy (klasyczny AK z drewnianym łożem)**
3. **Rewolwer z długą lufą (stal nierdzewna + drewno)**
4. **Strzelba powtarzalna typu pump-action (drewno + szyna grzbietowa)**
5. **Karabin wyborowy powtarzalny (wzorowany na AWP/L96 z lunetą i dwójnogiem)**

Wszystkie modele muszą być **odwzorowane niemal 1:1 pod względem bryły, proporcji i detali mechanicznych**, ale wykonane w spójnym **stylu komiksowym (stylized comic / cel-shaded)** i w pełni zoptymalizowane pod Roblox Studio (niski budżet trójkątów, ruchome części gotowe pod animacje przeładowania).

---

### ZAŁOŻENIA TECHNICZNE, ORGANIZACJA PLIKU I STYL

1. **Organizacja jednego pliku Blendera (`.blend`):**
   * Stwórz **5 osobnych, czysto nazwanych kolekcji** w jednym pliku sceny:
     * `01_Pistol_G45`
     * `02_Rifle_AK`
     * `03_Revolver_Magnum`
     * `04_Shotgun_Pump`
     * `05_Sniper_AWP`
   * **Rozmieszczenie w scenie (Presentation Layout):** Ustaw bronie w jednym rzędzie wzdłuż osi `X` w równych odstępach co **0,8 m** (`X = -1.6 m`, `-0.8 m`, `0.0 m`, `+0.8 m`, `+1.6 m`), wszystkie idealnie wypoziomowane na wysokości `Z = 0` – dzięki temu w Blenderze widać cały arsenał naraz bez nakładania się modeli.
   * **Normalizacja orientacji (WAŻNE!):** Na części zdjęć referencyjnych (AK, strzelba, snajperka) bronie są ustawione ukośnie lub w perspektywie. W Blenderze **wyprostuj wszystkie 5 broni idealnie poziomo**:
     * Oś `Z` w górę (przyrządy celownicze / luneta na górze).
     * Wylot lufy każdej broni skierowany dokładnie w przód wzdłuż osi **`-Y`**.
   * **Punkty Origin (Pivot):** Główny obiekt każdej broni (`*_Body` / `Handle`) musi mieć Origin dokładnie w **środku chwytu pistoletowego/rękojeści**. Ruchome części (`*_Slide`, `*_Mag`, `*_Cylinder`, `*_Pump`, `*_Bolt`) muszą mieć Origin na swojej osi przesuwu lub obrotu.

2. **Budżet geometrii (Roblox Weapon Optimization):**
   * Brak modyfikatorów `Subdivision Surface`. Okrągłe elementy buduj oszczędnie: lufy główne, bęben rewolweru i tubus lunety (**14–18 wierzchołków**), cienkie pręty, wycior, rurki dwójnogu i śruby (**6–8 wierzchołków**).
   * Gładkie przejścia i ostrość krawędzi uzyskuj przez 1-segmentowy `Bevel` (chamfer) oraz `Shade Auto Smooth` (kąt ~35°–42°). Usuwaj niewidoczne ściany na stykach.
   * **Docelowy budżet trójkątów (bez opcjonalnego obrysu `Inverted Hull`):**
     * `01_Pistol_G45`: **1 200 – 2 200 tris**
     * `02_Rifle_AK`: **2 500 – 4 000 tris**
     * `03_Revolver_Magnum`: **1 500 – 2 500 tris**
     * `04_Shotgun_Pump`: **1 800 – 3 000 tris**
     * `05_Sniper_AWP`: **3 000 – 4 800 tris**

3. **Styl komiksowy (Comic / Stylized 1:1) i bezpieczeństwo IP w Roblox:**
   * **Wierność 1:1 + czytelność komiksowa:** Zachowaj rzeczywiste proporcje i wszystkie kluczowe elementy każdej broni (nacięcia zamka, muszki, szczerbinki, wycior, kabłąki, żebrowania, hamulec wylotowy, dwójnóg), ale delikatnie podkreśl fazowania krawędzi (`Bevel`), aby łapały światło i nie znikały z dystansu.
   * **Zasada koloru czarnego (KRYTYCZNE):** Nigdy nie używaj czystej czerni `#000000` dla metalu czy polimeru! Zastosuj ciemny grafit/antracyt (`#232830`) dla polimeru oraz stalowy ciemnoszary (`#343B46`) dla oksydowanego metalu, aby czarna kreska komiksowa (inking) i cienie były ostro widoczne.
   * **Spójna paleta materiałów dla całego pakietu:**
     * *Polimer / chwyty:* matowy ciemny grafit (`#22262E`).
     * *Oksydowana stal:* chłodny ciemnoszary metal (`#333A45`) z ostrymi, jasnoszarymi pasmami komiksowego połysku.
     * *Stal nierdzewna (rewolwer):* jasna, chłodna stal (`#AEB8C4`) z wyraźnymi kontrastowymi pasmami odbić (`#EDF3FA` i `#687382`).
     * *Drewno (AK, rewolwer, strzelba):* ciepły, stylizowany orzech/kasztan z ręcznie malowanym, uproszczonym słojowaniem i czarnymi liniami krawędzi.
     * *Polimer oliwkowy (snajperka):* wojskowa, lekko nasycona oliwkowa zieleń (`#4E5B3C`).
   * **Zabezpieczenie pod moderację Roblox:** Mimo zachowania geometrii niemal 1:1 **pomiń oficjalne logotypy producentów** z tekstur (brak napisów „GLOCK / AUSTRIA” na zamku i chwycie pistoletu oraz brak emblematu marki na okładzinie rewolweru – pozostaw czyste pola lub subtelne, fikcyjne oznaczenia kalibru).

---

### INSTRUKCJA MODELOWANIA KROK PO KROKU (5 BRONI W JEDNYM PLIKU)

#### Krok 1: Konfiguracja sceny i kolekcji
1. Wyczyść scenę, ustaw jednostki metryczne (`metric`, scale `1.0`).
2. Utwórz 5 osobnych kolekcji (`01_Pistol_G45` do `05_Sniper_AWP`).
3. Dla symetrycznych części pracuj z modyfikatorem `Mirror` (oś `X`), a zaaplikuj go przed dodaniem detali asymetrycznych (okna wyrzutowe, dźwignie bezpiecznika, rączki zamkowe, przyciski zwalniania magazynka).

---

#### Krok 2: Broń 1 – Pistolet taktyczny (`01_Pistol_G45`)
*Wymiary rzeczywiste: długość **0,19 m**, wysokość **0,14 m**, szerokość **0,034 m**.*
*Podział na obiekty pod animację:* `G45_Frame` (szkielet), `G45_Slide` (ruchomy zamek), `G45_Barrel` (lufa wewnętrzna), `G45_Mag` (wyjmowany magazynek), `G45_Trigger` (spust).
1. **Zamek (`G45_Slide`):**
   * Kanciasty prostopadłościan o charakterystycznie ściętym przodzie i fazowanych górnych krawędziach (`Bevel` 1 segment).
   * Wymodeluj wyraźne, płytkie pionowe **nacięcia przeładowania (serrations)** zarówno z przodu (6–7 rowków), jak i z tyłu (6–7 rowków) po obu stronach zamka.
   * Po prawej stronie wytnij prostokątne **okno wyrzutowe** z widoczną komorą nabojową (`G45_Barrel`, cylinder 14 wierzchołków z ciemnym wlotem lufy na przodzie).
   * Na górze umieść klasyczną prostokątną muszkę i szczerbinkę ze szczeliną „U” (białe punkty celownicze w teksturze).
2. **Szkielet i rękojeść (`G45_Frame`, `G45_Trigger`, `G45_Mag`):**
   * Dolna część szkieletu z krótką, pojedynczą **szyną akcesoryjną** pod lufą, wyraźnym ściętym kabłąkiem spustowym z podcięciem pod palec oraz przedłużonym tyłem chwytu (beavertail).
   * Na bokach szkieletu zaznacz fazowane: dźwignię zrzutu zamka, przycisk zrzutu magazynka, zatrzask rozkładania i piny montażowe.
   * **Spust (`G45_Trigger`):** szeroki, lekko wygięty język spustowy z charakterystycznym, wystającym bezpiecznikiem spustowym pośrodku.
   * **Teksturowanie chwytu:** Charakterystyczną, gęstą fakturę kropek (stippling) na całej rękojeści i podparciu kciuka z referencji wykonaj w **100% na teksturze** (ostry komiksowy wzór kropek/halftone + delikatna mapa wypukłości), nie w geometrii 3D!
   * W dolnym gnieździe osadź wyjmowany magazynek (`G45_Mag`) z wystającą, lekko fazowaną stopką.

---

#### Krok 3: Broń 2 – Klasyczny karabinek szturmowy (`02_Rifle_AK`)
*Wymiary rzeczywiste: długość **0,88 m**, wysokość z magazynkiem **0,27 m**.*
*Podział na obiekty pod animację:* `AK_Body` (komora zamkowa, lufa, kolba, łoże, chwyt), `AK_Mag` (łukowy magazynek), `AK_Bolt` (suwadło z rączką przeładowania po prawej stronie), `AK_Trigger` (spust).
1. **Komora zamkowa i mechanizmy (`AK_Body`, `AK_Bolt`):**
   * Kanciasta, tłoczona komora zamkowa z charakterystyczną, zaokrągloną, wyższą **pokrywą komory zamkowej** z podłużnymi przetłoczeniami.
   * Po prawej stronie wymodeluj długą, profilowaną **dźwignię bezpiecznika/selektora ognia** oraz osobne, wycięte suwadło z charakterystyczną wygiętą rączką przeładowania (`AK_Bolt`).
   * Przed pokrywą umieść masywną podstawę **celownika krzywkowego (szczerbinki)** z suwakiem.
2. **Drewniana osada (`AK_Body`):**
   * **Kolba:** klasyczna, opadająca lekko w dół drewniana kolba ze ściętym grzbietem, czarną metalową stopką na końcu i małym uchem pasa nośnego.
   * **Chwyt pistoletowy:** ergonomiczny, zwężający się ku górze drewniany uchwyt z czarnym kabłąkiem spustowym i językiem zatrzasku magazynka tuż przed kabłąkiem.
   * **Łoże przednie:** dwuczęściowe drewniane łoże (górna nakładka + dolne łoże z lekkim wypukłym chwytem na palce), rozdzielone charakterystycznymi **dwoma podłużnymi szczelinami chłodzącymi** po bokach.
3. **Lufa, układ gazowy i magazynek (`AK_Body`, `AK_Mag`):**
   * Przed łożem poprowadź główną lufę (14 wierzchołków), górną rurę gazową zakończoną skośnym **kolankiem gazowym**, cienki **wycior** wciśnięty pod lufą (6-kątny pręt) oraz charakterystyczną wysoką, otwartą od góry **osłonę muszki** ze słupkiem i ściętym/prostym wylotem lufy.
   * **Magazynek (`AK_Mag`):** kultowy, mocno zakrzywiony w przód 30-nabojowy magazynek stalowy z wyraźnymi, 3–4 podłużnymi przetłoczeniami bocznymi (żebrami) i fazowaną stopką.

---

#### Krok 4: Broń 3 – Rewolwer z długą lufą (`03_Revolver_Magnum`)
*Wymiary rzeczywiste: długość **0,32 m**, wysokość **0,15 m**, długość lufy ok. **0,165 m** (6,5").*
*Podział na obiekty pod animację:* `Rev_Frame` (szkielet, lufa, okładziny), `Rev_Cylinder` (obrotowy bębenek na 6 nabojów – Origin w osi bębenka!), `Rev_Hammer` (kurek – Origin w osi obrotu), `Rev_Trigger` (spust).
1. **Lufa i szkielet ze stali nierdzewnej (`Rev_Frame`):**
   * Długa, masywna lufa (cylinder 16 wierzchołków) ze spłaszczonym górnym grzbietem (wentylacja/żebro pełne) oraz charakterystyczną, **częściową dolną osłoną pręta rozładownika (partial underlug)** kończącą się wyraźnym schodkiem w połowie długości lufy.
   * Na końcu lufy wymodeluj skośną **muszkę rampową z wyraźną, pomarańczowo-czerwoną wkładką komiksową** na tylnej ściance. Na grzbiecie ramy dodaj mikrometryczną, regulowaną szczerbinkę.
   * Szkielet główny z dużym prostokątnym wycięciem na bębenek, lekko owalnym kabłąkiem spustowym, śrubami bocznymi (na teksturze) i zaokrąglonym chwytem.
2. **Bębenek, kurek i drewniane okładziny (`Rev_Cylinder`, `Rev_Hammer`, `Rev_Frame`):**
   * **Bębenek (`Rev_Cylinder`):** cylinder **18 wierzchołków** z wymodelowanymi **6 wyraźnymi, podłużnymi wybraniami odciążającymi (flutes)** wokół obwodu i 6 płytkimi wycięciami blokady z tyłu. (Możesz dodać 6 prostych, mosiężnych denek łusek widocznych od tyłu bębenka!).
   * **Kurek (`Rev_Hammer`):** charakterystycznie wygięta, wystająca ostroga kurka z tyłu szkieletu (osobny obiekt pod animację napinania!).
   * **Okładziny chwytu:** ergonomiczne, lekko rozszerzające się ku dołowi brązowe okładziny z drewna orzechowego z delikatnym wgłębieniem pod kciuk; kratkowanie chwytu i okrągły, gładki mosiężny medalion (bez logo producenta) namaluj ostro na teksturze.

---

#### Krok 5: Broń 4 – Strzelba typu pump-action (`04_Shotgun_Pump`)
*Wymiary rzeczywiste: długość **1,04 m**, wysokość **0,18 m**.*
*Podział na obiekty pod animację:* `Shotgun_Body` (lufa, rura magazynka, komora, kolba, szyna), `Shotgun_Pump` (ruchome drewniane czółenko – przesuw wzdłuż osi `Y`!), `Shotgun_Trigger` (spust).
1. **Lufa i rura magazynka (`Shotgun_Body`):**
   * Długa, smukła lufa gładkolufowa (16 wierzchołków, ciemny antracyt) z wyraźną, podwyższoną **muszką na rampie** u wylotu.
   * Bezpośrednio pod lufą poprowadź nieco krótszą, równoległą **rurę magazynka podlufowego** (14 wierzchołków) zakończoną z przodu masywną, radełkowaną nakrętką z wystającym trzpieniem/uchem mocującym.
2. **Ruchome drewniane czółenko (`Shotgun_Pump`):**
   * Na rurze magazynka osadź charakterystyczne, masywne, ciemnoorzechowe **czółenko przeładowania** (przekrój okrągło-spłaszczony, 14 wierzchołków) z wyraźnym wzorem **gęstych poprzecznych rowków chwytnych** (wymodeluj 3–4 główne załamania lub wykonaj ostre komiksowe żebrowanie poprzeczne na teksturze, aby utrzymać niski budżet tris).
3. **Komora zamkowa, szyna i kolba (`Shotgun_Body`):**
   * Gładka, zaokrąglona u góry matowoczarna komora zamkowa z oknem wyrzutowym po prawej stronie, portem ładowania od spodu, przyciskiem bezpiecznika przy kabłąku oraz **zamontowaną na grzbiecie komory niską szyną Picatinny** (uproszczone ząbki/rowki) i celownikiem przeziernikowym z tyłu szyny.
   * **Drewniana kolba:** klasyczna, smukła kolba myśliwsko-taktyczna z drewna orzechowego, z wyraźnym półchwytem pistoletowym (kratkowanie w teksturze), lekko profilowanym grzbietem, małym bączkiem na pas od spodu oraz grubą, **czarną gumową stopką amortyzującą** na końcu.

---

#### Krok 6: Broń 5 – Karabin wyborowy powtarzalny (`05_Sniper_AWP`)
*Wymiary rzeczywiste: długość **1,20 m**, wysokość z lunetą **0,26 m**.*
*Podział na obiekty pod animację:* `Sniper_Body` (oliwkowe łoże, lufa, hamulec, komora), `Sniper_Scope` (luneta z montażem), `Sniper_Bipod` (złożony dwójnóg pod łożem), `Sniper_Bolt` (ruchomy zamek czterotaktowy – obrót i przesuw!), `Sniper_Mag` (wyjmowany magazynek pudełkowy), `Sniper_Trigger` (spust).
1. **Oliwkowe łoże z otworem na kciuk (`Sniper_Body`):**
   * Bardzo charakterystyczne, masywne, dwuczęściowe **oliwkowozielone łoże polimerowe** z płaskimi, fazowanymi bokami (kanciasty przód przedłużony pod lufę, boczne śruby montażowe w teksturze).
   * W tylnej części wytnij duży, ikoniczny **owalny otwór na kciuk (thumbhole)** oraz dolne wycięcie pod podpórkę (rear hook).
   * Na górze kolby dodaj podwyższoną, **czarną bakę policzkową**, a na końcu grubą, zaokrągloną **czarną gumową stopkę**.
2. **Ciężka lufa, hamulec wylotowy i zamek (`Sniper_Body`, `Sniper_Bolt`, `Sniper_Mag`):**
   * Długa, gruba, swobodnie pływająca czarna lufa (16 wierzchołków, długość wystająca ok. `0,60 m`) zakończona masywnym, kanciasto-cylindrycznym **hamulcem wylotowym** z wyraźnymi, ciemnymi otworami komorowymi po bokach i śrubą zaciskową od spodu.
   * W kanciastej, czarnej komorze zamkowej osadź po prawej stronie **zamek czterotaktowy (`Sniper_Bolt`)** z wyraźną, lekko odgiętą w dół rączką zakończoną kulistą gałką.
   * Przed kabłąkiem spustowym umieść krótki, prosty, wystający czarny **magazynek pudełkowy (`Sniper_Mag`)**.
3. **Luneta celownicza (`Sniper_Scope`):**
   * Na górnej szynie zamontuj wysoką, długą lunetę na **dwóch masywnych pierścieniach montażowych**.
   * Wyprofiluj duży, szeroko rozszerzany przedni obiektyw (16 wierzchołków, lekko cofnięta soczewka z głębokim niebiesko-czarnym komiksowym odblaskiem), średni tubus z **3 wyraźnymi, wysokimi wieżyczkami nastaw (góra, boki)** oraz gruby okular z tyłu.
4. **Złożony dwójnóg (`Sniper_Bipod`):**
   * Na samym przodzie oliwkowego łoża (od spodu) zamontuj **dwójnóg w pozycji złożonej do przodu** (dokładnie jak na referencji): centralny przegub, dwie równoległe, czarne rurki (8 wierzchołków) z teleskopowymi pierścieniami oraz charakterystyczne, okrągłe, gumowe stopki skierowane w przód.

---

#### Krok 7: Opcjonalne komiksowe obrysy – Inverted Hull (`*_Outline`)
1. W każdej z 5 kolekcji możesz utworzyć osobny, lekki obiekt obrysu (np. `G45_Outline`, `AK_Outline`, `Rev_Outline`, `Shotgun_Outline`, `Sniper_Outline`) obejmujący główne bryły danej broni (**pomiń** soczewki lunety, bardzo cienkie elementy jak wycior, spusty i drobne śrubki).
2. Zastosuj modyfikator `Solidify` (`Thickness`: `-0.002` do `-0.003 m`, `Flip Normals = True`), zaaplikuj i usuń pierwotną, wewnętrzną siatkę. Nadaj matowy czarny materiał (`#0D1014`, w Roblox `DoubleSided = false`).

#### Krok 8: UV Mapping i spójne teksturowanie komiksowe
1. **Struktura tekstur (maksymalna ostrość w Roblox – limit 1024×1024 px):**
   * Wygeneruj po **jednym czystym atlasie `1024×1024 px` (PNG) dla każdej broni** (lub 1 wspólny atlas dla obu pistoletów + po jednym dla każdej długiej broni), aby zachować spójną ostrość kreski komiksowej w widoku pierwszoosobowym (FPS).
2. **Spójny styl komiksowy na wszystkich 5 broniach:**
   * **Metal i stal nierdzewna:** płaski cel-shading, ostre jasne krawędzie (stylized edge highlights), wyraźne czarne linie podziałów zamków, komór, pinów i nacięć.
   * **Drewno (AK, rewolwer, strzelba):** ręcznie malowane, kontrastowe, graficzne pasma słojów drewna oraz ostre kratkowanie chwytów (checkering) bez fotorealistycznego szumu.
   * **Polimer (G45, AWP):** czyste matowe powierzchnie z wyrazistą komiksową fakturą kropek (stippling na G45) oraz czarnymi liniami śrub i łączeń połówek łoża (AWP).
   * **Detale kolorowe:** wyraziste białe kropki przyrządów celowniczych (G45), żywa pomarańczowo-czerwona końcówka muszki (rewolwer) oraz głębokie, granatowo-białe ukośne bliki na soczewkach lunety (AWP).

#### Krok 9: Finalizacja pliku `.blend` i przygotowanie do eksportu pod Roblox
1. Dla każdego głównego obiektu każdej broni (`*_Frame` / `*_Body`) ustaw **Origin** w środku rękojeści, a dla części ruchomych (`*_Slide`, `*_Mag`, `*_Cylinder`, `*_Hammer`, `*_Pump`, `*_Bolt`) – dokładnie w ich osiach ruchu/obrotu.
2. Wykonaj `Ctrl + A` -> **Apply Rotation & Scale** dla wszystkich obiektów (nie resetuj `Location`, jeśli bronie stoją w rzędzie wzdłuż osi `X`, aby zachować lokalne Origin każdej broni!).
3. Przelicz normalne na zewnątrz (`Shift + N`) dla wszystkich obiektów (poza `*_Outline`), wyczyść zdublowane wierzchołki (`Merge by Distance`) i sprawdź budżety trójkątów dla każdej kolekcji.
4. **Zapisz główny plik roboczy** jako `Comic_Weapons_Pack_Roblox.blend` (z zapakowanymi teksturami: `File -> External Data -> Pack Resources`).
5. **Eksport do Roblox (`.fbx` / `.glb`):** Przy eksporcie każdej broni do Roblox Studio wyeksportuj każdą kolekcję osobno (chwilowo zerując jej pozycję `X = 0` lub używając eksportu per-collection), z włączoną triangulacją, `Apply Scalings: FBX Units Scale` oraz `Embed Textures`.

---

### CHECKLISTA WERYFIKACYJNA (SPRAWDŹ PRZED ZAKOŃCZENIEM)
- [ ] Wszystkie 5 broni znajduje się w **jednym pliku `.blend`**, posegregowanych w 5 czystych kolekcjach (`01_Pistol_G45` – `05_Sniper_AWP`) i rozstawionych równo wzdłuż osi `X`.
- [ ] Wszystkie bronie zostały wyprostowane idealnie poziomo (lufy skierowane w stronę `-Y`, góra w `+Z`).
- [ ] Każda broń wiernie odwzorowuje detale ze swojej referencji niemal 1:1 (nacięcia zamka i stippling G45; drewniane łoże, wycior, kolanko gazowe i żebrowany łukowy magazynek AK; 6-nabojowy bębenek z wybraniami, częściowy underlug i pomarańczowa muszka rewolweru; żebrowane drewniane czółenko, szyna Picatinny i rura magazynka strzelby; oliwkowe łoże thumbhole, złożony dwójnóg, hamulec wylotowy i luneta z wieżyczkami AWP), bez znaków towarowych na teksturach.
- [ ] Wszystkie ruchome podzespoły (zamek, magazynki, bębenek, kurek, czółenko, zamek czterotaktowy) są osobnymi obiektami z precyzyjnymi punktami Origin pod animacje w Roblox.
- [ ] Spójna, czysta stylistyka komiksowa (brak czystej czerni `#000000`, wyraźne fazowania i inking) oraz spełnione limity trójkątów dla każdej z 5 broni.

uzyj do tego vaulta cadabula core i brancha poswieconemu temu stylowi
