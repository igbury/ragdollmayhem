---
title: "Finisher - deszcz mieczy - brief modeli"
aliases:
  - Brief modeli deszczu mieczy
type: brief
project: Ragdoll Mayhem
created: 2026-12-01
status: zrobione 2026-12-01 (wszystkie modele naraz; pierwsze użycie w podglądzie v5)
tags:
  - finisher
  - blender
  - modele
  - roblox
---

# Brief modeli: finisher „deszcz mieczy”

> [!info] Skąd ten brief
> Agor (2026-12-01): „masz tu prompta używanego do innych modeli, zrób go pod siebie”. To jego prompt do modelu spychacza, przerobiony pod wszystkie obiekty finishera. Kolejność, limity i styl są z oryginału; obiekty, wymiary i paleta są nasze (z `assets/finisher/sword_rain.py`). Agor zdecydował, że modele robimy **wszystkie naraz**.

---

### ROLA I CEL

Jesteś ekspertem 3D **Stylized Props / Hard-Surface Artist** oraz programistą Blender Python API (`bpy`), specjalizującym się w obiektach do gry Roblox. Twoim zadaniem jest stworzenie w Blenderze zoptymalizowanych, pełnych detali modeli **wszystkich obiektów finishera „deszcz mieczy”** w **stylu komiksowym (stylized comic / cel-shaded)** Ragdoll Mayhem. Modele mają działać w dwóch miejscach:

1. w podglądzie Blendera (`sword_rain.py` wczytuje je zamiast brył budowanych kodem);
2. w Roblox Studio jako `MeshPart` (import `.fbx`/`.glb`), gotowe pod animację finishera w grze.

**WAŻNE:** każdy projekt jest nasz. Żadnych nazw, symboli, run ani kształtów broni z cudzych gier i anime (żadnego Gate of Babylon, Unlimited Blade Works, Minecrafta). Runy to nasze własne znaki geometryczne.

---

### ZAŁOŻENIA TECHNICZNE, PRAWNE I STYLISTYCZNE

1. **Bezpieczeństwo praw autorskich (Roblox IP Safe):**
   * Zero znaków towarowych, logo i napisów. Zero liter i run z prawdziwych alfabetów: tylko nasze znaki (koła, kliny, romby, kreski).
   * Kształty mieczy, kręgów i portali projektujemy od zera. Bierzemy tylko zasady (masywność, czytelna sylwetka), nie wygląd z referencji.

2. **Budżet geometrii i limity Roblox Studio:**
   * **Bezwzględny limit na pojedynczy `MeshPart`:** poniżej **8 000 tris** (zapas względem twardego limitu 10 000 tris).
   * Budżety obiektów (bez obrysu; obrys maksymalnie +30%):

     | Obiekt | Ile sztuk w scenie | Budżet |
     |---|---|---|
     | mały miecz deszczu | ok. 280 | **≤ 600 tris** (instancje!) |
     | średni miecz | 2–4 | ≤ 2 500 tris |
     | kolos (wszystkie moduły) | 1 | 12 000–18 000 tris, każdy moduł < 8 000 |
     | mały portal kopuły | 470 | **≤ 250 tris** (instancje!) |
     | wielki portal kolosa (wszystkie moduły) | 1 | 10 000–16 000 tris |
     | krąg runiczny w zenicie | 1 | ≤ 5 000 tris |
     | chmury (wariant) | 4 warianty, ok. 50 kopii | ≤ 900 tris na wariant |
     | gruz (wariant) | 6 wariantów | ≤ 160 tris na wariant |
     | płyty bruku (wariant) | 3 warianty | ≤ 200 tris na wariant |
     | krater kolosa | 1 | ≤ 5 000 tris |
     | dom (wariant) | 3 warianty, 14 domów | ≤ 2 800 tris na wariant |
     | plac | 1 | ≤ 3 000 tris |

   * Brak modyfikatorów `Subdivision Surface`. Okrągłe elementy oszczędnie:
     * pierścienie portali i kręgów: **24–32 wierzchołki** (duże), **16** (małe);
     * klejnot kolosa: 8–12 ścian, cięcie jak brylant komiksowy;
     * rękojeści, owijki, głowice: **8–12 wierzchołków**.
   * Gładkość: 1-segmentowy `Bevel` (chamfer) i `Shade Auto Smooth` (ok. 35–42°). Usuwaj niewidoczne ściany na stykach.

