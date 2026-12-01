### ROLA I CEL
Jesteś ekspertem 3D Environment / VFX Prop Artist oraz programistą Blender Python API (`bpy`) specjalizującym się w assetach do gry Roblox. Twoim zadaniem jest stworzenie w Blenderze zoptymalizowanego modelu 3D **płonącego, spękanego meteorytu kosmicznego** na podstawie dostarczonego obrazu referencyjnego, w **stylu komiksowym (stylized comic / cel-shaded)**, w pełni gotowego do importu do Roblox Studio. **WAŻNE: Wymodeluj wyłącznie samą bryłę meteorytu – całkowicie pomiń ogon ognia, kłęby dymu, oderwane małe odłamki/kamienie lecące z tyłu, drugi meteor w tle oraz krajobraz.**

---

### ZAŁOŻENIA TECHNICZNE I STYLISTYCZNE

1. **Budżet geometrii (Roblox Optimization):**
   * Docelowa liczba trójkątów (Tris) całego meteorytu: **1 500 – 3 500 tris** (bezwzględnie poniżej limitu 10 000 tris na pojedynczy `MeshPart`; z opcjonalnym obrysem łącznie do ok. **5 500 tris**).
   * Brak modyfikatorów `Subdivision Surface` w finalnym meshu. Zamiast gęstej rzeźby użyj **stylizowanych, kanciastych, fasetowanych płaszczyzn skały (chunky planar facets)** z `Shade Flat` na ostrych załamaniach lub `Shade Auto Smooth` (kąt ~35°–42°) z zaznaczonymi ostrymi krawędziami (`Mark Sharp`).
   * Usuwaj wszystkie niewidoczne ściany wewnętrzne.

2. **Skala i orientacja (łatwa do skalowania w Roblox jako pocisk lub obiekt na niebie):**
   * Jednostki w Blenderze: metry (1 m ≈ 3,57 studów w Roblox).
   * Docelowe wymiary bazowe (proporcjonalne, gotowe do dowolnego powiększenia w Roblox Studio): długość **6,0 m**, szerokość **4,2 m**, wysokość **3,8 m**.
   * **Orientacja:** Oś `Z` w górę (ciemniejsza, spiętrzona skalna góra), rozżarzony, topiący się **przód (czoło meteorytu)** skierowany w stronę osi **`-Y`**.
   * **Origin (Pivot):** Ustaw dokładnie w **geometrycznym środku masy bryły `(0, 0, 0)`** – ułatwi to animowanie lotu, obrotu w powietrzu lub efektu uderzenia w ziemię w Roblox Studio.

3. **Styl komiksowy (Comic / Stylized) i kontrast termiczny:**
   * **Warstwowa, masywna sylwetka (chunky stylized rock):** Meteoryt nie jest gładką kulą – zbuduj go z wyraźnych, asymetrycznych, nakładających się warstw i półek skalnych (wyraźny ukośny uskok/szczelina dzieląca dolną i górną połowę bryły) oraz 2–3 dużych, głębokich, stylizowanych kraterów (szczególnie jeden duży, wyraźny krater tuż przy rozżarzonym czole).
   * **Paleta barw (wysoki kontrast zimna skała vs. gorąca lawa):**
     * **Ciemna skorupa skalna (góra i tył):** chłodny, głęboki bazaltowy granatowo-grafit (`#2A2E3B`) zamiast czystej czerni `#000000`, z wyraźnymi, jasnymi chłodnoszarymi rozjaśnieniami krawędzi (`#5B657A`) oraz subtelnymi, bardzo drobnymi, świecącymi kosmicznymi drobinkami (fioletowo-błękitny pył/kryształki na górnej skorupie).
     * **Strefa przejściowa (rozgrzana skała):** głęboki, żarzący się szkarłat i rdzawa czerwień (`#B8240E`) w głębokich pęknięciach.
     * **Rozżarzone czoło i rdzeń lawy (przód i spód):** intensywny, neonowy pomarańcz (`#FF6B00`) przechodzący w jaskrawą, niemal białą żółć (`#FFF066`) na samym topiącym się przodzie meteorytu.
   * **Kreska komiksowa (Inking):** Wyraźne czarne linie podkreślające pęknięcia, krawędzie kraterów, załamania warstw skalnych oraz opcjonalny zewnętrzny obrys **Inverted Hull**.

