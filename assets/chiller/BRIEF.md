### ROLA I CEL
Jesteś ekspertem 3D Prop Artist oraz programistą Blender Python API (`bpy`) specjalizującym się w interaktywnych urządzeniach do gry Roblox. Twoim zadaniem jest stworzenie w Blenderze zoptymalizowanego modelu 3D **pionowej, oszronionej chłodziarki / zamrażarki kriogenicznej** na podstawie dostarczonego obrazu referencyjnego, w **stylu komiksowym (stylized comic / cel-shaded)**, w pełni gotowego do importu do Roblox Studio. **KLUCZOWE WYMAGANIA:**
1. **Zero szyldów i napisów marek:** Całkowicie usuń logo i napis „IceBOX” z dolnej części frontu – pozostaw tam czystą, ciemną obudowę.
2. **Interaktywny górny ekranik:** Zachowaj czarny panel wyświetlacza w górnej części frontu i wymodeluj go jako **oddzielną, idealnie płaską powierzchnię pod `SurfaceGui` w Roblox Studio**, bez wypalonych na stałe cyfr na teksturze, aby wyświetlany tekst i parametry mogły się dynamicznie zmieniać w trakcie gry.

---

### ZAŁOŻENIA TECHNICZNE I STYLISTYCZNE

1. **Budżet geometrii (Roblox Optimization):**
   * Docelowa liczba trójkątów (Tris) całego urządzenia: **700 – 1 600 tris** (z opcjonalnym obrysem komiksowym łącznie do ok. **2 500 tris**).
   * Brak modyfikatorów `Subdivision Surface`. Gładkie, komiksowe krawędzie obudowy i zaokrąglonej ramki ekranu uzyskuj wyłącznie przez 1-segmentowy `Bevel` (chamfer) oraz `Shade Auto Smooth` (kąt ~35°–42°).
   * Okrągłe gumowe nóżki buduj na bazie cylindrów o **10–12 wierzchołkach**. Usuwaj niewidoczne ściany na stykach i od spodu korpusu.

2. **Skala i orientacja:**
   * Jednostki w Blenderze: metry (1 m ≈ 3,57 studów w Roblox).
   * Docelowe wymiary urządzenia (czytelna skala względem awatara R15): wysokość **1,65 m**, szerokość **0,68 m**, głębokość **0,68 m**.
   * **Orientacja:** Oś `Z` w górę, front z ekranem skierowany dokładnie w stronę osi **`-Y`**.
   * **Origin (Pivot):** Ustaw na **`(0, 0, 0)`** na poziomie gruntu (`Z = 0` pod nóżkami) dokładnie w środku podstawy – z wyjątkiem ekranu `Chiller_ScreenFace`, którego Origin ustaw w geometrycznym środku samej płaszczyzny wyświetlacza.

3. **Styl komiksowy (Comic / Stylized) i paleta barw:**
   * **Masywne, czytelne kształty (chunky prop):** Delikatnie pogrub fazowania obudowy, ramkę górnego wyświetlacza oraz bryły szronu i sopli lodu w narożnikach, aby urządzenie miało bardzo wyrazistą sylwetkę.
   * **Paleta barw (bez czystej czerni `#000000`):**
     * Główna obudowa: matowy, ciemny grafit z lekkim chłodnym odcieniem (`#262B34`) oraz jaśniejszymi, stalowoszarymi krawędziami cel-shaded (`#414959`), aby czarna kreska komiksowa pozostała wyraźna.
     * Ramka i tło ekranu: bardzo głęboki, błyszczący ciemny granat-grafit (`#0D1017`).
     * Warstwy szronu, lodu i sople w narożnikach: kontrastowa lodowa biel (`#ECF8FF`) z ostrymi, fasetowymi cieniami w kolorze lodowego błękitu i cyjanu (`#7FD6FF` / `#389FE0`).
     * Nóżki: ciemny grafit (`#1C2026`).
   * **Kreska komiksowa (Inking):** Wyraźne czarne linie podkreślające pionowe krawędzie szafki, obrys wnęki ekranu, załamania brył lodu oraz opcjonalny obrys zewnętrzny **Inverted Hull**.