3. **Skala, orientacja i punkty obrotu (pivoty pod animację):**
   * Jednostki w Blenderze: metry (**1 m ≈ 3,57 studa** w Roblox). W podglądzie scena liczy w studach; `sword_rain.py` przeskaluje modele ×3,57.
   * Wymiary (z obecnej sceny, w studach i metrach):

     | Obiekt | Studa | Metry |
     |---|---|---|
     | mały miecz: długość / szerokość ostrza / grubość | 5,2 / 0,62 / 0,14 | 1,46 / 0,17 / 0,04 |
     | średni miecz | 40 / 6 / 1,2 | 11,2 / 1,68 / 0,34 |
     | kolos: długość ostrza / szerokość / grubość | 90 / 12 / 2,4 | 25,2 / 3,36 / 0,67 |
     | mały portal: promień | 2,7–3,7 | 0,75–1,05 |
     | kopuła portali: promień | 70 | 19,6 |
     | krąg runiczny w zenicie: promień | 18–19,5 | 5,0–5,5 |
     | wielki portal kolosa: promień otworu / całości | ok. 14 / ok. 40 | ok. 3,9 / 11,2 |
     | dom: szerokość × głębokość × wysokość ścian | 9–15 × 8–12 × 7–12 | 2,5–4,2 × 2,2–3,4 × 2,0–3,4 |
     | awatar R15 dla porównania | ok. 5 | ok. 1,4 |

   * **Orientacja:** oś `Z` w górę. Miecze: oś ostrza wzdłuż `+Z` (czubek na dole), płaz ostrza w stronę `±Y`, krawędzie w `±X`. Portale i kręgi: twarz w stronę `-Z` (patrzą w dół na plac), krąg leży w płaszczyźnie `XY`. Domy: front (okna, drzwi) w stronę `-Y`.
   * **Punkty Origin (Pivot):**
     * miecze (mały, średni, kolos): **dokładnie w czubku ostrza** (czubek wbija się w ziemię, gra stawia miecz czubkiem w punkt trafienia);
     * wstęga kolosa: każdy z 8 segmentów ma własny origin na górnej krawędzi (powiewanie);
     * klejnot kolosa: origin w środku klejnotu (błysk, obrót);
     * pierścienie wielkiego portalu: origin w środku kręgu (każdy pierścień obraca się osobno);
     * domy, plac, krater, gruz, chmury: na ziemi pod środkiem obiektu.

4. **Styl komiksowy (Comic / Stylized Fantasy):**
   * **Przerysowana masywność:** grube jelce, wyraźny grzbiet ostrza, duże romby run, pogrubione krawędzie. Sylwetka ma czytać się z daleka i w impact frame'ach (czarna sylwetka na białym).
   * **Paleta (ta sama co w podglądzie):**
     * złoto mieczy `#FFB428`, ciemne złoto (cień, szlif) `#AA6414`;
     * złoto kolosa `#FF962D` (świeci), ciemne `#C86419`;
     * żar run i wnętrza portali `#FFCD5A`, biały żar `#FFF6DC`;
     * rękojeść i owijka `#5A1E22`, wstęga `#DC1E28`;
     * obręcz portali `#FFA01E`, wnętrze `#FFC450`;
     * domy: ściany `#C4AA82`, `#A0968C`, `#BE8264`, dachy `#783C2E`, okna `#FFC86E` (świecą);
     * kamień placu `#605C56`, trawa `#3A5C34`, gruz `#4E4846`;
     * kreska i obrys: `#0E1014` (nie czysta czerń).
   * **Kreska komiksowa (inking):** czarne linie na podziałach: grzbiet ostrza, krawędź szlifu, obwódki run, szwy owijki, krawędzie dachówek i belek. Opcjonalny obrys `Inverted Hull` na dużych bryłach.
   * **Graficzne zużycie:** płaskie, ostre odpryski złota przy krawędziach ostrza, rysy pod kątem, sadza przy czubku po wbiciu (płaskie plamy, bez szumu foto).

