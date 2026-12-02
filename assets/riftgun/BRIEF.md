### ROLA I CEL
Jesteś ekspertem 3D Weapon / Sci-Fi Prop Artist oraz programistą Blender Python API (`bpy`) specjalizującym się w narzędziach (`Tool`) do gry Roblox. Twoim zadaniem jest stworzenie w Blenderze zoptymalizowanego modelu 3D **futurystycznej wyrzutni energetycznej / miotacza portali (Rift / Warp Launcher)** w **stylu komiksowym (stylized comic / cel-shaded)**, luźno inspirowanego konceptem urządzenia z dostarczonej referencji, ale **gruntownie przeprojektowanego pod kątem praw autorskich (100% copyright-safe remix)** oraz w pełni gotowego do importu do Roblox Studio.

---

### ZAŁOŻENIA TECHNICZNE, PRAWNE I STYLISTYCZNE

1. **Zasady bezpieczeństwa praw autorskich (Zero DMCA / Trade Dress Remix):**
   * **Całkowity brak znaków towarowych:** Zero okrągłych logotypów przesłony/aparatu, zero napisów i naklejek laboratoryjnych.
   * **Obowiązkowe zmiany sylwetki i kluczowych detali (nie kopiuj 1:1 kształtu oryginału!):**
     * *Tylna obudowa:* Zamiast gładkiej, obłej białej „skorupy jajka” zbuduj **kanciastą, fasetowaną, heksagonalną obudowę pancerza** podzieloną na 2–3 wyraźne segmenty z ostrymi fazowaniami i bocznymi wycięciami wentylacyjnymi.
     * *Przednie ramiona/szczypce:* Zamiast 3 cienkich, pajęczych, łamanych chwytaków zastosuj **4 symetryczne (układ „X”), masywne, krótkie stateczniki/emitery magnetyczne** (lub 2 grube, boczne szyny energetyczne w kształcie kleszczy) zintegrowane bezpośrednio z lufą.
     * *Przewody:* Zamiast 3 luźnych, długich, wygiętych czarnych wężyków łączących tył z chwytakami zastosuj **2 grube, krótkie, żebrowane przewody energetyczne** ciasno przylegające do boków korpusu (bezpieczniejsze prawnie i znacznie lepsze pod low-poly w Roblox).
     * *Rdzeń środkowy i dolna osłona:* Zamiast pojedynczej gładkiej szklanej tuby i dolnej obłej „łyżki” zastosuj **ośmiokątną klatkę ochronną z 4 grubymi żebrami wokół świecącego rdzenia kryształowo-plazmowego** oraz prosty, kanciasty uchwyt przedni / osłonę dolną.
     * *Wskaźnik na grzbiecie:* Zamiast małego okrągłego otworu ze światełkiem w białej skorupie umieść na górnym panelu **szeroki, prostokątny / strzałkowy pasek statusu LED (3–4 segmenty)** z ciemną ramką.

2. **Budżet geometrii (Roblox Handheld Tool Optimization):**
   * Docelowa liczba trójkątów (Tris) całego urządzenia: **1 800 – 3 400 tris** (z opcjonalnym obrysem komiksowym do ok. **5 000 tris**).
   * Brak modyfikatorów `Subdivision Surface`. Okrągłe elementy buduj oszczędnie:
     * Lufa, pierścienie wylotowe i rdzeń energetyczny: cylindry **16–18 wierzchołków**.
     * Boczne żebrowane przewody i pierścienie mocujące: przekrój **8-kątny**.
   * Miękkość i komiksowe załamania światła uzyskuj wyłącznie przez 1-segmentowy `Bevel` (chamfer) oraz `Shade Auto Smooth` (kąt ~35°–42°). Usuwaj wszystkie niewidoczne ściany na stykach.

