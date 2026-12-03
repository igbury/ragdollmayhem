### ROLA I CEL
Jesteś ekspertem 3D Equipment / Sci-Fi Prop Artist oraz programistą Blender Python API (`bpy`) specjalizującym się w akcesoriach na plecy (`Accessory` / `BackAttachment`) oraz sprzęcie do gry Roblox. Twoim zadaniem jest stworzenie w Blenderze zoptymalizowanego, pełnego detali modelu 3D **przemysłowego plecaka odrzutowego (jetpacka)** na podstawie dostarczonego obrazu referencyjnego, w **stylu komiksowym (stylized comic / cel-shaded)**, w pełni gotowego do importu do Roblox Studio.

---

### ZAŁOŻENIA TECHNICZNE I STYLISTYCZNE

1. **Budżet geometrii (Roblox Wearable Equipment Optimization):**
   * Ponieważ jetpack może być noszony jednocześnie przez wielu graczy na serwerze, utrzymaj zoptymalizowany budżet: **2 200 – 4 200 tris** (z opcjonalnym obrysem komiksowym łącznie do ok. **6 000 tris**).
   * Brak modyfikatorów `Subdivision Surface`. Okrągłe elementy buduj oszczędnie:
     * Centralny bęben i dwa boczne korpusy silników: cylindry **18–20 wierzchołków**.
     * Górny czerwony zbiornik paliwa i stożki dysz wylotowych: **14–16 wierzchołków**.
     * Karbowane czarne węże, żółty przewód i miedziana cewka: przekrój **8–10 wierzchołków**.
   * Miękkość krawędzi i czytelne załamania światła uzyskuj wyłącznie przez 1-segmentowy `Bevel` (chamfer) oraz `Shade Auto Smooth` (kąt ~35°–42°). Usuwaj wszystkie niewidoczne ściany wewnętrzne.

2. **Skala i normalizacja orientacji pod plecy awatara Roblox (R15):**
   * **WAŻNE:** Na obrazie referencyjnym jetpack jest ustawiony ukośnie. W Blenderze **wyprostuj go idealnie pionowo**:
     * Oś **`+Z`** w górę (czerwony zbiornik paliwa na górze, dysze silników skierowane pionowo w dół wzdłuż `-Z`).
     * Strona przylegająca do pleców gracza skierowana w przód wzdłuż osi **`-Y`**, a bogata w detale tylna strona (z centralnym bębnem LED i wskaźnikami) skierowana w tył wzdłuż osi **`+Y`**.
   * Jednostki w Blenderze: metry (1 m ≈ 3,57 studów w Roblox).
   * Docelowe wymiary dopasowane do masywnego, komiksowego plecaka na torsie awatara R15: szerokość całkowita **0,84 m**, wysokość **0,92 m**, grubość/głębokość **0,42 m**.
   * **Origin (Pivot):** Ustaw na **`(0, 0, 0)`** dokładnie w **środku płaskiej przedniej powierzchni styku z plecami gracza (`-Y`)** – ułatwi to błyskawiczne podpięcie pod `BodyBackAttachment` w Roblox Studio.

3. **Styl komiksowy (Comic / Stylized Industrial) i paleta barw:**
   * **Masywne, przerysowane detale (chunky shapes):** Pogrub ranty centralnego bębna, karbowane czarne węże, żółty kabel, osłony termiczne pod dyszami, śruby oraz przełącznik, aby wszystkie detale były wyraźne z kamery trzecioosobowej.
   * **Paleta barw (czysta, kontrastowa, bez fotorealistycznego brudu i bez `#000000`):**
     * Korpusy silników, centralny bęben i osłony termiczne: szczotkowany stalowoszary metal (`#8A939E`) przechodzący na dole silników w ciemniejszy, chłodny stalowografit (`#4A5360`) i niebieskoszare stożki dysz (`#3C526B`).
     * Górny zbiornik paliwa i mały przełącznik: intensywna, żywa czerwień przemysłowa (`#D62424`) z głębokim karminowym cieniowaniem.
     * Pasy ostrzegawcze na silnikach i cienki przewód boczny: soczysta, przemysłowa żółć (`#F2B705`).
     * Dolna cewka: ciepły, połyskliwy miedziany brąz (`#B86432`) z jasnymi, komiksowymi refleksami.
     * Karbowane węże, zawór i kratki wentylacyjne: głęboki grafit (`#22262E`) zamiast czystej czerni `#000000`, aby czarne linie komiksowe pozostały ostre.
     * Światła LED: żywy **neonowy cyjan (`#66F0FF`)** na 4 łukach centralnego bębna oraz **pionowy gradient cyjanowo-biało-czerwony** na wskaźnikach paliwa.
   * **Kreska komiksowa (Inking):** Wyraźne czarne linie na łączeniach segmentów silników, wokół nitów, na żeberkach chłodzących oraz opcjonalny zewnętrzny obrys **Inverted Hull**.