5. **Modularność (obiekty w plikach eksportu):**
   * `SR_Sword_Small` (jeden mesh, bez osobnych części: to instancja ×280)
   * `SR_Sword_Medium` (`_Blade`, `_Hilt`)
   * `SR_Colossus`: `_Blade` (z wpuszczonymi rombami run), `_Edge_Zig` (zygzak krawędzi pojawiający się przy wbiciu), `_Guard` (jelec ze skrzydłami), `_Gem` (osobny pivot), `_Grip`, `_Pommel`, `_Ribbon_01…08` (osobne pivoty), `_Runes_Neon` (świecące romby pod materiał `Neon`)
   * `SR_Portal_Small` (jeden mesh: pierścienie + gorący środek; wariant LOD bez run)
   * `SR_Gate` (wielki portal kolosa): `_OuterRing` (zęby, kolce, nasze znaki), `_MidRing`, `_InnerRing` (każdy pierścień obraca się w inną stronę), `_Glyphs_Neon`, `_Core` (świecący dysk otworu), `_Spokes` (szprychy/promienie od otworu)
   * `SR_RuneCircle` (`_Rings`, `_Glyphs_Neon`, `_Rays`)
   * `SR_Cloud_A…D` (płaskie, komiksowe chmury z „kalafiorów”), `SR_CloudRing` (pierścień chmur rozpychany falą)
   * `SR_Rubble_A…F`, `SR_PlazaSlab_A…C`, `SR_Crater` (lej po wbiciu z promienistymi pęknięciami)
   * `SR_House_A…C` (`_Walls`, `_Roof`, `_Windows_Neon`, `_Windows_Broken` na przerywnik z pękającą szybą)
   * `SR_Plaza` (bruk z wzorem kręgu)
   * `*_Outline` (opcjonalne obrysy tylko dla kolosa, wielkiego portalu, średniego miecza i domów)

---

### INSTRUKCJA KROK PO KROKU

#### Krok 1: Przygotowanie sceny
1. Nowy plik `assets/finisher/models/sword_rain_models.blend`, jednostki metryczne (scale 1.0), kolekcje: `SR_Swords`, `SR_Colossus`, `SR_Portals`, `SR_Gate`, `SR_Rune`, `SR_Clouds`, `SR_Debris`, `SR_Village`.
2. Symetryczne bryły (miecze, jelce, portale, krąg) modeluj z `Mirror` (oś `X`, `Clipping`), potem zaaplikuj przed detalami asymetrycznymi (wstęga, odpryski).
3. Wszystko budowane skryptem `bpy` (jak reszta finishera), żeby dało się poprawić liczby i przebudować.

#### Krok 2: Mały miecz deszczu (`SR_Sword_Small`)
*(Widać go setki razy: musi być czytelny z daleka i ładny w zbliżeniu przelotu przy kamerze)*
1. Szerokie, lekko zwężające się ostrze z wyraźnym grzbietem (romb w przekroju) i krótkim szlifem przy krawędziach; czubek ostry, lekko pogrubiony.
2. Na płazie 3 wpuszczone romby run (kolor żaru) w osi ostrza.
3. Jelec: krótka, gruba belka z rozszerzonymi, ściętymi końcami; w środku mały romb.
4. Owijka rękojeści: 3 pogrubione opaski (8 wierzchołków), głowica: ośmiościan.
5. Budżet ≤ 600 tris, origin w czubku.