4. **Modularność pod Roblox (KLUCZOWA dla zmieniającego się tekstu!):**
   * `Chiller_Body` (główna pionowa obudowa bez żadnych szyldów/logo, 4 nóżki u dołu, tylny panel wentylacyjny oraz zaokrąglona wnęka/ramka na górny wyświetlacz – w Roblox `CollisionFidelity = Box`)
   * `Chiller_IceFrost` (stylizowane, kanciaste nawisy szronu i ostre kryształy lodu na narożnikach – oddzielny obiekt, który w Roblox może otrzymać materiał `Ice` lub lekko przezroczysty `Glass`, `CanCollide = false`)
   * `Chiller_ScreenFace` (**idealnie płaski, prostokątny obiekt pod `SurfaceGui` w Roblox** – osobny `MeshPart` bez wypalonego tekstu na teksturze, umożliwiający dynamiczną zmianę wyświetlanych napisów i cyfr w skryptach Luau!)
   * `Chiller_Outline` (opcjonalny czarny obrys komiksowy `Inverted Hull` wyłącznie dla `Chiller_Body` – **pomiń** `Chiller_ScreenFace`, aby obrys nigdy nie zasłonił `SurfaceGui`!).

---

### INSTRUKCJA KROK PO KROKU

#### Krok 1: Przygotowanie sceny
1. Wyczyść scenę z domyślnych obiektów, ustaw jednostki metryczne (`metric`, scale `1.0`) i utwórz kolekcję `CryoChiller_Comic_Roblox`.

#### Krok 2: Główna obudowa, nóżki i wnęka ekranu (`Chiller_Body`)
1. **Korpus główny:**
   * Utwórz wysoki, smukły prostopadłościan o wymiarach **0,68 m (X) × 0,68 m (Y) × 1,59 m (Z)**, podniesiony na wysokość `Z = 0,06 m` (zostawiając miejsce na nóżki).
   * Zastosuj delikatny, 1-segmentowy `Bevel` na wszystkich krawędziach (offset ok. `0,012 m`).
   * **Dolna część frontu (`-Y`) pozostaje całkowicie gładka – zero wgłębień, naklejek i napisu „IceBOX”.**
2. **Gumowe nóżki (4 szt.):**
   * W 4 narożnikach spodu korpusu umieść 4 niskie, lekko zwężające się ku dołowi cylindry (**12 wierzchołków**, wysokość `0,06 m`, średnica `0,08 m`) dotykające dokładnie płaszczyzny `Z = 0`. Usuń ich niewidoczne dolne i górne ścianki.
3. **Wnęka górnego ekranu:**
   * W górnej części ściany frontowej (`-Y`, wycentrowana w osi `X`, rozciągająca się w pionie od ok. `Z = 1,22 m` do `Z = 1,46 m`, szerokość ok. `0,48 m`) wymodeluj płytką, elegancką wnękę o **zaokrąglonych narożnikach** (3 segmenty `Bevel` na 4 rogach ramki, głębokość wgłębienia ok. `0,018 m`).
   * Wyprofiluj wyraźną, lekko wystającą krawędź ramki wokół ekranu.
4. **Tył urządzenia (`+Y` – wykończenie 360°):**
   * Ponieważ w Roblox gracz może obejść maszynę ze wszystkich stron, dodaj na tylnej ściance prostą, płytką wnękę serwisową z narysowaną na teksturze kratką wentylacyjną i gniazdem zasilania (koszt: ok. 12 tris).

#### Krok 3: Komiksowy szron, lód i sople (`Chiller_IceFrost`)
*(Wierne odwzorowanie charakterystycznego oblodzenia ze zdjęcia, przełożone na kanciasty styl komiksowy)*
1. Wymodeluj asymetryczne, kanciaste, wielopłaszczyznowe (fasetowane) skupiska lodu i zamarzniętego szronu przylegające ciasno do narożników obudowy:
   * **Górny lewy i prawy narożnik frontu:** nieregularne, masywne czapy szronu i lodu zachodzące lekko na górną pokrywę i boki szafki (szczególnie rozbudowane po prawej stronie).
   * **Prawa górna krawędź (tuż poniżej wysokości ekranu):** **2–3 ostre, ukośnie wystające kryształy / sople lodu** odchodzące lekko na zewnątrz prawej krawędzi obudowy (charakterystyczny detal z referencji!).
   * **Dolny prawy narożnik:** największa, postrzępiona, narastająca skośnie ku górze bryła lodu i kryształków obejmująca dolną prawą krawędź frontu i prawy bok.
2. Zastosuj ostre załamania krawędzi (`Shade Flat` lub `Auto Smooth` z kątem ~25°), aby lód wyglądał krystalicznie i komiksowo. Połącz wszystkie bryły lodu w jeden obiekt `Chiller_IceFrost`.