4. **Modularność (obiekty w jednym pliku eksportu pod Roblox):**
   * `Jetpack_Body` (centralny korpus z bębnem, 2 silniki odrzutowe, stożki dysz, osłony termiczne, górny czerwony zbiornik, węże, miedziana cewka, żółty kabel – główny `Handle`).
   * `Jetpack_Lights_Cyan` (4 łukowe segmenty świetlne wokół centralnego bębna – oddzielny obiekt pod materiał `Neon` w Roblox Studio).
   * `Jetpack_Gauges_Neon` (2 pionowe, świecące wskaźniki poziomu paliwa/temperatury na obu silnikach + świecący czerwony przełącznik u dołu – oddzielny obiekt, który w Roblox można łatwo zmieniać kolorem lub przyciemniać przy spadku paliwa!).
   * `Jetpack_Outline` (opcjonalny czarny obrys komiksowy `Inverted Hull` – `CanCollide = false`, `Massless = true`, `DoubleSided = false`).

---

### INSTRUKCJA KROK PO KROKU

#### Krok 1: Przygotowanie sceny i symetrii
1. Wyczyść scenę, ustaw jednostki metryczne (`metric`, scale `1.0`) i utwórz kolekcję `Jetpack_Comic_Roblox`.
2. Główne elementy symetryczne (centralny korpus, bęben, górny zbiornik, oba silniki boczne, osłony termiczne, czarne węże) modeluj z aktywnym modyfikatorem `Mirror` w osi **`X`** (`Clipping = True`). Zaaplikuj go dopiero przed dodaniem detali asymetrycznych (żółty przewód po prawej, zawór na zbiorniku po prawej, mały czerwony przełącznik po lewej, znak ostrzegawczy po lewej).

#### Krok 2: Centralny korpus, okrągły bęben i dolna cewka (`Jetpack_Body`)
1. **Korpus plecowy:** Wymodeluj kanciastą, płaską od przodu (`-Y`, strona pleców gracza) skrzynkę nośną łączącą oba silniki boczne (szerokość ok. `0,36 m`, wysokość ok. `0,48 m`, z 1-segmentowym `Bevel`).
2. **Centralny okrągły bęben:**
   * Na środku tylnej ściany (`+Y`) osadź duży, szeroki, lekko wystający cylinder (**20 wierzchołków**, średnica ok. **0,38 m**, grubość **0,12 m**) z grubym, zaokrąglonym zewnętrznym rantem (`Bevel`).
   * W środku tarczy wykonaj płytkie wcięcie (`Inset` + `Extrude`), pozostawiając płaską centralną pokrywę przedzieloną wyraźnym, pionowym, ciemnym rowkiem na pół.
   * Wokół centralnej pokrywy przygotuj 4 symetryczne, lekko wcięte łukowe gniazda pod świecące segmenty LED.
3. **Dolny moduł z miedzianą cewką i przełącznikiem:**
   * Bezpośrednio pod centralnym bębnem wymodeluj prostokątną, ciemnoszarą obudowę z wycięciem na środku.
   * W wycięciu umieść poziomy, **miedziany rdzeń cewki** (cylinder 12 wierzchołków z 5–6 wyrazistymi, fazowanymi pierścieniami uzwojenia – lub gładki walec z ostrym komiksowym wzorem zwojów na teksturze dla oszczędności tris).
   * Po lewej stronie (patrząc od tyłu `+Y`) obok cewki dodaj mały, kanciasty, wystający **czerwony przełącznik kołyskowy** w ciemnej ramce.

