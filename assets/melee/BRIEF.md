### ROLA I CEL
Jesteś ekspertem 3D Weapon / Prop Artist oraz programistą Blender Python API (`bpy`) specjalizującym się w broni białej (`Tool`) do gry Roblox. Twoim zadaniem jest stworzenie w **jednym wspólnym pliku Blendera (`.blend`)** zestawu **4 zoptymalizowanych modeli broni do walki wręcz** na podstawie dostarczonych 4 obrazów referencyjnych:
1. **Topór strażacki z kolcem (Fire Axe)**
2. **Klasyczny drewniany kij bejsbolowy (Baseball Bat)**
3. **Włócznia z szerokim brązowym grotem (Bronze Spear)**
4. **Klasyczna japońska katana (Katana)**

Wszystkie modele muszą być **odwzorowane niemal 1:1 pod względem kształtu, proporcji i detali**, ale wykonane w spójnym, wyrazistym **stylu komiksowym (stylized comic / cel-shaded)** (nawiązującym czystością kreski do referencji kija bejsbolowego) i w pełni zoptymalizowane pod Roblox Studio.

---

### ZAŁOŻENIA TECHNICZNE, ORGANIZACJA PLIKU I STYL

1. **Organizacja jednego pliku Blendera (`.blend`):**
   * Stwórz **4 osobne, czysto nazwane kolekcje** w jednym pliku sceny:
     * `01_FireAxe`
     * `02_BaseballBat`
     * `03_BronzeSpear`
     * `04_Katana`
   * **Rozmieszczenie w scenie (Presentation Layout):** Ustaw wszystkie 4 bronie pionowo w jednym rzędzie wzdłuż osi `X` w równych odstępach co **0,6 m** (`X = -0.9 m`, `-0.3 m`, `+0.3 m`, `+0.9 m`), z dolnym końcem lub środkiem rękojeści wyrównanym czytelnie nad poziomem `Z = 0`.
   * **Normalizacja orientacji pod broń białą w Roblox (WAŻNE!):** Na zdjęciach referencyjnych wszystkie bronie leżą pod różnymi kątami. W Blenderze **wyprostuj każdą broń idealnie pionowo** (standard dla `Tool` melee w Roblox):
     * Oś **`+Z`** skierowana pionowo w górę (głowica topora, góra kija, grot włóczni, czubek ostrza katany skierowane w `+Z`).
     * Ostrze / krawędź tnąca skierowana dokładnie w przód wzdłuż osi **`-Y`** (dla topora: szerokie ostrze w `-Y`, kolec w `+Y`; dla katany: ostra krawędź tnąca w `-Y`, grzbiet w `+Y`).
   * **Punkty Origin (Pivot):** Dla każdej broni ustaw punkt Origin dokładnie w **środku chwytu (miejsca trzymania dłonią)**, co pozwoli od razu użyć głównego mesha jako `Handle` w Roblox Studio.

2. **Budżet geometrii (Super-Optimized Roblox Melee Tools):**
   * Brak modyfikatorów `Subdivision Surface`. Okrągłe trzonki i elementy buduj oszczędnie:
     * Kij bejsbolowy i tsuba (jelec katany): **16 wierzchołków**.
     * Trzonek włóczni, rękojeść topora i katany: **10–12 wierzchołków**.
   * Czytelne załamania światła uzyskuj przez 1-segmentowy `Bevel` (chamfer), `Shade Auto Smooth` (kąt ~35°–42°) oraz ręczne `Mark Sharp` na krawędziach tnących ostrzy i grzbietach grotów. Usuwaj wszystkie niewidoczne ściany na stykach.
   * **Docelowy budżet trójkątów (bez opcjonalnego obrysu `Inverted Hull`):**
     * `01_FireAxe`: **600 – 1 200 tris**
     * `02_BaseballBat`: **350 – 700 tris**
     * `03_BronzeSpear`: **500 – 1 000 tris**
     * `04_Katana`: **700 – 1 400 tris**