#### Krok 3: Średni miecz (`SR_Sword_Medium`)
1. Ten sam język co mały, ale bogatszy jelec (skrzydła w dół), dwa rzędy run, szersza owijka.
2. Osobno ostrze i rękojeść (pod animację wbicia z drgnięciem rękojeści).

#### Krok 4: Kolos (`SR_Colossus_*`)
*(Najważniejszy obiekt: ma czytać się jako ogromny i ciężki)*
1. **Ostrze:** 25,2 m, szerokie, z głębokim zbroczem (rowkiem) w osi, w zbroczu rząd rombów run `Neon`. Krawędzie z szerokim szlifem (jaśniejsze złoto), czubek masywny.
2. **Zygzak (`_Edge_Zig`):** osobna nakładka krawędzi w kształcie błyskawicy, pokazywana przy wbiciu (jak w podglądzie).
3. **Jelec:** potężny, ze skrzydłami w górę i w dół, grube krawędzie, w środku gniazdo klejnotu.
4. **Klejnot (`_Gem`):** duży, szlifowany komiksowo (8–12 ścian), świeci, osobny pivot.
5. **Rękojeść i głowica:** owijka z opaskami, głowica z pierścieniem.
6. **Wstęga (`_Ribbon_01…08`):** czerwona, 8 segmentów przywiązanych pod jelcem, każdy z własnym pivotem (powiewa po wbiciu).
7. **Skala przy postaci:** awatar R15 sięga ledwie do 1/18 długości ostrza. Detale (opaski, kliny) muszą być duże, żeby nie zniknęły w szerokim planie.

#### Krok 5: Mały portal kopuły (`SR_Portal_Small`)
1. Płaski dysk z 3 koncentrycznymi złotymi pierścieniami (24 wierzchołki), wewnątrz biało-gorący środek.
2. Na zewnętrznym pierścieniu 4–6 małych klinów (nasze znaki).
3. Budżet ≤ 250 tris (470 kopii); wariant LOD: same pierścienie.

#### Krok 6: Wielki portal kolosa (`SR_Gate_*`)
*(Decyzja Agora: kolos wysuwa się z wielkiego portalu w chmurach)*
1. **Pierścień zewnętrzny:** gruby, z 12–16 kolcami na zewnątrz i rzędem naszych znaków; obraca się powoli.
2. **Pierścienie środkowy i wewnętrzny:** cieńsze, z innymi znakami, obracają się w przeciwne strony.
3. **Szprychy (`_Spokes`):** 8 klinów od wewnętrznego pierścienia do otworu (rozsuwają się, gdy portal się otwiera).
4. **Rdzeń (`_Core`):** świecący dysk otworu (biały żar w środku, złoto na brzegu), z którego wysuwa się ostrze.
5. **Znaki (`_Glyphs_Neon`):** osobny mesh świecący.
6. Otwór (promień ok. 3,9 m) mieści szerokość ostrza kolosa (3,36 m) z zapasem.

#### Krok 7: Krąg runiczny w zenicie (`SR_RuneCircle_*`)
1. Koncentryczne pierścienie (32 wierzchołki), nasze znaki między nimi, 16 promieni.
2. Znaki jako osobny mesh `Neon`.

#### Krok 8: Chmury (`SR_Cloud_A…D`, `SR_CloudRing`)
1. Komiksowe chmury z kilku zrośniętych „kalafiorów” (sfery 12–16 segmentów, połączone i uproszczone), płaski spód.
2. Dwa tony (jasna góra, ciemny spód) w teksturze, bez szumu.
3. `SR_CloudRing`: pierścień chmur z dziurą w środku, który fala z portalu rozpycha na boki (skalowanie i rotacja).