3. **Skala i orientacja pod Roblox `Tool`:**
   * Jednostki w Blenderze: metry (1 m ≈ 3,57 studów w Roblox).
   * Wymiary dopasowane do masywnej, komiksowej broni zakładanej na przedramię / trzymanej oburącz przez awatara R15: długość całkowita **0,76 m**, szerokość **0,28 m**, wysokość **0,26 m**.
   * **Orientacja:** Oś `Z` w górę (górny pasek statusu LED u góry), wylot lufy skierowany poziomo w przód wzdłuż osi **`-Y`**, tylna komora na rękojeść w stronę **`+Y`**.
   * **Origin (Pivot):** Ustaw na `(0, 0, 0)` dokładnie w **środku wewnętrznego uchwytu** w tylnej części urządzenia – pozwoli to natychmiast podpiąć obiekt jako `Handle` w Roblox Studio.

4. **Styl komiksowy (Comic / Stylized Sci-Fi) i świeża paleta barw:**
   * **Masywne kształty (chunky sci-fi):** Pogrub płyty pancerza, klatkę wokół rdzenia, 4 przednie stabilizatory/emitery oraz boczne przewody, aby sylwetka była wyrazista z daleka.
   * **Paleta barw (czysta, bez brudnych plam z realizmu i bez przepalania bieli):**
     * Zewnętrzne panele pancerza: chłodna, czysta **złamana biel / bardzo jasna stal (`#E8EEF5`)** z wyraźnym jasnoszaro-błękitnym cel-shadingiem (`#BAC6D6`) i kontrastowym, geometrycznym paskiem akcentowym (np. jasny szary lub turkusowy).
     * Konstrukcja wewnętrzna, lufa, klatka rdzenia, przewody i rękojeść: głęboki **grafit/antracyt (`#232833`)** zamiast czystej czerni `#000000`, aby czarne linie komiksowe pozostały czytelne.
     * Elementy świecące (rdzeń, wskaźnik LED na grzbiecie, wnętrze wylotu): żywy **neonowy cyjan (`#1CE8FF`)** lub **elektryczny fiolet (`#B33BFF`)** – w Roblox Studio będzie można dynamicznie zmieniać kolor `Neon` skryptem przy przełączaniu trybu!
   * **Kreska komiksowa (Inking):** Wyraźne czarne linie podziałów kanciastych płyt pancerza, nity, kratki wentylacyjne oraz opcjonalny obrys **Inverted Hull**.

5. **Modularność (obiekty w jednym pliku eksportu pod `Tool`):**
   * `RiftGun_Body` (kanciasta tylna obudowa, uchwyt wewnętrzny, korpus lufy, klatka ochronna, 4 przednie stabilizatory/emitery, 2 boczne przewody – główny `Handle`).
   * `RiftGun_CoreGlass` (opcjonalna, prosta przezroczysta osłona komory rdzenia – `CanCollide = false`, `Massless = true`).
   * `RiftGun_Energy_Neon` (wewnętrzny rdzeń energetyczny, pasek statusu LED na górze obudowy, końcówki emiterów i świecący pierścień wewnątrz lufy – oddzielny obiekt pod materiał `Neon` w Roblox, umożliwiający łatwą zmianę koloru w skryptach!).
   * `RiftGun_Outline` (opcjonalny czarny obrys komiksowy `Inverted Hull` – `CanCollide = false`, `Massless = true`, `DoubleSided = false`).

---

### INSTRUKCJA KROK PO KROKU

#### Krok 1: Przygotowanie sceny i symetrii
1. Wyczyść scenę, ustaw jednostki metryczne (`metric`, scale `1.0`) i utwórz kolekcję `RiftLauncher_Comic_Roblox`.
2. Modeluj całą konstrukcję w pełnej symetrii lewo–prawo z aktywnym modyfikatorem `Mirror` (oś `X`, `Clipping = True`).

#### Krok 2: Kanciasta tylna obudowa i wewnętrzny uchwyt (`RiftGun_Body`)
1. **Heksagonalna obudowa pancerza (Copyright-Safe Remix):**
   * Zamiast gładkiego jajka utwórz z tyłu (`+Y`) wydłużoną, zwężającą się ku tyłowi bryłę o **8- lub 6-kątnym, ściętym przekroju** (długość ok. **0,32 m**, szerokość **0,24 m**, wysokość **0,22 m**).
   * Podziel ją na wyraźne, fazowane panele boczne i górny grzbiet (`Bevel` 1 segment), z lekkim podcięciem w dolnej części, tworzącym otwartą przestrzeń na przedramię i dłoń gracza.
   * Na górnym, lekko ściętym grzbiecie wykonaj prostokątną, ciemną wnękę (długość ok. `0,10 m`, szerokość `0,04 m`) na segmentowany pasek statusu LED.