3. **Styl komiksowy (Comic / Stylized 1:1):**
   * **Masywne, czytelne krawędzie (chunky melee):** Delikatnie pogrub ostrza (unikaj zerowej grubości ścianek, które znikają z dystansu), kołnierze, jelec katany i pierścienie włóczni – każda broń musi mieć niezwykle mocną, rozpoznawalną sylwetkę w dłoni awatara R15.
   * **Spójna kolorystyka komiksowa (bez fotorealistycznego brudu i bez `#000000`):**
     * Ciemne elementy (gumowany uchwyt topora, oplot rękojeści i jelec katany): głęboki grafit (`#22262E`), a nie czysta czerń, aby czarna kreska komiksowa pozostała ostra.
     * Metale (stal topora i katany, brąz włóczni): wyraźne, płaskie pasma cel-shaded odbić z ostrymi białymi rozjaśnieniami wzdłuż krawędzi tnącej.
     * Drewno: ciepłe, graficzne słoje ręcznie malowane (czyste, stylizowane linie zamiast fotograficznego szumu).
   * **Modularność pod `Tool`:** Ponieważ bronie białe nie mają ruchomych części mechanicznych, każda z 4 broni powinna być **jednym czystym obiektem głównym** (`FireAxe_Main`, `BaseballBat_Main`, `BronzeSpear_Main`, `Katana_Main`) + opcjonalnym osobnym obiektem obrysu (`*_Outline`).

---

### INSTRUKCJA MODELOWANIA KROK PO KROKU (4 BRONIE W JEDNYM PLIKU)

#### Krok 1: Konfiguracja sceny i kolekcji
1. Wyczyść scenę, ustaw jednostki metryczne (`metric`, scale `1.0`).
2. Utwórz 4 osobne kolekcje (`01_FireAxe`, `02_BaseballBat`, `03_BronzeSpear`, `04_Katana`).
3. Pracuj z aktywnym modyfikatorem `Mirror` w osi `X` (`Clipping = True`) dla idealnej symetrii lewej i prawej strony ostrzy oraz trzonków; zaaplikuj go przed finalnym mapowaniem UV.

---

#### Krok 2: Broń 1 – Topór strażacki (`01_FireAxe`)
*Wymiary pod awatara R15: długość całkowita **0,92 m**, szerokość głowicy (od ostrza po czubek kolca) **0,29 m**.*
*Obiekt główny:* `FireAxe_Main` (Origin w dolnej 1/3 długości, w środku czarnego uchwytu).
1. **Profilowany trzonek:**
   * Wymodeluj ergonomiczny, lekko wygięty trzonek o przekroju spłaszczonego owalu (10–12 wierzchołków), delikatnie zwężający się w środku i z wyraźną, rozszerzoną, lekko odgiętą w stronę `-Y` stopką (gałką) u samego dołu.
   * Podziel wizualnie trzonek na dwie równe strefy: **górną drewnianą** (z lekko wystającym czarnym kołnierzem ochronnym tuż pod głowicą) oraz **dolną pokrytą czarnym, antypoślizgowym uchwytem** (minimalny schodek na granicy obu stref; kratkowanie/fakturę gumy namaluj na teksturze).
2. **Czerwona głowica z ostrzem i kolcem:**
   * Na szczycie trzonka osadź masywną, klinowatą głowicę (z subtelnym czarnym klinem wystającym lekko z góry oczka).
   * **Przód (`-Y`):** szerokie, lekko rozszerzające się i łagodnie zakrzywione ostrze z wyraźnie zeszlifowanym, fazowanym pasem **srebrnej krawędzi tnącej** (zaznacz ostry podział na lakierowaną czerwoną bazę i lśniące srebrne ostrze).
   * **Tył (`+Y`):** charakterystyczny, ostry, zakrzywiony lekko w dół **kolec wyważeniowy (pick)** o przekroju diamentowym/kwadratowym, pomalowany na czerwono z wyraźną, **małą srebrną końcówką** na samym szpicu.