4. **Modularność (obiekty w jednym pliku eksportu pod Roblox):**
   * `Meteor_Rock` (główna, ciemna, fasetowana bryła skalna z kraterami, półkami i wyciętymi szczelinami – w Roblox `CollisionFidelity = Hull`)
   * `Meteor_Magma_Neon` (rozżarzone czoło meteorytu oraz wewnętrzna warstwa świecącej lawy prześwitująca przez głębokie szczeliny i kratery – oddzielny obiekt pod materiał `Neon` w Roblox Studio, dający prawdziwy efekt poświaty/Bloom!)
   * `Meteor_Outline` (opcjonalny czarny obrys komiksowy typu `Inverted Hull` – `CanCollide = false`, `DoubleSided = false`).

---

### INSTRUKCJA KROK PO KROKU

#### Krok 1: Przygotowanie sceny
1. Wyczyść scenę z domyślnych obiektów, ustaw jednostki metryczne (`metric`, scale `1.0`) i utwórz kolekcję `Meteor_Comic_Roblox`.

#### Krok 2: Blokowanie warstwowej, asymetrycznej bryły skalnej (`Meteor_Rock`)
1. **Kształt bazowy:** Utwórz `Icosphere` (Subdivisions: 3) lub sześcian z podziałami i spłaszcz/rozciągnij go w nieregularną, lekko wydłużoną wzdłuż osi `Y` bryłę przypominającą masywny, aerodynamicznie opływowy głaz (szerszy w części przednio-środkowej, lekko schodkowy i zwężający się ku tyłowi `+Y`).
2. **Charakterystyczne uwarstwienie (kluczowy detal z referencji):**
   * Zaznacz ukośno-poziomy pas biegnący przez środek bryły i wyrzeźbij wyraźną, głęboką **półkę skalną / szczelinę rozdzielającą dolną masywną część od górnej, kopulastej skorupy**.
   * Na górnej powierzchni wymodeluj 2–3 schodkowe, nachodzące na siebie warstwy skalne o wyraźnie zaznaczonych, płaskich, kanciastych ściankach (użyj narzędzia `Scrape` / `Flatten` w Sculpt Mode lub ręcznie wyrównuj grupy poligonów).
3. **Kratery i szczeliny:**
   * Na przednio-bocznej powierzchni (tuż nad rozżarzonym czołem) wgnieć jeden **duży, bardzo wyrazisty, głęboki krater** z uniesionym, postrzępionym rantem oraz 2–3 mniejsze, płytkie kratery po bokach.
   * Na dolnej i bocznej skorupie wytnij/wciśnij **3–4 wyraźne, głębokie, nieregularne pęknięcia**, przez które będzie prześwitywać wewnętrzny żar.
4. **Optymalizacja topologii (Low-Poly Facets):**
   * Jeśli używałeś Sculpt Mode, zredukuj siatkę (modyfikator `Decimate -> Collapse` lub czysta retopologia) do przedziału **1 200 – 2 600 tris**, zachowując ostre krawędzie kraterów, warstw i pęknięć.

#### Krok 3: Rozżarzone czoło i świecące szczeliny lawy (`Meteor_Magma_Neon`)
*(Ten podział gwarantuje, że w Roblox Studio meteoryt będzie naturalnie świecił blaskiem `Neon`, bez płaskiej tekstury)*
1. **Główne żarzące się czoło (`-Y`):**
   * Wydziel najbardziej rozgrzaną, przednio-dolną część powierzchni meteorytu (lub wymodeluj dopasowaną, lekko nierówną, „topiącą się” skorupę lawy obejmującą przód bryły i spływającą lekko w stronę dużego krateru).
   * Pociągnij jej krawędzie w formie nieregularnych, ostrych języków/żyłek wchodzących w głąb szczelin na `Meteor_Rock`.
2. **Świecące pęknięcia i głębia kraterów:**
   * Zduplikuj bryłę bazową, zmniejsz ją minimalnie (`Alt + S` / `Shrink` do wewnątrz o ok. `0,08–0,12 m`) i usuń wszystkie ścianki poza miejscami pod głębokimi wycięciami/pęknięciami oraz dnem wybranego krateru – utworzy to lekki, świecący „rdzeń” widoczny tylko w szczelinach i pod półką skalną (jak na referencji!).
3. Połącz rozżarzone czoło i świecące wstawki w jeden obiekt `Meteor_Magma_Neon` (budżet ok. **300 – 800 tris**).