2. **Uchwyt wewnętrzny:**
   * Wewnątrz dolnego otworu tylnej obudowy (dokładnie w punkcie `(0, 0, 0)`) wymodeluj masywną, ciemnografitową rękojeść pistoletową z prostym spustem, połączoną z wewnętrzną ramą urządzenia.

#### Krok 3: Środkowa komora rdzenia i boczne przewody (`RiftGun_Body`, `RiftGun_CoreGlass`)
1. **Klatka rdzenia energetycznego:**
   * Między tylną obudową a przednią lufą wymodeluj otwartą, mechaniczną sekcję środkową (długość ok. **0,22 m**) opartą na dwóch ciemnografitowych pierścieniach bazowych oraz **4 masywnych, skośnych żebrach/prętach klatki** (rozmieszczonych symetrycznie w układzie „X”).
   * Na dolnej części komory dodaj krótki, kanciasty, biały panel wzmacniający/osłonę (zamiast długiej, obłej łyżki z referencji).
   * Opcjonalnie otocz rdzeń prostym, 12-kątnym przezroczystym cylindrem (`RiftGun_CoreGlass`).
2. **Zintegrowane przewody boczne:**
   * Po lewej i prawej stronie poprowadź po jednym grubym, krótkim przewodzie zasilającym (8-kątna rurka z 3–4 pierścieniami wzmacniającymi), wychodzącym z kanciastego gniazda na boku tylnej obudowy i wchodzącym ciasno w tylny pierścień lufy.

#### Krok 4: Przednia lufa i 4 masywne emitery magnetyczne (`RiftGun_Body`)
1. **Moduł wylotowy (Lufa):**
   * Z przodu komory rdzenia (`-Y`) wymodeluj masywny, schodkowy, ciemnografitowy blok lufy (cylindry 16–18 wierzchołków, długość ok. **0,18 m**, średnica zwężająca się od `0,17 m` do `0,13 m`) z wyraźnymi, fazowanymi pierścieniami chłodzącymi i głębokim wcięciem w środku wylotu.
2. **4 symetryczne emitery/stateczniki (Copyright-Safe Remix):**
   * Zamiast 3 cienkich, łamanych pajęczych szczypiec zamontuj na przednim pierścieniu lufy **4 krótkie, grube, kanciaste ramiona/płetwy skupiające** rozłożone równomiernie co 90° w układzie **„X”** (45°, 135°, 225°, 315°).
   * Każde ramię (długość ok. `0,16 m`) wystaje lekko przed wylot lufy i zagina się ostro do środka ku osi strzału, posiada fazowane białe nakładki pancerne oraz małe, ciemne gniazdo na końcówce.
3. Zaaplikuj modyfikator `Mirror` i połącz wszystkie elementy konstrukcyjne w jeden czysty obiekt `RiftGun_Body`.

#### Krok 5: Elementy energetyczne i świecące (`RiftGun_Energy_Neon`)
1. **Rdzeń plazmowy/kryształowy:** W samym środku klatki środkowej wymodeluj fasetowany, podłużny rdzeń energetyczny (8–12-kątny kryształ lub cewka z 3 świecącymi pierścieniami), wyraźnie widoczny między ciemnymi żebrami klatki.
2. **Górny pasek statusu LED:** W prostokątnej wnęce na górze tylnej obudowy umieść 3–4 wyraźne, lekko wypukłe prostokątne segmenty świetlne.
3. **Akcenty wylotowe:** Dodaj świecący pierścień wewnątrz głębokiego wylotu lufy oraz małe punkty świetlne na wewnętrznych końcówkach wszystkich 4 przednich emiterów.
4. Połącz te elementy w jeden obiekt `RiftGun_Energy_Neon` – dzięki temu w Roblox Studio zmienisz jednym poleceniem w skrypcie kolor całego oświetlenia broni (np. z cyjanowego na fioletowy lub złoty).