#### Krok 9: Gruz, bruk i krater (`SR_Rubble_*`, `SR_PlazaSlab_*`, `SR_Crater`)
1. Gruz: kanciaste bryły 6–10 ścian, ostre krawędzie, kolor kamienia, 6 wariantów.
2. Płyty bruku: wyłamane kafle placu (górna strona z wzorem bruku), 3 warianty.
3. Krater: lej wokół wbitego kolosa (promień ok. 4 m), promieniste pęknięcia (geometria + kreska), uniesione krawędzie płyt.

#### Krok 10: Wioska (`SR_House_A…C`, `SR_Plaza`)
1. Trzy domy w stylu gry: tynk i belki, stromy dach z grubymi dachówkami, 2 rzędy okien (świecą `Neon`), drzwi, komin.
2. `_Windows_Broken`: wariant okien z pękniętą szybą (przerywnik po wbiciu).
3. Plac: okrągły bruk ze wzorem koncentrycznych kręgów, krawężnik.

#### Krok 11: UV i tekstury (komiksowe atlasy)
1. **`Tex_SR_Swords` (1024×1024):** złoto mieczy z płaskim cieniem cel-shaded na szlifie, ciemne kreski grzbietu, romby run, owijka z szwami, odpryski krawędzi.
2. **`Tex_SR_Colossus` (2 × 1024×1024):** ostrze (zbrocze, szlif, runy, sadza przy czubku), jelec, klejnot, wstęga.
3. **`Tex_SR_Portals` (512×512):** pierścienie, znaki, gorący środek (wspólny dla małych portali, kręgu i wielkiego portalu).
4. **`Tex_SR_Village` (1024×1024):** tynk, belki, dachówki, okna, bruk.
5. **`Tex_SR_Debris` (512×512):** kamień, gruz, pęknięcia, chmury (dwa tony).

#### Krok 12: Finalizacja i eksport
1. Obiekty statyczne: `Apply All Transforms`. Obiekty animowane (pierścienie portalu, klejnot, segmenty wstęgi, szprychy): tylko `Apply Rotation & Scale`, origin zostaje.
2. Normalne na zewnątrz (poza `*_Outline`), `Merge by Distance`, sprawdzenie, że żaden mesh nie przekracza **8 000 tris**.
3. Eksport `.fbx` (lub `.glb`) do `assets/finisher/models/`: jeden plik na grupę (`SR_Swords`, `SR_Colossus`, `SR_Gate`, `SR_Portals`, `SR_Rune`, `SR_Clouds`, `SR_Debris`, `SR_Village`). Ustawienia: `Selected Objects`, `Apply Scalings: FBX Units Scale`, `Smoothing: Face`, `Path Mode: Copy` + `Embed Textures`.
4. `sword_rain.py`: zamiast brył z kodu dołącza (`append`) obiekty z `sword_rain_models.blend` i skaluje ×3,57 do studów.

---

### CHECKLISTA WERYFIKACYJNA (SPRAWDŹ PRZED ZAKOŃCZENIEM)
- [ ] Żadnych znaków towarowych, liter ani cudzych run; wszystkie kształty nasze.
- [ ] Wymiary zgodne z tabelą (miecz mały 1,46 m, kolos 25,2 m ostrza), czubki mieczy w originie, oś ostrza `+Z`.
- [ ] Mały miecz ≤ 600 tris, mały portal ≤ 250 tris; każdy `MeshPart` < 8 000 tris.
- [ ] Kolos ma osobne moduły (ostrze, zygzak, jelec, klejnot, rękojeść, głowica, 8 segmentów wstęgi), wielki portal ma osobno obracające się pierścienie.
- [ ] Sylwetki czytelne w karcie sylwetki (czarne na białym) i z daleka; kreska komiksowa na podziałach.
- [ ] Domy mają wariant pękniętych okien; jest krater, gruz, płyty bruku i chmury z pierścieniem pod falę.
- [ ] Podgląd z modelami wyrenderowany i obejrzany klatka po klatce przed pokazaniem Agorowi.