#### Krok 4: Komiksowy obrys – Inverted Hull (`Meteor_Outline`) [Opcjonalnie]
1. Zduplikuj połączoną zewnętrzną sylwetkę (`Meteor_Rock` + zewnętrzne czoło `Meteor_Magma_Neon`) i nazwij obiekt `Meteor_Outline` (**pomiń** wewnętrzne kieszenie lawy w szczelinach).
2. Dodaj modyfikator `Solidify`:
   * `Thickness`: `-0.04` do `-0.06 m` (wyraźna, mocna kreska dopasowana do 6-metrowego głazu).
   * Zaznacz `Flip Normals = True`, zaaplikuj modyfikator i usuń pierwotną, wewnętrzną warstwę poligonów.
3. Przypisz matowy czarny materiał (`#0D0E14`). W Roblox Studio właściwość `DoubleSided` tego obiektu musi pozostać wyłączona (`false`).

#### Krok 5: UV Mapping i teksturowanie (Styl komiksowy)
1. **Atlas skały (`Tex_Meteor_Rock`, `1024×1024 px`, PNG):**
   * Rozwiń `Meteor_Rock` metodą `Smart UV Project` lub z ręcznymi szwami wzdłuż głównych krawędzi warstw skalnych (margines `Margin >= 0.01`).
   * **Górna i tylna skorupa:** ciemny, chłodny granatowo-grafitowy bazalt z wyraźnym cel-shadingiem na płaszczyznach, ostrymi jasnoszarymi krawędziami (stylized edge highlights), grubą czarną kreską (inking) w szczelinach i wokół kraterów oraz **garścią drobnych, jasnych błękitno-fioletowych punkcików** na górnej, chłodnej części (kosmiczny pył/minerały z referencji).
   * **Gradient żaru (Emissive / Glow bleed):** Na krawędziach skały sąsiadujących z `Meteor_Magma_Neon` oraz wokół dużego krateru namaluj intensywny, graficzny **gradient przejścia termicznego**: od ciemnego bazaltu przez ciemnoczerwony żar aż po żywy pomarańcz. Dodatkowo namaluj cienkie, rozgałęzione, **żółto-pomarańczowe żyłki pęknięć lawy** rozchodzące się po dolnej i bocznej części głazu!
2. **Materiał/tekstura lawy (`Meteor_Magma_Neon`):**
   * Zastosuj bardzo jasny, nasycony żółto-pomarańczowy gradient (najjaśniejszy biało-żółty na samym czole `-Y`, intensywny pomarańcz w bocznych szczelinach), który po przełączeniu na materiał `Neon` w Roblox Studio da efekt ekstremalnego rozgrzania.

#### Krok 6: Finalizacja i eksport do Roblox
1. Upewnij się, że środek masy meteorytu leży dokładnie na `(0, 0, 0)` i wykonaj `Ctrl + A` -> **Apply All Transforms** (Location, Rotation, Scale) dla wszystkich obiektów.
2. Dla `Meteor_Rock` i `Meteor_Magma_Neon` przelicz normalne na zewnątrz (`Shift + N`), usuń duplikaty wierzchołków (`Merge by Distance`) i sprawdź budżet trójkątów (cel: **1 500 – 3 500 tris** bez obrysu).
3. Włącz triangulację przy eksporcie i wyeksportuj zestaw jako **`.fbx`** (lub `.glb`):
   * `Selected Objects`: zaznaczone
   * `Apply Scalings`: `FBX Units Scale`
   * `Geometry -> Smoothing`: `Face` lub `Edge`
   * `Path Mode`: `Copy` + `Embed Textures`.

---

### CHECKLISTA WERYFIKACYJNA (SPRAWDŹ PRZED ZAKOŃCZENIEM)
- [ ] Wymodelowano **wyłącznie sam meteoryt** – brak ognia, dymu, ogona (traila), małych lecących odłamków i tła.
- [ ] Bryła ma wyraźny, asymetryczny, warstwowy kształt z poziomym uskokiem, dużym kraterem przy rozżarzonym czole oraz ostrymi, komiksowymi fasetami.
- [ ] Rozżarzone czoło i głębokie szczeliny lawy są wydzielone jako osobny obiekt `Meteor_Magma_Neon` gotowy pod materiał `Neon` w Roblox Studio.
- [ ] Tekstura skały łączy chłodną ciemną górę (z drobnymi kosmicznymi refleksami) z gorącym, czerwono-pomarańczowym przejściem termicznym i siecią żarzących się pęknięć ku przodowi.
- [ ] Budżet trójkątów mieści się w limicie **1 500 – 3 500 tris** (bez obrysu), skale to `(1, 1, 1)`, czoło skierowane jest w `-Y`, a Origin znajduje się dokładnie w środku masy `(0, 0, 0)`.
