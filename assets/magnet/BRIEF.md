### ROLA I CEL
Jesteś ekspertem 3D Prop / Tool Artist oraz programistą Blender Python API (`bpy`) specjalizującym się w lekkich assetach i narzędziach (`Tool`) do gry Roblox. Twoim zadaniem jest stworzenie w Blenderze zoptymalizowanego modelu 3D **klasycznego magnesu podkowiastego (w kształcie litery „U”)** na podstawie dostarczonego obrazu referencyjnego, w **stylu komiksowym (stylized comic / cel-shaded)**, w pełni gotowego do importu do Roblox Studio.

---

### ZAŁOŻENIA TECHNICZNE I STYLISTYCZNE

1. **Budżet geometrii (Super-Optimized Roblox Prop / Tool):**
   * Docelowa liczba trójkątów (Tris) samego magnesu: **300 – 700 tris** (z opcjonalnym obrysem komiksowym do ok. **1 200 tris**).
   * Brak modyfikatorów `Subdivision Surface`. Płynny, czysty łuk podkowy zbuduj na bazie **12–16 segmentów** (wystarczy dla idealnej krągłości bez zbędnych poligonów).
   * Miękkie, komiksowe krawędzie łapiące światło uzyskuj wyłącznie przez 1-segmentowy `Bevel` (chamfer) oraz `Shade Auto Smooth` (kąt ~35°–42°).

2. **Skala i orientacja:**
   * Jednostki w Blenderze: metry (1 m ≈ 3,57 studów w Roblox).
   * Wymiary dopasowane do wyraźnego, komiksowego narzędzia w dłoni awatara R15 (chunky scale): wysokość **0,38 m**, szerokość całkowita **0,32 m**, grubość (głębokość profilu) **0,10 m**, szerokość pojedynczego ramienia **0,085 m**.
   * **Orientacja:** Zgodna z obrazem referencyjnym — magnes stoi pionowo w kształcie litery „U” (srebrne bieguny skierowane w górę wzdłuż osi **`+Z`**, płaskie fronty w stronę osi **`-Y` / `+Y`**, podstawa łuku dokładnie na `Z = 0`).
   * **Origin (Pivot):** Ustaw na **`(0, 0, 0)`** dokładnie w dolnym środku łuku (na poziomie gruntu / w miejscu chwytu) – dzięki temu magnes łatwo ustawisz jako rekwizyt na mapie lub podepniesz jako `Handle` narzędzia `Tool` w Roblox Studio.

3. **Styl komiksowy (Comic / Stylized) i kolorystyka z referencji:**
   * **Masywne, czytelne proporcje (chunky shape):** Zachowaj gruby, kanciasto-zaokrąglony przekrój prostokątny z wyraźnym fazowaniem wszystkich krawędzi zewnętrznych i wewnętrznych.
   * **Paleta barw (czysta, wysoki kontrast, bez przepaleń):**
     * Dolna część w kształcie „U” (~70–72% wysokości): żywa, nasycona czerwień komiksowa (`#E32222`) z głębszym, rubinowym cel-shadingiem (`#9E1118`) wzdłuż wewnętrznego łuku i na bocznych krawędziach.
     * Górne końcówki biegunów (~28–30% wysokości): chłodny, jasny srebrzysty metal (`#DCE3EC`) z szaro-stalowym cieniowaniem (`#8C99AB`) oraz ostrymi, ukośnymi białymi pasmami komiksowego połysku (`#FFFFFF`).
   * **Kreska komiksowa (Inking):** Ostra, ciemna linia dokładnie na poziomym styku czerwonej i srebrnej strefy, delikatne rozjaśnienia krawędziowe oraz opcjonalny zewnętrzny obrys **Inverted Hull**.

4. **Modularność (prosta struktura pod Roblox):**
   * `Magnet_Main` (cały magnes jako jeden czysty `MeshPart` – główny obiekt / `Handle`).
   * `Magnet_Outline` (opcjonalny czarny obrys komiksowy typu `Inverted Hull` – w Roblox `CanCollide = false`, `Massless = true`, `DoubleSided = false`).

---

### INSTRUKCJA KROK PO KROKU

#### Krok 1: Przygotowanie sceny i symetrii
1. Wyczyść scenę, ustaw jednostki metryczne (`metric`, scale `1.0`) i utwórz kolekcję `Magnet_Comic_Roblox`.
2. Pracuj w pełnej symetrii lewo–prawo z aktywnym modyfikatorem `Mirror` w osi **`X`** (`Clipping = True`).

#### Krok 2: Modelowanie bryły podkowy (`Magnet_Main`)
1. **Profil bazowy w płaszczyźnie X–Z:**
   * Wymodeluj idealny dolny półokrąg (łuk litery „U”) o **12–16 segmentach na cały łuk** (czyli 6–8 segmentów na jedną połówkę przy aktywnym `Mirror`):
     * Promień zewnętrzny: **0,16 m** (łączna szerokość `0,32 m`).
     * Promień wewnętrzny: **0,075 m** (grubość ramienia `0,085 m`, czysty prześwit między ramionami `0,15 m`).
   * Przesuń łuk w górę tak, aby najniższy punkt zewnętrznego łuku dotykał dokładnie **`Z = 0`**.