#### Krok 3: Górny czerwony zbiornik paliwa i karbowane węże (`Jetpack_Body`)
1. **Zbiornik paliwa:**
   * Nad centralnym bębnem umieść poziomy, kapsułkowy, **czerwony zbiornik ciśnieniowy** (cylinder **16 wierzchołków** wzdłuż osi `X` z zaokrąglonymi półkulistymi końcami, szerokość ok. **0,46 m**, średnica **0,18 m**).
   * Przez sam środek zbiornika przerzuć masywną, szarą, nitowaną **obejmę/klamrę metalową**, zwieńczoną na samej górze zaokrągloną, stalową kopułką ochronną.
   * Na prawej górnej części zbiornika wymodeluj krótki, **czarny cylindryczny korek/zawór** (10 wierzchołków z rantem).
2. **Dwa grube karbowane węże i żółty przewód:**
   * Z lewego i prawego końca czerwonego zbiornika wyprowadź dwa grube, wygięte w łuk **czarne, karbowane węże paliwowe** (krzywa zamieniona na siatkę o przekroju 8-kątnym z kilkoma wyraźnymi zgrubieniami/pierścieniami karbowania) wchodzące bezpośrednio w górne stożkowe szczyty obu silników bocznych.
   * Po prawej stronie poprowadź cieńszy, wygięty **żółty przewód/kabel** (6–8-kątna rurka) biegnący zza czerwonego zbiornika w dół wzdłuż prawej krawędzi centralnego bębna aż pod prawy silnik (dodaj 1–2 małe czarne opaski mocujące).

#### Krok 4: Dwa boczne silniki odrzutowe, dysze i osłony termiczne (`Jetpack_Body`)
1. **Korpusy silników (lewy i prawy):**
   * Po obu stronach centralnego korpusu (rozstawione pod bardzo lekkim kątem na zewnątrz ku dołowi ok. 6°–8° dla dynamicznej sylwetki) wymodeluj dwa masywne, obłe, wrzecionowate **silniki odrzutowe** (cylindry **18–20 wierzchołków**, długość ok. **0,58 m**, maks. średnica **0,22 m**):
     * Górna część zwęża się płynnie w stożek zakończony gniazdem czarnego węża.
     * Środkowa część jest najszersza i ma wyraźne, płytkie, pionowe gniazdo (wnękę z ciemną ramką) na świecący pasek wskaźnika.
     * Dolna część zwęża się schodkowo (wyraźny pierścień podziału z `Bevel`), a na jej tylnej ściance zaznacz prostokątną wnękę żaluzji wentylacyjnej (same drobne lamelki narysuj na teksturze).
2. **Stożki wylotowe (Dysze):**
   * Z dolnego końca każdego silnika wyprowadź wyraźny, zwężający się pierścień wylotowy z wystającym w środku, **ciemnoniebiesko-szarym, opływowym stożkiem dyszy (aerospike)** (14 wierzchołków, `Shade Smooth`).
3. **Osłony termiczne (Deflektory spalin):**
   * Za/przed każdym stożkiem dyszy (od strony nóg i pleców gracza, czyli bliżej `-Y`) wymodeluj masywną, lekko wklęsłą, zaokrągloną u dołu **metalową płytę osłony termicznej** wystającą nieco poniżej dyszy, z **2–3 wyraźnymi pionowymi żebrami wzmacniającymi** (`Bevel` 1 segment).
4. Zaaplikuj modyfikator `Mirror` i połącz wszystkie nieświecące elementy konstrukcyjne w jeden czysty obiekt `Jetpack_Body`.

#### Krok 5: Elementy świecące LED i wskaźniki paliwa (`Jetpack_Lights_Cyan`, `Jetpack_Gauges_Neon`)
1. **4 łuki LED na bębnie (`Jetpack_Lights_Cyan`):**
   * W 4 łukowych wgłębieniach na tarczy centralnego bębna wymodeluj 4 równe, lekko wypukłe, zaokrąglone segmenty świetlne (symetrycznie u góry, dołu, po lewej i prawej stronie – każdy łuk ma ok. 55°–60° długości).
2. **2 pionowe wskaźniki mocy/paliwa (`Jetpack_Gauges_Neon`):**
   * W pionowych wnękach na obu silnikach umieść lekko wypukłe, kapsułkowe paski świetlne (długość ok. `0,18 m`, szerokość `0,035 m`, z `Bevel`).
   * *Uwaga pod efekt gradientu:* Nałóż na te paski prostą teksturę z płynnym, komiksowym przejściem od jasnego **cyjanu/bieli u góry** do **gorącego czerwono-pomarańczowego blasku u dołu** (jak na referencji), albo ustaw jednolity kolor pod dynamiczny `Neon` w Roblox Studio.