#### Krok 4: Płaszczyzna pod dynamiczny ekran (`Chiller_ScreenFace`) – KLUCZOWE POD ZMIENIAJĄCY SIĘ TEKST
1. Wewnątrz wyciętej wnęki ekranu utwórz **całkowicie płaski, idealnie prostokątny obiekt (`Plane` złożony z dokładnie 4 wierzchołków / 2 tris)** o wymiarach **0,44 m × 0,21 m** (delikatnie mniejszy niż zaokrąglona ramka, aby nie wystawał poza narożniki).
2. Odsuń go o dokładnie **`0,004 m`** przed tylną ściankę wnęki (w stronę `-Y`), co całkowicie wyeliminuje migotanie (Z-fighting) w Roblox Studio.
3. **KRYTYCZNE ZASADY TECHNICZNE POD ROBLOX `SurfaceGui`:**
   * Nie wyginaj tej płaszczyzny i nie nadawaj jej zaokrąglonych narożników w geometrii – `SurfaceGui` w Roblox rozciąga się po prostokątnym Bounding Boxie obiektu (zaokrąglenie ekranu zrobisz przez zaokrągloną ramkę `Chiller_Body` oraz `UICorner` wewnątrz `SurfaceGui`).
   * Ustaw **Origin** obiektu `Chiller_ScreenFace` dokładnie w jego geometrycznym środku, wyzeruj jego rotację `(0, 0, 0)` i upewnij się, że jego normalna celuje dokładnie w **`-Y`** (odpowiada `Enum.NormalId.Front` w Roblox).
   * Nadaj mu jednolity, ciemny, błyszczący materiał tła (`#0A0D14`) – **NIE wypalaj żadnych statycznych cyfr (`88 88`) ani ikon na teksturze tego obiektu!**

---

### SPECYFIKACJA WYGLĄDU EKRANIKU POD ZMIENIAJĄCY SIĘ TEKST (ROBLOX `SurfaceGui`)

Aby ekranik wyglądał dokładnie tak nowocześnie i komiksowo jak w referencji, a jednocześnie pozwalał dowolnie zmieniać tekst (temperaturę, odliczanie, status, komunikaty) w skryptach gry, zbuduj w Roblox Studio na obiekcie `Chiller_ScreenFace` interfejs **`SurfaceGui`** według poniższego projektu:

1. **Ustawienia główne `SurfaceGui`:**
   * `Adornee`: `Chiller_ScreenFace`, `Face`: `Enum.NormalId.Front`.
   * `SizingMode`: `Enum.SurfaceGuiSizingMode.FixedSize`, `CanvasSize`: **`440 × 210`** (idealne proporcje ~2:1 zgodne z ekranem).
   * `LightInfluence = 0` oraz `Brightness = 1.4` – dzięki temu ekran wyraźnie świeci jak prawdziwy wyświetlacz LED nawet w ciemnym pomieszczeniu!
   * Główny `Frame` tła: kolor `#0B0E15`, `UICorner` (`CornerRadius = 18 px`), cienki `UIStroke` (kolor `#2A3446`, grubość `3 px`), plus subtelny ukośny, półprzezroczysty biały pas refleksyjny (`Transparency = 0.92`) imitujący szybę w stylu komiksowym.

2. **Układ elementów na ekranie (2 kolumny inspirowane referencją):**
   * **Lewa strefa (ok. 22% szerokości – statyczne ikony przycisków dotykowych):**
     * Dwie ułożone pionowo, małe, okrągłe ikonki z cienką białobłękitną obwódką (`#A8D8EE`): u góry ikona **Zasilania (Power)**, u dołu ikona **Trybu / Śnieżynki**.
   * **Prawa strefa główna (ok. 78% szerokości – obszar dynamicznych danych):**
     * **Górny rząd – Dynamiczny Tekst Główny (`TextLabel` o nazwie `MainDisplayText`):**
       * Duży, niezwykle czytelny tekst wyśrodkowany w górnej połowie: czcionka cyfrowa/techniczna (`Enum.Font.Arcade`, `Enum.Font.Code` lub `Enum.Font.RobotoMono`, `TextScaled = true`).
       * Kolor tekstu: chłodna, świecąca lodowa biel / jasny cyjan (`#E8FCFF`) z delikatnym ciemnym `UIStroke` dla ostrości.
       * **Przykłady dynamicznych stanów:** `"-18°C"`, `"-40°C"`, `"00:45"`, `"FREEZE!"`, `"FULL"`, `"ERROR"`.
       * *Wskazówka komiksowa:* Przy zmianie wartości w skrypcie zmień kolor tekstu w zależności od stanu (np. lodowy cyjan `#66E8FF` dla mrożenia, jaskrawa zieleń `#5CFF8A` dla gotowości, czerwony `#FF4A4A` dla alarmu/przegrzania).
     * **Dolny rząd – Dynamiczny Pasek Postępu / Statusu:**
       * Na środku okrągła, komiksowa ikonka **cyklu chłodzenia / wirnika** (jak na zdjęciu – dwa wygięte strzałkowe łuki wokół kropki), którą można płynnie obracać w skrypcie (`Rotation`), gdy urządzenie pracuje.
       * Po lewej i prawej stronie ikony po **3–4 małe, prostokątne segmenty LED (klocki paska mocy)** – skrypt może zapalać je kolejno (`BackgroundColor3` z ciemnoszarego `#232B38` na jasny cyjan `#7AEFFF`), pokazując poziom naładowania lub siłę chłodzenia!