---

#### Krok 3: Broń 2 – Drewniany kij bejsbolowy (`02_BaseballBat`)
*Wymiary pod awatara R15: długość całkowita **0,88 m**, maksymalna średnica główki **0,072 m**.*
*Obiekt główny:* `BaseballBat_Main` (Origin w środku ciemniejszego uchwytu u dołu).
1. **Klasyczna, gładka bryła obrotowa:**
   * Utwórz cylinder o **16 wierzchołkach** zorientowany wzdłuż osi `Z` i wymodeluj ikoniczny, gładki profil kija (ok. 10–12 pierścieni poziomych):
     * **Dolna gałka (Knob):** wyraźne, zaokrąglone rozszerzenie u samego spodu (`Z` dół) z 1-segmentowym `Bevel`.
     * **Rękojeść (Handle):** smukły, niemal równoległy odcinek dolny (długość ok. `0,24 m`, średnica `0,034 m`) wyraźnie oddzielony subtelnym pierścieniem/linią przejścia od reszty kija.
     * **Część bijąca (Barrel):** płynne, miękkie poszerzenie ku górze aż do masywnej, zaokrąglonej końcówki (średnica `0,072 m`).
   * **Wierzchołek kija:** Na samej górze wykonaj `Inset` i lekkie wklęśnięcie (`Extrude` w dół o ok. `0,012 m`) z miękkim zaokrągleniem rantu – dokładnie jak na komiksowej referencji!
2. **Wykończenie:** Zastosuj `Shade Smooth` z ostrym przejściem tylko przy krawędzi wklęśnięcia na szczycie. Cały urok modelu oprzyj na czystej, komiksowej teksturze drewna i ciemnym obrysie.

---

#### Krok 4: Broń 3 – Włócznia z brązowym grotem (`03_BronzeSpear`)
*Wymiary pod awatara R15: długość całkowita **2,15 m**, długość samego grotu **0,34 m**.*
*Obiekt główny:* `BronzeSpear_Main` (Origin nieco poniżej środka drzewca – standardowy punkt chwytu dwuręcznego/jednoręcznego).
1. **Długie, proste drzewce:**
   * Utwórz prosty, smukły cylinder (**12 wierzchołków**, średnica ok. **0,036 m**, długość ok. **1,80 m**).
   * Na samym dole dodaj małe, zaokrąglone okucie/stopkę z **pojedynczym fazowanym pierścieniem** (zgodnie z referencją).
2. **Podwójny kołnierz i szeroki grot brązowy:**
   * Na szczycie drzewca wymodeluj krótką, lekko rozszerzającą się tuleję z **dwoma wyraźnymi, wypukłymi pierścieniami ozdobnymi** (`Bevel` 1 segment).
   * Nad kołnierzem wyprowadź duży, szeroki, ostro zakończony **grot w kształcie wydłużonego rombu/liścia** (szerokość u podstawy ok. **0,11 m**, długość **0,34 m**):
     * Nadaj grotowi bardzo wyrazisty **przekrój rombowy** z ostro zarysowaną, wypukłą centralną granią (midrib) biegnącą od tulei po sam szpic (`Mark Sharp` na środkowej grani i obu bocznych krawędziach tnących).
     * Podstawę grotu utnij pod lekkim skosem w kształt płaskiego diamentu/klina łączącego się z kołnierzem.

---