#### Krok 6: Komiksowy obrys – Inverted Hull (`RiftGun_Outline`) [Opcjonalnie]
1. Zduplikuj `RiftGun_Body` i nazwij kopię `RiftGun_Outline` (**pomiń** `RiftGun_Energy_Neon` oraz przezroczyste `RiftGun_CoreGlass`).
2. Dodaj modyfikator `Solidify`:
   * `Thickness`: `-0.004` do `-0.0055 m`.
   * Zaznacz `Flip Normals = True`, zaaplikuj modyfikator i usuń pierwotną, wewnętrzną warstwę poligonów (usuń też ewentualne ścianki blokujące otwór lufy).
3. Przypisz matowy czarny materiał (`#0D1014`, w Roblox `DoubleSided = false`).

#### Krok 7: UV Mapping i teksturowanie (Styl komiksowy)
1. **Atlas tekstur (`1024×1024 px`, PNG) dla `RiftGun_Body`:**
   * **Zero logotypów i napisów!**
   * Białe, fasetowane płyty pancerza: czysta, chłodna złamana biel z ostrymi, płaskimi cieniami cel-shaded w załamaniach i delikatnym, geometrycznym paskiem akcentowym (np. szaro-błękitnym) na bokach.
   * **Kreska komiksowa (Inking):** Wyraźne czarne linie podziałów płyt pancerza, zarysowane kratki wentylacyjne z boku obudowy, stylizowane śruby/nity w narożnikach oraz jasne rozjaśnienia krawędziowe (edge highlights) na ciemnografitowej lufie, klatce i przewodach.
   * Opcjonalnie dodaj w teksturze bardzo subtelne, stylizowane cieniowanie krawędziowe (bez realistycznego brudu i rys).

#### Krok 8: Finalizacja i eksport do Roblox
1. Upewnij się, że środek wewnętrznej rękojeści leży dokładnie na `(0, 0, 0)` i wykonaj `Ctrl + A` -> **Apply All Transforms** (Location, Rotation, Scale).
2. Dla wszystkich obiektów (poza `RiftGun_Outline`) przelicz normalne na zewnątrz (`Shift + N`), wyczyść zdublowane wierzchołki (`Merge by Distance`) i sprawdź budżet trójkątów (cel: **1 800 – 3 400 tris** bez obrysu).
3. Włącz triangulację przy eksporcie i wyeksportuj cały model jako **`.fbx`** (lub `.glb`):
   * `Selected Objects`: zaznaczone
   * `Apply Scalings`: `FBX Units Scale`
   * `Geometry -> Smoothing`: `Face` lub `Edge`
   * `Path Mode`: `Copy` + `Embed Textures`.

---

### CHECKLISTA WERYFIKACYJNA (SPRAWDŹ PRZED ZAKOŃCZENIEM)
- [ ] Model jest w **100% wolny od praw autorskich**: brak jakichkolwiek logotypów, brak gładkiej jajowatej tylnej skorupy, brak 3 pajęczych chwytaków z luźnymi wężykami i brak dolnej obłej osłony.
- [ ] Zastosowano autorski, kanciasty design sci-fi: fasetowana heksagonalna obudowa tylna, klatka z 4 żebrami wokół świecącego rdzenia, 2 krótkie zintegrowane przewody boczne, 4 masywne emitery w układzie „X” i prostokątny pasek statusu LED na grzbiecie.
- [ ] Wszystkie elementy świecące są połączone w osobny obiekt `RiftGun_Energy_Neon`, co pozwala dynamicznie zmieniać kolor energii w Roblox Studio.
- [ ] Broń jest wyprostowana poziomo (wylot w stronę `-Y`, Origin w środku uchwytu), a liczba trójkątów mieści się w przedziale **1 800 – 3 400 tris** (bez obrysu).