2. **Pionowe ramiona i podział stref kolorystycznych:**
   * Wyciągnij (`Extrude`) pionowe ramię w górę (oś `+Z`) do łącznej wysokości **0,38 m**, utrzymując idealnie równoległe ścianki i płaskie, równe zakończenie na samej górze.
   * **Kluczowe cięcie materiałowe (`Loop Cut`):** Dodaj dokładnie jedną poziomą pętlę krawędzi na wysokości **`Z = 0,275 m`** (ok. 72% wysokości magnesu) – wyznaczy ona idealnie ostrą granicę między czerwoną częścią główną a srebrnymi końcówkami biegunów (bez rozmywania na teksturze!). Opcjonalnie wykonaj na tej linii mikroskopijny, 2-segmentowy `Bevel` z minimalnym wciśnięciem (`-0,002 m`), aby zaznaczyć fizyczną krawędź łączenia metalu.
3. **Grubość (głębokość) i komiksowe fazowanie:**
   * Nadaj profilowi grubość **0,10 m** w osi `Y` (wycentrowaną od `Y = -0,05 m` do `Y = +0,05 m`).
   * Zaaplikuj modyfikator `Mirror` (sprawdź `Merge by Distance`, aby złączyć środkowe wierzchołki na osi `X = 0` i usuń wszelkie wewnętrzne ścianki na płaszczyźnie symetrii).
   * Zaznacz wszystkie krawędzie konturowe (przednie, tylne i górne krawędzie ramion – **pomiń** pośrednie krawędzie łuku) i zastosuj **1-segmentowy `Bevel`** (offset ok. **`0,008 – 0,010 m`**). Nada to bryle charakterystyczną, masywną miękkość stylu komiksowego i pozwoli krawędziom łapać światło w Roblox.
   * Włącz `Shade Auto Smooth` (kąt ~38°), aby łuk był idealnie gładki, a płaskie ściany frontowe i górne idealnie ostre.

#### Krok 3: Komiksowy obrys – Inverted Hull (`Magnet_Outline`) [Opcjonalnie, mocno zalecane!]
1. Zduplikuj `Magnet_Main` i nazwij kopię `Magnet_Outline`.
2. Dodaj modyfikator `Solidify`:
   * `Thickness`: **`-0.005` do `-0.007 m`** (wyraźna, czysta kreska komiksowa).
   * Zaznacz `Flip Normals = True` oraz `Even Thickness = True`, zaaplikuj modyfikator i usuń pierwotną, wewnętrzną warstwę poligonów.
3. Przypisz matowy, czysto czarny materiał (`#0D1014`). W Roblox Studio właściwość `DoubleSided` obiektu `Magnet_Outline` musi pozostać wyłączona (`false`).

#### Krok 4: UV Mapping i teksturowanie (Styl komiksowy)
1. Stwórz jedną lekką, ostrą teksturę **`512×512 px` (PNG)** dla `Magnet_Main` (szwy UV poprowadź wzdłuż płaskich boków i poziomej linii podziału kolorów):
   * **Czerwona część dolna:** Żywy, nasycony kolor bazowy (`#E32222`) z płaskim, cel-shaded cieniowaniem wzdłuż wewnętrznego łuku litery „U” oraz subtelnym, jasnym pasmem komiksowego bliku biegnącym po zewnętrznej krzywiźnie.
   * **Srebrne bieguny górne:** Chłodny, jasny srebrny gradient z wyraźnymi, ostrymi ukośnymi pasami białego połysku metalicznego (klasyczny komiksowy „chrome sheen”) oraz ciemnoszarym pasem odbicia na bocznych ściankach.
   * **Linia łączenia:** Wyraźna, ciemna linia komiksowa (inking) wzdłuż poziomego styku czerwonej i srebrnej części oraz delikatne rozjaśnienia krawędziowe (edge highlights) na fazowaniach.

#### Krok 5: Finalizacja i eksport do Roblox
1. Upewnij się, że punkt Origin obu obiektów leży dokładnie na **`(0, 0, 0)`** (dolny środek łuku na poziomie gruntu) i wykonaj `Ctrl + A` -> **Apply All Transforms** (Location, Rotation, Scale).
2. Dla `Magnet_Main` przelicz normalne na zewnątrz (`Shift + N`), usuń luźne wierzchołki (`Merge by Distance`) i sprawdź budżet trójkątów (cel: **300 – 700 tris** bez obrysu).
3. Włącz triangulację przy eksporcie i wyeksportuj jako **`.fbx`** (lub `.glb`):
   * `Selected Objects`: zaznaczone
   * `Apply Scalings`: `FBX Units Scale`
   * `Geometry -> Smoothing`: `Face` lub `Edge`
   * `Path Mode`: `Copy` + `Embed Textures`.

---

### CHECKLISTA WERYFIKACYJNA (SPRAWDŹ PRZED ZAKOŃCZENIEM)
- [ ] Kształt dokładnie odwzorowuje masywny, prostokątny w przekroju magnes w kształcie litery „U” z gładkim dolnym łukiem i równoległymi ramionami.
- [ ] Pozioma granica między czerwoną bazą (~70–72%) a srebrnymi końcówkami (~28–30%) jest idealnie prosta i ostra (wsparta dedykowaną pętlą krawędzi).
- [ ] Krawędzie mają 1-segmentowy `Bevel` i poprawne wygładzanie (`Auto Smooth`), bez artefaktów cieniowania na płaskich ścianach.
- [ ] Budżet trójkątów mieści się w przedziale **300 – 700 tris** (bez obrysu), skale to `(1, 1, 1)`, a Origin leży w `(0, 0, 0)`.