#### Krok 5: Broń 4 – Klasyczna katana (`04_Katana`)
*Wymiary pod awatara R15: długość całkowita **1,08 m** (ostrze ok. **0,76 m**, rękojeść ok. **0,30 m**).*
*Obiekt główny:* `Katana_Main` (Origin dokładnie w środku owiniętej rękojeści `tsuka`).
1. **Rękojeść (`Tsuka`) i jelec (`Tsuba`):**
   * **Rękojeść:** prosta (lub minimalnie podgięta w stronę `+Y`) bryła o przekroju spłaszczonego owalu (10 wierzchołków, ok. `0,034 m × 0,024 m`), zakończona u dołu zaokrąglonym, ciemnym kapturkiem (`kashira`) i u góry wąskim pierścieniem (`fuchi`). **OPTYMALIZACJA:** Nie modeluj dziesiątek przeplatających się pasków taśmy 3D! Zamiast tego daj gładki owal (lub delikatne falowanie krawędzi bocznych) i narysuj ostry, kontrastowy wzór czarnych rombów oplotu (`tsuka-ito`) z prześwitującymi jasnymi punkcikami białej płaszczki (`samegawa`) na teksturze.
   * **Jelec (`Tsuba`):** prosty, płaski, ciemnografitowy dysk o kształcie owalu/okręgu (16 wierzchołków, średnica ok. `0,085 m`, grubość `0,008 m` z wyraźnym `Bevel` 1 segment).
2. **Mosiężny kołnierz (`Habaki`) i zakrzywiona głownia:**
   * Bezpośrednio nad jelcem wymodeluj dopasowany, kanciasto-trapezowy, **złoto-mosiężny kołnierz (`habaki`)** (wysokość ok. `0,032 m`, fazowane krawędzie).
   * **Głownia:** wyprowadź długie, elegancko i **łagodnie zakrzywione w stronę `+Y`** (grzbietu) jednosieczne ostrze (ok. 10–12 segmentów wzdłuż krzywizny dla płynnego łuku).
   * Nadaj głowni autentyczny, 5-kątny przekrój katany: płaski, wyraźny grzbiet (`mune` w `+Y`), ostrą boczną linię grani (`shinogi` biegnącą wzdłuż całego ostrza – `Mark Sharp`) oraz ściętą ku przodowi (`-Y`) krawędź tnącą.
   * Zakończ ostrze wyraźnie ukształtowanym, łukowatym sztychem (**`kissaki`**) z poprzeczną linią oddzielającą (`yokote` podkreśloną na teksturze).

---

#### Krok 6: Komiksowe obrysy – Inverted Hull (`*_Outline`) [Mocno zalecane!]
*Ten krok nada wszystkim 4 broniom dokładnie taki wyrazisty, komiksowy kontur jak na referencji kija bejsbolowego!*
1. W każdej z 4 kolekcji zduplikuj główny obiekt (`*_Main`) i nazwij kopię `FireAxe_Outline`, `BaseballBat_Outline`, `BronzeSpear_Outline`, `Katana_Outline`.
2. Na każdym duplikacie zastosuj modyfikator `Solidify`:
   * `Thickness`: **`-0.003` do `-0.0045 m`** (dla smukłego ostrza katany i czubka włóczni delikatnie zmniejsz do `-0.0025 m`, aby nie stępić szpica).
   * Zaznacz `Flip Normals = True`, zaaplikuj modyfikator i usuń pierwotną, wewnętrzną warstwę poligonów.
3. Przypisz matowy, bardzo ciemny materiał (`#141016` lub `#0D1014`). W Roblox Studio właściwość `DoubleSided` obiektów `*_Outline` musi pozostać wyłączona (`false`).