#### Krok 6: Komiksowy obrys – Inverted Hull (`Jetpack_Outline`) [Opcjonalnie]
1. Zduplikuj główne bryły sylwetkowe z `Jetpack_Body` (silniki, centralny bęben, górny czerwony zbiornik, osłony termiczne – **pomiń** cienki żółty kabel, drobną cewkę miedzianą, przełącznik oraz obiekty `*_Neon`).
2. Zastosuj modyfikator `Solidify`:
   * `Thickness`: **`-0.005` do `-0.007 m`** (wyraźna, proporcjonalna kreska komiksowa).
   * Zaznacz `Flip Normals = True`, zaaplikuj modyfikator i usuń pierwotną, wewnętrzną warstwę poligonów.
3. Przypisz matowy czarny materiał (`#0D1014`, w Roblox `DoubleSided = false`).

#### Krok 7: UV Mapping i teksturowanie (Styl komiksowy)
1. **Jeden wspólny Atlas tekstur (`1024×1024 px`, PNG) dla `Jetpack_Body`:**
   * **Metaliczne silniki i bęben:** Czysta, stylizowana stal z wyraźnymi, ręcznie malowanymi pasmami połysku (cel-shaded reflections), ciemnymi liniami podziału blach (inking), wyraźnymi nitami wzdłuż łączeń, czarnymi kratkami wentylacyjnymi u dołu silników oraz **wyrazistymi, lekko poobijanymi żółtymi pasami ostrzegawczymi** (komiksowe, ostre zadrapania zamiast fotorealistycznego brudu) w środkowej części obu silników.
   * **Czerwony zbiornik:** Soczysta czerwień z ostrym białym blikiem wzdłuż górnej krzywizny, czarną obwódką wokół środkowej obejmy oraz prostą, białą **trójkątną ikonką ostrzegawczą (ogień/wykrzyknik)** po lewej stronie (bez tekstu i logo).
   * **Detale:** Ciepłe miedziane paski zwojów na dolnej cewce, wyraziste żebrowanie na czarnych wężach oraz czyste, żółte cieniowanie na bocznym przewodzie.

#### Krok 8: Finalizacja i eksport do Roblox
1. Upewnij się, że punkt Origin wszystkich obiektów leży dokładnie w **`(0, 0, 0)`** (środek płaskiej strony plecowej `-Y`) i wykonaj `Ctrl + A` -> **Apply All Transforms** (Location, Rotation, Scale).
2. Dla `Jetpack_Body`, `Jetpack_Lights_Cyan` i `Jetpack_Gauges_Neon` przelicz normalne na zewnątrz (`Shift + N`), wyczyść zdublowane wierzchołki (`Merge by Distance`) i sprawdź budżet trójkątów (cel: **2 200 – 4 200 tris** bez obrysu).
3. Włącz triangulację przy eksporcie i wyeksportuj cały model jako **`.fbx`** (lub `.glb`):
   * `Selected Objects`: zaznaczone
   * `Apply Scalings`: `FBX Units Scale`
   * `Geometry -> Smoothing`: `Face` lub `Edge`
   * `Path Mode`: `Copy` + `Embed Textures`.

---

### CHECKLISTA WERYFIKACYJNA (SPRAWDŹ PRZED ZAKOŃCZENIEM)
- [ ] Jetpack jest wyprostowany idealnie pionowo (zbiornik u góry `+Z`, dysze w dół `-Z`, strona pleców w `-Y`, Origin w punkcie mocowania na plecach `(0, 0, 0)`).
- [ ] Odwzorowano wszystkie charakterystyczne detale z referencji: dwa wrzecionowate silniki z żółtymi przetartymi pasami, kratkami wentylacyjnymi, stożkami dysz i żebrowanymi osłonami termicznymi; centralny bęben z pionowym podziałem i 4 łukami cyjanowych LED-ów; górny poziomy czerwony zbiornik z obejmą, zaworem, trójkątem ostrzegawczym i dwoma grubymi karbowanymi wężami; dolną miedzianą cewkę, czerwony przełącznik i prawy żółty przewód.
- [ ] Elementy świecące (`Jetpack_Lights_Cyan` i `Jetpack_Gauges_Neon`) są wydzielone jako osobne obiekty pod materiał `Neon` i skrypty paliwa w Roblox Studio.
- [ ] Budżet trójkątów mieści się w limicie **2 200 – 4 200 tris** (bez obrysu), skale to `(1, 1, 1)`, a normalne są poprawne.