---

#### Krok 5: Komiksowy obrys – Inverted Hull (`Chiller_Outline`) [Opcjonalnie]
1. Zduplikuj wyłącznie `Chiller_Body` (oraz opcjonalnie grube bryły `Chiller_IceFrost` – **NIE duplikuj** `Chiller_ScreenFace`!).
2. Zastosuj modyfikator `Solidify`:
   * `Thickness`: **`-0.012` do `-0.016 m`** (wyraźna, estetyczna kreska komiksowa).
   * Zaznacz `Flip Normals = True` i `Even Thickness = True`, zaaplikuj modyfikator i usuń wewnętrzną (pierwotną) warstwę poligonów.
   * **WAŻNE:** Usuń z obrysu ewentualne ścianki wchodzące w obszar wnęki ekranu, aby czarna powłoka nie przysłoniła `SurfaceGui`.
3. Przypisz matowy czarny materiał (`#0D1014`, w Roblox `DoubleSided = false`).

#### Krok 6: UV Mapping i teksturowanie (Styl komiksowy)
1. **Jeden wspólny Atlas tekstur (`1024×1024 px`, PNG) dla `Chiller_Body` i `Chiller_IceFrost`:**
   * **Obudowa (`Chiller_Body`):** Ciemny grafit z subtelnym pionowym cel-shadingiem, ostrymi jasnoszarymi rozjaśnieniami krawędziowymi (edge highlights), czarną kreską wokół wnęki ekranu i tylnej kratki wentylacyjnej. **Całkowicie czysty dół frontu – zero tekstu „IceBOX”.**
   * **Oszronienie na obudowie:** W miejscach styku brył `Chiller_IceFrost` z ciemną szafką namaluj komiksowy, poszarpany efekt białobłękitnego szronu i kropelek chłodu, który płynnie łączy lód z metalem.
   * **Lód (`Chiller_IceFrost`):** Kontrastowe, fasetowe pola lodowej bieli i błękitu z ostrymi białymi krawędziami i ciemnoniebieskimi rysami pęknięć w stylu komiksowym.

#### Krok 7: Finalizacja i eksport do Roblox
1. Dla `Chiller_Body`, `Chiller_IceFrost` i `Chiller_Outline` wykonaj `Ctrl + A` -> **Apply All Transforms** (Origin w `(0, 0, 0)` na poziomie gruntu). Dla `Chiller_ScreenFace` wykonaj **wyłącznie** `Apply Rotation & Scale`, zachowując jego Origin w środku ekranu!
2. Przelicz normalne na zewnątrz (`Shift + N`) dla wszystkich obiektów (poza `Chiller_Outline`), usuń duplikaty wierzchołków (`Merge by Distance`) i sprawdź budżet trójkątów (cel: **700 – 1 600 tris** bez obrysu).
3. Włącz triangulację przy eksporcie i wyeksportuj zestaw jako **`.fbx`** (lub `.glb`):
   * `Selected Objects`: zaznaczone
   * `Apply Scalings`: `FBX Units Scale`
   * `Geometry -> Smoothing`: `Face` lub `Edge`
   * `Path Mode`: `Copy` + `Embed Textures`.

---

### CHECKLISTA WERYFIKACYJNA (SPRAWDŹ PRZED ZAKOŃCZENIEM)
- [ ] Odwzorowano charakterystyczne oszronienie ze zdjęcia (czapy lodu w górnych narożnikach, ostre kryształy wystające z prawej górnej krawędzi oraz duża bryła szronu w dolnym prawym rogu) jako oddzielny obiekt `Chiller_IceFrost`.
- [ ] Górny ekran (`Chiller_ScreenFace`) jest osobną, idealnie płaską, prostokątną powierzchnią (2 tris) bez wypalonych cyfr na teksturze, gotową do natychmiastowego nałożenia dynamicznego `SurfaceGui` w Roblox Studio.
- [ ] Komiksowy obrys nie zasłania płaszczyzny ekranu.
- [ ] Budżet trójkątów mieści się w limicie **700 – 1 600 tris** (bez obrysu), skale to `(1, 1, 1)`, a front skierowany jest dokładnie w stronę `-Y`.