#### Krok 7: UV Mapping i spójne teksturowanie komiksowe
1. **Struktura tekstur:** Wygeneruj po **jednej czystej teksturze `512×512 px` (lub `1024×1024 px`, PNG) na broń** albo **jeden wspólny atlas `1024×1024 px`** obejmujący wszystkie 4 bronie (wspólny atlas drastycznie zmniejsza zużycie pamięci VRAM w Roblox!).
2. **Wykończenie malarskie każdej broni (Styl komiksowy):**
   * **Topór strażacki:** żywa, nasycona czerwień strażacka (`#C92824`) z wyraźnymi, stylizowanymi odpryskami i jasnym, lśniącym srebrnym pasem na ostrzu oraz czubku kolca; ciepły brąz drewna z ręcznie rysowanymi słojami oraz ciemnografitowa, kratkowana faktura na dolnej rękojeści.
   * **Kij bejsbolowy:** ciepły brzoskwiniowo-miodowy odcień drewna (`#E89D6B`) z dużymi, ręcznie narysowanymi, komiksowymi słojami/pierścieniami, wyraźnym białym pasem bliku wzdłuż boku i ciemniejszym brązowym chwytem (`#8A4A28`) z wyraźną kreską odcięcia.
   * **Włócznia:** głęboki, ciepły ciemny brąz drzewca z podłużnym, komiksowym słojowaniem; postarzany, miedziano-brązowy metal grotu (`#9C6B43`) z ostrymi, jasnobrązowo-złotymi krawędziami tnącymi, ciemną kreską wzdłuż środkowej grani i subtelnym, stylizowanym zadrapaniem na boku grotu (zgodnie z referencją).
   * **Katana:** lśniąca, chłodna srebrna stal z wyraźnie zarysowaną, falistą komiksową linią hartowania (**`hamon`**) wzdłuż ostrza i białym blikiem przy krawędzi; ciepłe, nasycone złoto/mosiądz na `habaki`; ciemny grafit na jelcu oraz ostry, kontrastowy wzór czarnych rombów oplotu z białymi wstawkami na rękojeści.

#### Krok 8: Finalizacja pliku `.blend` i eksport do Roblox
1. Dla każdego obiektu (`*_Main` i `*_Outline`) sprawdź, czy punkt Origin znajduje się dokładnie w środku rękojeści.
2. Wykonaj `Ctrl + A` -> **Apply Rotation & Scale** dla wszystkich obiektów (zachowaj ich pozycję w rzędzie wzdłuż osi `X` w pliku `.blend`).
3. Przelicz normalne na zewnątrz (`Shift + N`) dla wszystkich obiektów `*_Main`, wyczyść luźne wierzchołki (`Merge by Distance`) i sprawdź limity trójkątów w każdej kolekcji.
4. **Zapisz główny plik roboczy** jako `Comic_MeleeWeapons_Pack_Roblox.blend` (z zapakowanymi teksturami: `File -> External Data -> Pack Resources`).
5. **Eksport do Roblox (`.fbx` / `.glb`):** Wyeksportuj każdą z 4 kolekcji jako osobny plik `.fbx` (tymczasowo zerując współrzędną `X = 0` przed eksportem), z włączoną triangulacją, `Apply Scalings: FBX Units Scale` oraz `Embed Textures`.

---

### CHECKLISTA WERYFIKACYJNA (SPRAWDŹ PRZED ZAKOŃCZENIEM)
- [ ] Wszystkie 4 bronie białe znajdują się w **jednym pliku `.blend`**, posegregowane w 4 czytelne kolekcje (`01_FireAxe` – `04_Katana`) i ustawione pionowo w rzędzie wzdłuż osi `X`.
- [ ] Wszystkie bronie są wyprostowane pionowo (szczyt/grot w `+Z`, krawędź tnąca w `-Y`), z punktem Origin dokładnie w środku rękojeści.
- [ ] Odwzorowano detale niemal 1:1 w stylu komiksowym: zakrzywiony trzonek z czarnym chwytem i czerwoną głowicą ze srebrnym ostrzem i kolcem (topór); gładki kij z wklęsłym czubkiem, ciemną rękojeścią i komiksowymi słojami (bejsbol); długie drzewce z podwójnym kołnierzem i rombowym brązowym grotem z centralną granią (włócznia); łagodnie wygięta głownia ze złotym habaki, owalną tsubą i rombowym czarno-białym oplotem (katana).
- [ ] Każda broń mieści się w ultraniskim budżecie trójkątów (350 – 1 400 tris bez obrysu) i nie zawiera żadnych znaków towarowych.