## Wykonanie (2026-12-01)

> [!success] Zrobione
> Wszystkie modele powstają ze skryptu `assets/finisher/models/build_models.py` (Blender `bpy`, bez ręcznego modelowania, liczby do poprawienia w kodzie):
> ```
> Blender -b -P assets/finisher/models/build_models.py -- --export --sheet KATALOG
> ```
> - `sword_rain_models.blend`: 8 kolekcji z briefu, każdy obiekt ma `["rest"]` (miejsce originu w złożeniu) i `["tris"]`.
> - `SR_*.fbx`: jeden plik na kolekcję, trójkąty, metry, jedna tekstura palety `Tex_SR_Palette.png`, osadzona w FBX.
> - `--sheet` renderuje każdy model (Workbench) do przeglądu.
> - `sword_rain.py` wczytuje modele w studach. Paletę zamienia na swoje komiksowe materiały po nazwie i sam dokłada czarny obrys (inverted hull).

**Trójkąty** (wszystko poniżej limitu 8000 na MeshPart; największy jest pierścień chmur, 4000):

| Model | Trójkąty | Budżet |
|---|---|---|
| mały miecz | 410 | ≤ 600 |
| średni miecz (ostrze + rękojeść + runy) | 1 036 | ≤ 2 500 |
| kolos (ostrze, runy, jelec, klejnot, rękojeść, głowica, 8 segmentów wstęgi) | 1 964 | 12 000–18 000 |
| zygzak kolosa | 642 | – |
| mały portal / LOD | 222 / 80 | ≤ 250 |
| wielki portal (3 pierścienie ze znakami, 8 szprych, rdzeń) | ok. 4 800 | 10 000–16 000 |
| krąg runiczny | 800 | ≤ 5 000 |
| chmury A–D | 576–864 | ≤ 900 |
| gruz A–F / płyty A–C | 14–16 / 102–112 | ≤ 160 / ≤ 200 |
| krater | 910 | ≤ 5 000 |
| dom A / B / C (ściany + dach) | 2 096 / 1 736 / 1 580 | ≤ 2 800 |
| plac | 1 912 | ≤ 3 000 |

Kolos i wielki portal wyszły znacznie poniżej budżetu, bo czytelna sylwetka nie potrzebowała więcej geometrii. Zapas zostaje na detale, gdyby Agor ich chciał.

**Odstępstwa od briefu (świadome):**
- **Tekstury:** zamiast pięciu atlasów jest jedna tekstura palety 8 × 8 płaskich kolorów. Każda ściana ma UV w swoim polu. Kreska komiksowa to geometria (paski tuszu, ramki run, pęknięcia), a nie malunek, więc atlas malowany nie był potrzebny.
- **Znaki portalu:** każdy pierścień ma własny mesh znaków (`_InnerGlyphs_Neon`, `_MidGlyphs_Neon`, `_OuterGlyphs_Neon`), bo pierścienie kręcą się osobno.
- **Krąg runiczny:** duże pierścienie mają 48–64 wierzchołki zamiast 32, bo z bliska było widać kanty.
- **Krater:** cały leży na ziemi, a lej udają ciemne tony i podniesiony wał z płytami. Prawdziwe zagłębienie schowałoby się pod płaskim gruntem sceny. Wał ma promień ok. 3–4 m, pęknięcia sięgają 8,5 m.
- **Gwiazda w kręgu:** ośmioramienna z dwóch kwadratów, a nie sześcioramienna, żeby nie przypominała żadnego symbolu religijnego.

## Powiązane

- [[Finisher - deszcz mieczy - analiza referencji]]: uwagi Agora i plan v5.
- [[Ciężar i skala w anime - deszcz broni (Fate)]]: dlaczego miecze muszą być czytelne w zbliżeniu.
