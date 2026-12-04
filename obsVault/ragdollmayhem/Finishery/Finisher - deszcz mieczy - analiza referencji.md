---
title: "Finisher - deszcz mieczy - analiza referencji"
aliases:
  - Deszcz mieczy
  - Finisher z kopułą portali
type: animation-reference
project: Ragdoll Mayhem
created: 2026-12-01
status: w grze (build dev) jako ult HEAVEN'S ARMORY, wszystkie 5 etapów zrobione (v8, dźwięk i aura przyjęte przez Agora); zostaje test na prawdziwym telefonie, ID passa i wydanie do live
tags:
  - animacja
  - finisher
  - anime
  - vfx
  - roblox
---

# Finisher: deszcz mieczy z kopuły portali

## Finalna wersja w grze (nagranie z 2026-12-03)

![[HEAVENS ARMORY - finalna wersja w grze.mp4]]

Cały ult z dźwiękiem, 51 s, 30 kl./s, pełna grafika, mapa FACTORY: odpalenie, film, powrót na mapę, pole mieczy i jego znikanie. Kod jak w `main` (PR 13). Sklejone z dwóch odpaleń, bo nagrywarka Studia bierze najwyżej ok. 30 s; między staniem mieczy a ich znikaniem wycięte jest ok. 13 s czekania.

> [!todo] Stan prac i od czego zacząć (aktualizacja 2026-12-02, etap 3 w grze)
> **Teraz (2026-12-03):** film działa w grze w wersji v8, ma muzykę, efekty dźwiękowe i nową aurę, a na słabszych urządzeniach gra lżejsza wersja. Start następnej sesji: sekcja „Etap 5 zrobiony”. Zostało: test na prawdziwym telefonie, ID passa i cena od Agora, wydanie do `live/` na jego prośbę. Reszta tego bloku to historia prac w Blenderze.
>
> **Zrobione:**
> - Analiza refki klatka po klatce (tabela niżej) i storyboard v1 (~20 s).
> - Scena budowana kodem w Blenderze: `assets/finisher/sword_rain.py` (zapis: `sword_rain.blend`). Skrypt umie wyrenderować sam fragment: `-- --frames DIR --from 8.4 --to 12.3`.
> - **Podgląd v3** (`assets/finisher/sword_rain_preview.mp4`, 20 s): pierwsze komiksowe VFX z biblioteki `assets/vfx/comic_fx.py` (opis: [[VFX w Blenderze - styl komiksowy (do opracowania)]]):
>   - serie impact frame'ów według gramatyki z [[Referencje VFX Roblox - 3 TikToki (2026-12-01)]]: T→Y (2,93 s), szyba (9,10), każde trafienie 9,9–12,3 (sylwetki, negatyw, progowanie, pustka, szkic, karta z rastrem), szkic kopuły (12,30), plansza w bieli pod tytuł (14,90), sepia (15,30 i 16,20), wbicie kolosa (15,75), złote wybielenie i odsłonięcie skutku (17,60–18,05);
>   - obłoki kurzu, iskry i gwiazdki przy wbiciach koło manekina, półksiężyce cięć na trafieniach, korony kolców, linie mangowe (wskazanie, wbicie, zjazd po ostrzu), gwiazdki przy klejnocie, złota gwiazdka na czubku spadającego kolosa;
>   - z uwag Agora: kopnięcia kamery ściszone (zoom 7%, wstrząs 0,2 studa, przechył 3,5°), zjazd z kopuły ok. 6 s wolniejszy z białym rozbłyskiem gasnącym przez 7 klatek przed profilem gracza, kilka ujęć przekadrowanych.
> - v3 przejrzany klatka po klatce (wszystkie 601 klatek). Poprawione: kolorowa klatka-mignięcie między kartami (3,07 i 15,27 s), biały kwadrat zamiast błysku na czubku kolosa.
> - **Podgląd v4** (40,5 s, ten sam plik MP4): długość ustalona z Agorem, oś czasu rozciągnięta przez `W()`, impacty według [[Impact frame'y w anime - kiedy i po co]] (hierarchia trafień, hit-stop, zatrzymanie czubka przed wbiciem, czarna klatka, 17-klatkowa kulminacja, nowa tonacja po niej, błyski piorunów z sylwetką kolosa). Szczegóły i tabela czasów: sekcja „Podgląd v4”. Przejrzany klatka po klatce (1217 klatek), bez zepsutych klatek.
> - **Podgląd v5** (39,5 s, ten sam plik MP4, wysłany Agorowi): wszystkie modele z `assets/finisher/models/build_models.py` (siatki, FBX na grupę, atlas palety), krótsze zbliżenie ze złotą aurą, szerokie wskazanie → wystrzał z portali → lot za jednym mieczem, deszcz salwami, brama kolosa w chmurach z falą, ujęcie skali, pękające szyby, odjazd od jelca. W trakcie przeglądu Agor kazał przerzedzić portale i rozjaśnić je (sekcja „Uwagi Agora w trakcie przeglądu v5”). Przejrzany klatka po klatce (1184 klatki), bez zepsutych klatek.
> - **Podgląd v6** (39,5 s, ten sam plik MP4, wysłany Agorowi razem z porównaniem wbicia obok refki):
>   - jedno ujęcie od spadania kolosa do skutku, bez przerywnika z domem;
>   - nowa biblioteka `assets/vfx/anime_fx.py` w stylu [[VFX w stylu battlegrounds - refka Haymaker (2026-12-02)]], w złocie, na wszystkich efektach.
>
>   Przejrzany klatka po klatce (1184 klatki), bez zepsutych klatek. Poprawki z przeglądu są w sekcji „Przegląd v6 klatka po klatce”.
> - **Podgląd v7** (40,8 s, 1223 klatki, ten sam plik MP4, wysłany Agorowi 2026-12-02): wszystkie 9 propozycji z [[Refki VFX - domena ognia i czerwona kula (2026-12-02)]]: ładowanie z ruchem do środka, 4 cięcia przez efekt, czarny wybuch, okrąg i implozja z 3 pustymi klatkami przed wbiciem, karty z gwiazdami, akcent karmazynu, poszarpane końce wstęg, słup światła, który cienieje. Pierwszy podgląd zbudowany i wyrenderowany przez Blender MCP w Blenderze Agora. Przejrzany klatka po klatce, szczegóły w sekcjach „Podgląd v7” i „Przegląd v7 klatka po klatce”.
> - Historia: **Agor o kopnięciach w v2:** „Jest minimalna przesada, ale o to mi chodziło.” (stąd ściszenie wyżej).
>
> **Do zrobienia (kolejność):**
> 0. **v7 oceniony 2026-12-02: „zajebiście, bardzo duża poprawa”** (sekcja „Uwagi Agora do podglądu v7”). Dalej: czekać na kolejne uwagi Agora albo zgodę na następny krok (dopracowanie lub przejście do gry, punkt 6). (v5 oceniony 2026-12-02: sekcja „Uwagi Agora do podglądu v5”, wszystko wdrożone w v6.)
> 1. ~~v5 według planu~~ **zrobione:** w sekcji „Odpowiedzi Agora (wywiad) i plan v5” (Agor ocenił v4: za długie zbliżenie, dziwne przejście ok. 17–19 s, miecze bez ciężaru, kolos bez ogromu, dziwny zjazd po ostrzu 36–37 s, nowe modele).
>    Wcześniej **Agor ocenił v3** (sekcja „Uwagi Agora do podglądu v3”): impact frame'y nieprzemyślane, brak ciężaru ruchu. Nauka zrobiona: [[Impact frame'y w anime - kiedy i po co]] (7 ujęć z anime klatka po klatce). Na końcu tej notatki jest ocena v3 i **plan v4**: karty tylko na wyzwolenie mocy, zetknięcie i kulminację (wbicie kolosa), drobne wbicia mieczy jako 1–2 klatki w rytmie, karty z tej samej akcji, zatrzymanie przed wbiciem kolosa, czarna klatka przed hukiem, nowa tonacja po kulminacji, długi skutek z reakcjami. Wdrożone w v4.
> 2. ~~Długość~~ **zrobione w v4:** ok. 40 s (Agor, 2026-12-01), oś czasu rozciągnięta funkcją `W()` (tabela `WARP` w `sword_rain.py`), bez przepisywania storyboardu.
> 3. Reszta ciężaru: przerywnik po wbiciu (fala dociera do domów, szyby pękają, dach się trzęsie), przerzuty kamery w rytmie trafień, mocniejsze reakcje manekina. Hit-stop na ostatnim trafieniu i zatrzymanie przed wbiciem są już w v4.
> 4. **Modele w Blenderze dla każdej rzeczy z animacji** (Agor, 2026-12-01): miecze (mały, średni, kolos), portale, krąg runiczny, wstęga, chmury, gruz, domy, wszystko, zrobione porządnie jako modele, żeby lepiej wyglądało (teraz to proste bryły z kodu). Modele mają potem przejść do gry jako siatki.
> 5. Dalsze VFX z listy „Co dalej” w notatce o VFX (toon na postaciach i świecie, płaskie płomienie i wiry, słup energii, plansza z nazwą, przepisy dla Roblox, skill).
> 6. Całość dopracować i zrobić bardziej epicko, potem przejść do gry (bake do Luau, efekty na znacznikach, wyzwalanie na najbliższym manekinie).
>
> **Start następnej sesji:** przeczytać ten blok, sekcje „Podgląd v7” i „Przegląd v7 klatka po klatce”, zebrać uwagi Agora do v7. **Blender tylko przez Blender MCP w otwartym Blenderze Agora** (skill `blender-mcp`, zasada Agora z 2026-12-02): skrypty niżej uruchamiać w nim przez `exec(compile(...))`, render animacji bez blokowania; komendy `Blender -b` są tylko do odczytu, co robi skrypt. Jeśli MCP nie działa, powiedzieć Agorowi i czekać. Efekty: `assets/vfx/anime_fx.py` (galeria: `Blender -b -P assets/vfx/anime_fx.py -- --frames DIR`). Modele: `Blender -b -P assets/finisher/models/build_models.py -- --export`, scena: komendy w sekcji „Blender v1”. Uwaga: modele są w metrach, skrypt mnoży je ×3,57 na studsy; przy podmianie bryły z kodu na model porównać rozmiar z poprzednią wersją (portale wyszły przez to 3,6 raza za duże).

> [!summary] Esencja
> Pomysł Agora (2026-12-01): gracz podchodzi do manekina, odpala „ulta” i leci filmowa animacja, która go wykańcza. Wzór to TikTok z dodatkiem do Minecrafta: postać wzlatuje, rozkłada ręce, niebo gaśnie, rozkwita kopuła tysięcy złotych portali z runicznym kręgiem w zenicie, z portali leje się deszcz mieczy (rozbita szyba, impact frame'y z sylwetek), smugi zwijają się w wir, przez burzowe chmury przebija się czubek kolosalnego miecza i wbija w ziemię, zostaje pole mieczy. **Bierzemy choreografię i techniki, nie projekty**: miecze, krąg, plansza tytułowa i nazwa są nasze, bez muzyki z filmu.
> Podłączenie do rozgrywki (ult, ładowanie, kto widzi) jest na później (Agor).

## Źródło

- Plik: `~/Downloads/v14025g50000dc629dvog65v0f09mja0.MP4` (poza repo). TikTok @hyisnoob, nagranie dodatku do Minecrafta „God Wand”.
- 50,5 s, pion 576×1024, 30 kl./s. Obraz do **46,3 s**, potem plansza TikToka. Napis „New Skill!” u góry to podpis z TikToka, nie część animacji. Pasek przedmiotów i podpowiedzi to HUD Minecrafta.
- Obejrzane: całość co 0,2 s (14 arkuszy), szybkie miejsca każda klatka (1,2–2,0; 2,8–3,6; 5,2–6,8; 14,8–15,6; 19,1–20,7; 22,4–25,2; 29,8–32,2; 33,1–36,3).
- Dźwięk: od 1,3 s cały czas głośna muzyka (cięcia nie mają osobnych uderzeń w głośności). Rytm bierzemy z obrazu, dźwięki będą własne.

![[referencja - kluczowe klatki.jpg]]
*Kluczowe klatki z podanymi sekundami. Litery odpowiadają wierszom tabeli niżej.*

## Przebieg referencji klatka po klatce

| | Czas (s) | Co widać | Kamera | Chwyt |
|---|---|---|---|---|
| A | 1,30–3,10 | Zachód słońca nad jeziorem, mgła, złote drobinki. Postać idzie prosto na kamerę. | przodem, nisko, stoi | ciepły kolor przed nocą |
| B | 3,13–4,30 | Twarde cięcie: postać wystrzeliwuje w niebo na słupie białego światła (0,1 s), potem wisi jako kropka z poświatą. | z dołu, bardzo daleko | skala: mała postać, wielkie niebo |
| C | 4,40–5,50 | Zbliżenie na tors i twarz. Ręce luźno, w 5,37–5,50 (4 klatki) gwałtowny wyrzut w T. | przodem, blisko, stoi | długie trzymanie, potem szarpnięcie |
| D | 5,53–5,73 | Cięcie na plan z tyłu, ręce w Y. **Impact frame** 5,57–5,67 (4 klatki): czarno-biała sylwetka, progowanie. 5,70–5,73: kolor, czerwona poświata za postacią i pozioma biała linia fali. | z tyłu, daleko | pierwszy impact |
| D | 5,77–6,27 | Świat gaśnie do czarnej nocy w jednej klatce. Słup światła z postaci w górę, pozioma fala biegnie po horyzoncie, u góry kadru zapala się złoty brzeg kopuły. | to samo, stoi | zmiana świata |
| E | 6,30–6,80 | Portale (złote koła z kilkoma pierścieniami i białym środkiem) rozkwitają od postaci na zewnątrz falą. W 0,4 s cały ekran nimi pełen. | to samo | fala od przyczyny |
| F | 7,00–8,60 | Ściana portali z boku, wygina się w perspektywie, błyski-gwiazdki. | z boku, powoli płynie | ogrom |
| G | 8,80–10,70 | Odjazd: kopuła z tysięcy portali jak sufit, w zenicie wielki runiczny krąg, od niego promienie do brzegu kopuły. Postać maleńka. | odjazd i lekki obrót | plan dla skali |
| H | 10,80–11,70 | Kamera opada z kopuły na wioskę w dole. | przejazd w dół | przejście |
| I | 11,80–15,20 | Rozgrywka: gracz wisi nad wioską i celuje („Right-click to unleash the swords”). | kamera gry | w naszym filmie pomijamy albo 0,5 s pozy |
| J | 15,23–15,60 | Bat-cięcie i biały rozbłysk: postać z boku na tle ściany portali, prześwietlenie gaśnie przez 0,4 s. | z boku, blisko | wejście z bieli |
| J | 15,90–18,00 | Z portali wylatują złote miecze jako długie smugi po skosie w dół, pojedynczo, potem coraz gęściej. | to samo, lekko płynie | przyczyna: portale |
| K | 18,20–19,37 | Widok z ziemi spod domu: krąg w zenicie, kopuła, zaczyna padać. | z ziemi do góry | perspektywa ofiary |
| L | 19,40–20,50 | Biała klatka → **rozbita szyba**: ekran pęka na wielokąty od środka, złoty miecz przebija się w stronę kamery z lewej, tęczowe rozszczepienie (RGB) na krawędziach, odłamki wolno dryfują (1,1 s). | stoi | „miecz w kamerę” |
| M | 20,53–22,60 | Ulewa: gęste złote smugi po skosie w wioskę, miecze wbijają się w ziemię. | nisko, z boku | |
| N | 22,63–24,90 | **Seria impact frame'ów (2,3 s):** szkic konturowy (2 kl.) → czarno-białe sylwetki domu przebijanego mieczami, co uderzenie odwrócenie bieli i czerni, w nieregularnym rytmie (zmiany ok. 22,73 / 22,93 / 22,97 / 23,83 / 24,13 / 24,20 / 24,27 / 24,30 / 24,47 / 24,53 / 24,63 / 24,73), przez kadr przecinają się cienkie szare smugi mieczy. Na koniec konturowy szkic całej kopuły (24,80–24,90). | kilka planów | impact z treścią |
| O | 24,93–25,90 | Kolor wraca: szeroko, cała kopuła leje na całą wioskę. | szeroko | skala |
| P | 26,00–26,80 | Smugi rozbijają kamienną wieżę, gruz, szybkie przerzuty kamery. | blisko | skutek |
| Q | 27,00–27,50 | Z ziemi: wszędzie wbite miecze, kolejne spadają. | nisko | pole mieczy |
| R | 27,60–30,00 | Smugi zakręcają i zwijają się w wir, wir unosi się w niebo, zwęża do pierścienia i znika między gwiazdami. | patrzy w górę | wdech przed finałem |
| S | 30,03–30,43 | Burzowe chmury, błyskawice. W błyskach widać pomarańczowy czubek kolosalnego miecza (widziany od dołu). | z dołu | zapowiedź |
| S | 30,47–30,73 | Biały romb (sam czubek) i rozszerzająca się szara fala-pierścień. | z dołu | |
| S | 30,77–31,33 | Czubek wyłania się i rośnie, wokół koncentryczne pierścienie, iskry pędzą na boki. | z dołu, najazd | |
| T | 31,37–31,73 | **Plansza tytułowa:** dwa wielkie pędzlowe znaki na czarno-białym kadrze w stylu mangi, potem przenikają przez następne ujęcie (czubek z białym błyskiem nad wioską). | | nazwa ruchu |
| U | 31,77–32,00 | Impact frame w sepii: kremowy szkic miecza od dołu (7 kl.). | | |
| V | 32,03–33,27 | Ostrze wbija się w ziemię, kamera u podstawy patrzy w górę. Na 4 klatki ostrze wygina się w zygzak (fala uderzeniowa). Lecą bloki gruzu, błyskawice, za mieczem świetlna aureola, obok spadają mniejsze miecze. | z dołu, u podstawy | |
| W | 33,30–33,47 | Sepia: szkic całej sceny (jasny, potem ciemny wariant). | | |
| W | 33,50–34,23 | Czerwona wstęga przy jelcu łopocze, falowanie powietrza, z boku spada drugi wielki miecz. | z dołu | |
| X | 34,27–34,97 | Znowu sepia (5 kl.), potem ostrza wyginają się w zygzaki błyskawic i wracają do prostych. | z dołu | |
| Y | 35,00–35,77 | Zbliżenie na jelec: wstęga, biały klejnot w środku, za nim pierścień aureoli, błyskawice; w 35,57 z klejnotu wybucha snop iskier. | bardzo blisko | detal przed wybuchem |
| Z | 35,80–36,10 | Złote prześwietlenie z pionowymi smugami (kamera jedzie w dół wzdłuż ostrza). | | |
| AA | 36,20–39,40 | Skutek: trzy kolosy wbite w wioskę (środkowy największy), dookoła las małych świecących mieczy, żar. | nisko, powoli płynie | długie trzymanie |
| AB | 39,60–46,30 | Powrót do gry w pierwszej osobie: gracz patrzy w górę na miecze, pole mieczy zostaje. | kamera gry | powrót do FPP |

## Środki wyrazu i jak je zrobić w Roblox

Zasady z [[VFX - jak robic efekty zeby pasowaly]] i [[Animacja rzutu - kierunek anime]] obowiązują: każdy efekt ma przyczynę, kierunek i motyw. Motyw tego finishera: **portal (koło) → miecz (smuga) → krąg (pierścień)**. Kolor przewodni: złoto z białym środkiem, noc granatowo-czarna, jeden akcent czerwieni (wstęga przy jelcu).

| Chwyt z refki | Jak w Roblox | Skąd wiedza |
|---|---|---|
| Ruch postaci i kamera | Blender: skrypt buduje awatara R15 i manekina, kluczuje ruch i kamerę, wypieka do `.luau` (jak `assets/menu/play_intro.py` → `PlayIntro.luau`). Pięć czytelnych póz na akcję. | `docs/play-intro.md`, Grow an Egg: Zaćmienie i Jowisz |
| Zmiana świata (noc w 1 klatce) | Przejęcie `Lighting` i `ColorCorrectionEffect` na czas filmu, zawsze oddane, też po przerwaniu. Przełączać dokładnie na cięciu. | Grow an Egg: Zaćmienie, Jowisz („mignięcie”) |
| Impact frame z sylwetkami (czarno-białe, odwrócone) | ScreenGui z ViewportFrame: kopie postaci, manekina i mieczy zrobione zawczasu, tylko kopiują pozycje; tło ViewportFrame + `Ambient`/`LightColor` dają biel na czerni i odwrotnie. Rytm nieregularny (1-2-1-1-3…), każda klatka ma treść. | [[Analiza STAR LOOP v2 - porownanie z referencjami]] |
| Szkic w sepii | Ten sam ViewportFrame: kremowe tło i kremowe części z czarną obwódką (odwrócona skorupa jak przy komiksowych broniach z `assets/weapons/comic.py`). | styl broni w grze |
| Kopuła tysięcy portali | Jeden `ParticleEmitter` na kuli (kształt `Sphere`, emisja z powierzchni), prędkość 0, długie życie, `Emit(n)` falą od środka; tekstura złotego portalu narysowana skryptem (jak `assets/fx/make_burst.py`). Tanie, bo to cząsteczki, a nie części. | |
| Runiczny krąg w zenicie | Płaska część z naszą teksturą kręgu (geometryczne znaki, bez prawdziwego pisma), powoli się obraca; promienie do brzegu kopuły jako `Beam`. | |
| Deszcz mieczy | Smugi: cząsteczki rozciągnięte wzdłuż ruchu (`VelocityParallel`) z powierzchni kopuły do celu. Do tego prawdziwe miecze (pula części, `BulkMoveTo`), które wbijają się w ziemię i tworzą pole mieczy. | Zaćmienie: setki twarzy przez `BulkMoveTo` |
| Rozbita szyba | Odłamki z materiałem `Glass` tuż przed kamerą (szkło załamuje to, co za nim) i białe linie pęknięć; tęczowe rozszczepienie udawane trzema przesuniętymi kopiami linii (czerwona, zielona, niebieska). Na słabej grafice szkło nie załamuje: wtedy samo pęknięcie. | |
| Linie mangi, gwiazdki, błyski | Mamy: komiksowa nakładka w `Fx.luau` (linie skupienia, półtony, gwiazda `burst.png`). | `Fx.luau` |
| Wir smug | Cząsteczki-smugi na obracającym się punkcie albo spirala z Blendera z przesuwaną teksturą. | |
| Czubek miecza przez chmury, błyskawice | Chmury z części i cząsteczek, błyskawice jako `Beam` w kilku segmentach, światło miga na błyskach. | Jowisz: burza |
| Zygzak ostrza (fala uderzeniowa) | Na 4 klatki ostrze podmienione na wersję połamaną w zygzak (osobna siatka z Blendera). | |
| Plansza tytułowa | Nasza nazwa w stylu gry (komiksowy napis), na kadrze przerobionym na mangę (ViewportFrame czarno-biały). Bez znaków z refki. | Throw Lasso: nazwa każdej animacji własna |
| Kamera w terenie | Każde ujęcie przez `clearView` (promień od celu do kamery, kamera przed przeszkodą), bo finisher może odpalić się w dowolnym miejscu mapy. | [[Animacja rzutu - kierunek anime]] |
| Pierwsza klatka bez zacięć | Wszystko zbudowane i wczytane przed startem (`PreloadAsync`), kosmiczne/dalekie części wstawione do świata wcześniej. | Jowisz: „przejście nierówne” |
| Błyski | Ostrzeżenie o szybkich błyskach w opisie gry; unikać serii czerwonych błysków na cały ekran. | [[Animacja rzutu - kierunek anime]] |

## Co już jest w Ragdoll Mayhem

- Potok Blender → wypieczony ruch: `assets/menu/play_intro.py` → `src/client/PlayIntro.luau` (root, 14 stawów, kamera, FOV, 30 kl./s), odtwarzanie na awatarze gracza (`MenuPuppet.luau`).
- Manekiny R15 z ragdollem (`src/shared/Ragdoll.luau`), gwiazdki KO (`KoStars.luau`), odczucie trafień (`HitFeel.luau`).
- Komiksowy styl: bronie z czarną obwódką (`assets/weapons/comic.py`), nakładka z liniami mangi i półtonami, gwiazda `burst.png` (`Fx.luau`).
- Katana w Arsenale (gdyby miecze miały nawiązywać do broni z gry).

## Decyzje Agora (2026-12-01)

| Temat | Decyzja |
|---|---|
| Długość w grze | **ok. 20 s** (refka ok. 45 s) |
| Manekin | targany deszczem (w impact frame'ach miota się od trafień), kolos wbija się tuż obok, fala wyrzuca go jako ragdoll w powietrze |
| Zasięg | cel i wszystkie manekiny pod kopułą (kamera pokazuje cel) |
| Miecze | własny złoty miecz w stylu gry: złote ostrze ze świecącymi znakami, czarna komiksowa obwódka, czerwona wstęga przy jelcu kolosa |
| Podłączenie (ult, ładowanie, kto widzi) | później; na start uruchamiane testowo przy najbliższym manekinie |

## Storyboard v1 (~20 s, do zatwierdzenia)

Kopuła stoi nad celem. Gracz to jego własny awatar R15 w trzeciej osobie (kopia, jak w `MenuPuppet`), na końcu cięcie do zwykłej kamery w pierwszej osobie, jak w refce. Manekin w filmie to kopia z wypieczonym ruchem (pewny kadr); na cięciu do gry prawdziwy manekin dostaje ten sam wyrzut i leci już fizyką. Pięć czytelnych póz gracza: pewny krok, przysiad i wybicie, luźne unoszenie się, szarpnięcie w T/Y, wskazanie w dół.

| # | Czas (s) | Z refki | Ujęcie | Gracz / manekin | Efekty | Dźwięk |
|---|---|---|---|---|---|---|
| 1 | 0,00–1,20 | A | nisko zza ramienia manekina, gracz idzie na kamerę | gracz 2–3 pewne kroki; manekin oszołomiony, gwiazdki KO | ciepły zachód wchodzi w 0,4 s, złote drobinki, mgiełka przy stopach | wiatr, narastający dzwięk |
| 2 | 1,20–2,00 | B | z dołu, bardzo daleko | przysiad i wystrzał w górę (0,1 s), potem kropka z poświatą ok. 25 studów nad celem | słup białego światła | świst w górę |
| 3 | 2,00–2,90 | C | przodem, tors i twarz | luźno wisi, lekko się kołysze; 2,77–2,90 (4 kl.) szarpnięcie w T | | cisza przed |
| 4 | 2,93–3,10 | D | z tyłu, daleko | ręce w Y | **impact** 3 kl. (sylwetka czarno-biała), 2 kl. koloru z czerwoną poświatą i poziomą linią fali | uderzenie |
| 5 | 3,10–3,60 | D | to samo | wisi w Y | noc w jednej klatce, słup światła w górę, fala po horyzoncie, zapala się brzeg kopuły | niski grzmot |
| 6 | 3,60–4,20 | E | to samo | | portale rozkwitają od gracza falą, w 0,4 s pełny kadr | kaskada dzwonków |
| 7 | 4,20–5,30 | F | z boku, płynie | | ściana portali w perspektywie, błyski-gwiazdki | szum energii |
| 8 | 5,30–6,80 | G, H | odjazd, potem szybki zjazd na cel | gracz maleńki w zenicie | kopuła nad celem, runiczny krąg się obraca, promienie do brzegu | narastanie |
| 9 | 6,80–7,00 | J | bat-cięcie | | biały rozbłysk | trzask |
| 10 | 7,00–8,40 | J | z boku, blisko gracza na tle ściany portali | 7,20 wyrzut ręki w dół na cel | miecze wylatują z portali jako długie złote smugi, najpierw pojedynczo, potem gęsto | świsty mieczy |
| 11 | 8,40–9,10 | K | od manekina w górę | | krąg w zenicie, kopuła, nadlatujący deszcz | narastający świst |
| 12 | 9,10–9,93 | L | to samo | | biała klatka → **rozbita szyba**, miecz przebija ekran, odłamki dryfują, kolorowe obwódki pęknięć | pęknięcie szkła |
| 13 | 9,93–11,00 | M | nisko z boku | manekin szarpany trafieniami; inne manekiny w zasięgu też obrywają | ulewa smug, miecze wbijają się w ziemię, kurz i iskry przy każdym | seria wbić |
| 14 | 11,00–12,40 | N | kilka planów | sylwetka manekina targanego trafieniami | **seria impact frame'ów**: szkic 2 kl. → sylwetki z odwracaniem na trafieniach w nieregularnym rytmie (ok. 10 zmian), przecinające się smugi; na koniec szkic całej kopuły 3 kl. | uderzenia na każdą zmianę |
| 15 | 12,40–13,00 | O, Q | szeroko, potem z ziemi | manekin osuwa się w środku pola mieczy | kolor wraca, kopuła leje; las wbitych mieczy | opadające echo |
| 16 | 13,00–14,00 | R | w górę | | smugi zakręcają w wir, unoszą się i zwężają do pierścienia w chmurach | zasysanie |
| 17 | 14,00–14,90 | S | z dołu | | burza, błyski odsłaniają czubek kolosa; biały romb i fala-pierścień; czubek rośnie w pierścieniach, iskry | grzmoty, wysoki dzwięk |
| 18 | 14,90–15,30 | T | | | **plansza z nazwą** (nasza, komiksowa) na kadrze w czerni i bieli, przenika w następne ujęcie | akcent |
| 19 | 15,30–15,55 | U | od dołu | | szkic kolosa w sepii | |
| 20 | 15,55–16,90 | V–X | u podstawy, w górę | kolos wbija się tuż obok manekina, **fala wyrzuca manekina w powietrze** | zygzak ostrza 4 kl., gruz, błyskawice, aureola, sepia 0,15 s w 16,2, kolejne mniejsze miecze | potężne uderzenie, kruszenie |
| 21 | 16,90–17,60 | Y | bardzo blisko jelca | | czerwona wstęga łopocze, biały klejnot, pierścień aureoli; w 17,35 snop iskier z klejnotu | dzwon |
| 22 | 17,60–17,85 | Z | wzdłuż ostrza w dół | | złote prześwietlenie z pionowymi smugami | |
| 23 | 17,85–19,40 | AA | nisko szeroko, powoli płynie | manekin spada jako ragdoll, KO | kolos i pole świecących mieczy, żar | wybrzmienie |
| 24 | 19,40–20,00 | AB | kamera gracza (FPP) | gracz na ziemi przed kolosem | noc oddaje w ok. 1 s, miecze zostają i gasną po kilku sekundach | |

## Blender v1 (2026-12-01)

Agor: robimy w Blenderze przez MCP. Scena zbudowana w jego Blenderze (wcześniej wyczyszczony, po zgodzie Agora, z zapisanej sceny petów z Grow an Egg) i wyrenderowana do podglądu.

- `assets/finisher/sword_rain.py` buduje całą scenę od zera: w otwartym Blenderze `exec(open(PATH).read(), {"__name__": "__main__", "REPO": REPO})` (podmienia tylko obiekty `SR_*`), w tle `Blender -b -P assets/finisher/sword_rain.py -- --save assets/finisher/sword_rain.blend --frames DIR --scale 50 --samples 16`.
- `assets/finisher/sword_rain.blend`: zapisana scena do oglądania (zmiany wprowadzać w skrypcie).
- Układ: studs Robloxa, początek w stopach celu, gracz wchodzi od +Z (patrzy na -Z), manekin patrzy na +Z. Blender (x, y, z) = Roblox (-x, z, y), jak w `play_intro.py`.
- Gracz: zastępczy awatar R15 z `play_intro.py` (te same stawy i konwencja póz). Manekin: prawdziwe siatki gry z `assets/army/dummy_body.obj` na tym samym szkielecie. Pięć póz gracza: krok, przysiad i wystrzał, luźne unoszenie, T/Y, wskazanie w dół; na końcu lądowanie bohatera i stanie.
- Kamera: 23 ujęcia ze storyboardu, twarde cięcia (ostatni klucz ujęcia trzyma do cięcia), wstrząs po wbiciu. W ujęciu FPP ciało gracza znika jak w grze.
- Miecze (nasz projekt): złote ostrze z fazowaną krawędzią i świecącymi rombami, skrzydlaty jelec, biały klejnot, czerwono owinięta rękojeść, czarna komiksowa obwódka wypieczona w siatce. Trzy rozmiary: mały (ok. 7 studów, deszcz), średni (40, dwa obok kolosa), kolos (90 ostrza, osobna siatka zygzaka na 4 klatki, czerwona wstęga).
- Kopuła: 470 portali (złote pierścienie, biały środek) rozkwita falą od punktu za graczem, krąg runiczny w zenicie (własne znaki geometryczne), 16 promieni, obręcz. **Kopuła zamyka się 12,7–13,0 s**, przed wirem: kolos spada z wysokości ponad nią i inaczej byłby zasłonięty (tak też jest w refce: wir i kolos na samym niebie).
- Deszcz: 282 miecze (40 w ujęciu wskazania, 12 prawie trafień, 230 ulewy) tylko z wysokich portali (stromo, stoją w ziemi), 12 „prawie trafień” 2,7 studa od manekina zgranych z jego szarpnięciami (bez przebijania), wolne miejsce przy kamerach przy ziemi i pod kolosem.
- Gracz odsuwa się na (0, 26, 26) przed wirem, żeby nie wisiał w każdym ujęciu w górę (w refce rzucającego wtedy nie widać), i stamtąd ląduje w ujęciu skutku.
- Znaczniki na osi czasu (`MARKS` w skrypcie): każde zdarzenie, które obsłuży gra (Impact1, Night, PortalsBloom, Shatter, ImpactFrames, Title, Sepia1, Slam, Zigzag, Sepia2, GemSparks, Whiteout, ToFirstPerson…).
- **W podglądzie nie ma** (zrobi gra): impact frame'ów, rozbitej szyby, planszy z nazwą, szkiców w sepii, cząsteczek, poświaty (bloom), kurzu i iskier przy wbiciach, dźwięku. Tekstury i światło dobrane do podglądu w Blenderze, nie do gry.
- Szkielet gracza w podglądzie to zastępstwo: w grze ruch zagra na awatarze gracza (jak `MenuPuppet`).

### Przegląd podglądu klatka po klatce (v2)

Pierwszy render przejrzany na stykówkach co 0,1 s i porównany z klatkami refki. Poprawione:

- **Smugi na cięciach**: rozmycie ruchu z migawką na środku klatki mieszało klatkę cięcia z poprzednim ujęciem. Migawka od początku klatki (`motion_blur_position = START`), 0,5. W grze rozmycia nie ma, więc problem dotyczy tylko podglądu.
- **Wystrzał (1,2 s)**: kamera patrzyła w puste niebo, gracz był pod kadrem. Teraz dalej i niżej: przysiad obok manekina na dole, słup i kropka w górze.
- **Wskazanie (6,8–8,4 s)**: gracz był skulony i widziany od dołu. Teraz profil na wysokości gracza na tle ściany portali (jak w refce), poza wyprostowana, ręka rzucona w przód i w dół.
- **Widok manekina w górę (8,4–9,9 s)**: czubek głowy manekina wchodził w kadr jako szara plama. Kamera za nim, czysty widok na kopułę i krąg.
- **Druga klatka serii trafień (11,4 s)**: z góry manekin ginął w klatce z mieczy. Teraz z ukosa, sylwetka czytelna (ważne pod impact frame'y).
- **Czubek kolosa (14,0–14,9 s)**: był za mały i ciemny. W refce czubek widać dokładnie od dołu jako romb, w dużym zbliżeniu, na tle gwiazd. Teraz teleobiektyw (fov 22 → 16), kolos ma własny, świecący pomarańczowy materiał i światło przy czubku (oświetla chmury, potem plac).
- **Czarna klatka w 16,8 s**: lecący gruz spadał na obiektyw ujęcia u podstawy. Gruz omija teraz kamerę.
- **Gwiazdy** na nocnym niebie (w grze: `Sky.StarCount`), ciepłe światło żaru w ujęciu skutku.
- **Miecze zasłaniały manekina** w ujęciach przy ziemi (gęstszy deszcz). Zasada: od każdej kamery przy ziemi, która patrzy na cel, zostaje wolny korytarz (2,6 studa od linii kamera–cel), „prawie trafienia” nie stają między celem a kamerami serii trafień ani tuż przed obiektywem. W grze ta sama zasada przy losowaniu miejsc wbicia (kamera finishera jest znana z góry).
- Pierwsze dwa błyski burzy słabsze: w teleobiektywie chmury z bliska wyglądały jak szare balony.

## Uwagi Agora do podglądu v2 (2026-12-01) — DO ZROBIENIA

Agor obejrzał `assets/finisher/sword_rain_preview.mp4` (20 s) i kazał to zapisać na następną sesję, bez poprawiania teraz.

1. **Całość za szybka, ma być dłuższa.** Każdy moment potrzebuje więcej oddechu (refka ma ok. 40 s akcji, my 20 s). Nową długość ustalić z Agorem przed przebudową osi czasu (`MARKS`, `SHOTS`, klucze gracza i manekina).
2. **Ok. 6 s: przejście po zbliżeniu jest za nagłe.** Chodzi o koniec ujęcia z kopułą (5,3–6,8 s: odjazd, potem szybki zjazd na plac), po którym od razu jest cięcie na profil gracza na tle portali (6,8 s). Zjazd jest za szybki, a cięcie za ostre. Do zrobienia: zwolnić zjazd, dłużej go trzymać, a samo przejście złagodzić. W refce jest tam biały rozbłysk (J, 15,23–15,60), którego w podglądzie nie ma, więc warto go zrobić już w Blenderze.
3. **8–12 s (widok w górę, szyba, ulewa, seria trafień): w ogóle nie czuć ciężaru uderzeń, „nic się nie dzieje”.** Kamera ma pracować tak, żeby czuć siłę. Pomysły do sprawdzenia:
   - wstrząs na każde wbicie i trafienie (krótki, mocny, szybko gaśnie, nieregularny rytm);
   - szarpnięcie zoomu lub najazdu na trafieniu, krótkie odskoki kamery;
   - zatrzymanie akcji na 2–3 klatki przy mocnych trafieniach (hit-stop), potem pełna prędkość;
   - szybkie przerzuty między planami w rytmie trafień (jak w refce P: „szybkie przerzuty kamery”);
   - mocniejsze reakcje manekina, kurz i odłamki przy wbiciach (już w podglądzie, nie tylko w grze);
   - kamera, która jedzie lub krąży w trakcie ulewy, zamiast stać.
4. **Ogólnie:** dopracować wszystko, wierniej odwzorować refkę i zrobić to bardziej epicko.
5. **Najpierw opracować komiksowe VFX w Blenderze** (osobne, duże zadanie, Agor: „trzeba dużo czasu poświęcić”): [[VFX w Blenderze - styl komiksowy (do opracowania)]]. Efekty mają być w podglądzie, nie tylko w grze.

## Uwagi Agora do podglądu v3 (2026-12-01)

Agor obejrzał v3 (komiksowe VFX z Blendera):

> „To jest już nieźle, jeśli chodzi o Frame Impact, ale nie do końca są one przemyślane, mam wrażenie. Musiałbyś jakoś przestudiować, na przykład jak One Piece używa Frame'ów i inne studia animacyjne do anime głównie, jak oni tego używają, w jakich momentach, żeby miały jakby impact frame odpowiadały jakby akcji na ekranie, a nie po prostu były, żeby były i dodatkowo poza nimi musi być jakiś ciężar tych ruchów i tak dalej. No jest lepiej, ale jeszcze dużo musisz się nauczyć.”

1. **Impact frame'y są, ale bez przemyślenia.** Mają wynikać z akcji na ekranie (co uderza, w co, z jaką siłą, w którą stronę), a nie pojawiać się dla samego efektu. Najpierw nauka: jak używa ich One Piece i inne studia anime, w jakich momentach i po co. Notatka: [[Impact frame'y w anime - kiedy i po co]].
2. **Poza impact frame'ami musi być ciężar ruchu**: przygotowanie, zatrzymanie, przeniesienie siły, reakcja trafionego, wybrzmienie. Same karty tego nie dadzą.

## Podgląd v4 (2026-12-01): 40 s, impacty według anime

Długość ustalona z Agorem: ok. 40 s (wyszło 40,5 s, 1217 klatek). Zmiany według [[Impact frame'y w anime - kiedy i po co]]:

**Oś czasu.** Storyboard w `sword_rain.py` jest dalej pisany w sekundach v3 („czas historii”, teraz od −1,0 s, bo marsz jest dłuższy). Funkcja `W()` (tabela `WARP`) zamienia go na czas filmu. Spokojne momenty oddychają: zawis przed T/Y 4× wolniej, noc, kopuła i zjazd 2,5×, burza 2,5×, skutek 1,5–2×. Szarpnięcia, wyrzut i trafienia idą w pełnym tempie. Kopnięcia kamery, wstrząs i efekty są liczone w klatkach filmu, więc w wolnych fragmentach nie zwalniają. Fragment renderu: `-- --frames DIR --from 20 --to 26` (sekundy filmu).

| Czas filmu | Co się dzieje | Impact (zasada) |
|---|---|---|
| 0–2,2 s | marsz do manekina (dłuższy) | brak |
| 3,8–6,9 s | zawis i bezruch przed T/Y | brak (bezruch przed mocą) |
| 7,08 s | T/Y | 4 klatki: czerń, sylwetka, negatyw (wyzwolenie mocy, ten sam kadr) |
| 16,8 s | cięcie na profil gracza | biel gasnąca przez 7 klatek |
| 20,4 s | szyba kopuły pęka | 4 klatki: biel, progowanie, negatyw (wyzwolenie) |
| 21,7–24,9 s | 12 trafień deszczu | 9× jedna klatka rozjaśniona, 2× jedna karta sylwetki z koroną kolców (miecze i manekin czarne na białym) |
| 24,9 s | ostatnie, najmocniejsze trafienie | **hit-stop 6 klatek** z serią w środku: biel, sylwetka, progowanie, negatyw, potem szarpnięcie manekina |
| 28,6–32,8 s | kolos schodzi przez burzę (2,5× wolniej) | 5 błysków piorunów: 1–2 klatki sylwetki (czarne ostrze na białym niebie) |
| 32,8–33,2 s | **zatrzymanie 12 klatek**: czubek wisi nad placem obok klęczącego manekina (osobne ujęcie, kamera drży) | brak |
| 33,2 s | wbicie | jedna czarna klatka tuż przed kontaktem, potem **kulminacja 17 klatek** (biel, białe sylwetki, progowanie, negatyw, szkic, czerń, sylwetki, negatyw, odwrócone progowanie, białe sylwetki) |
| od 33,8 s | skutek | kolor wraca w **nowej tonacji** (karmazynowe cienie, złote światła), korona kolców trzymana 8 klatek, linie, pył, gruz i lot manekina 2× wolniej, wstrząs gaśnie przez 1,3 s |
| 36,9–37,6 s | zjazd po ostrzu, złote wybielenie | bez zmian |
| 37,3–40,5 s | pole mieczy, gracz ląduje, widok z oczu | bez kart |

Usunięte z v3, bo nie miały powodu w akcji: serie na każdym trafieniu, szkic kopuły, plansza w bieli, obie sepie, karta z rastrem.

W bibliotece `comic_fx.py` doszedł wygląd `fx_grade`: mapa gradientu (jasność → karmazyn, bursztyn, blade złoto) na 65% obrazu. Karty impactu go nie ruszają (`KEEP`). Miecze deszczu są teraz bohaterami kart (czarne w sylwetkach), bo to one są akcją.

## Uwagi Agora do podglądu v4 (2026-12-01)

> „zbliżenie na początku za długie, bardzo tandetnie wygląda ten efekt na 18 sekundzie i od 18 do 22 strasznie mało dzieje się / ciężaru mają te miecze, zero dynamiki, wygląda jakby jakieś patyczki spadały, efekt pojawienia się dużego miecza do poprawy i ulepszenia, spada za wolno, ale nie że ma szybciej, tylko nie czuć, że to jest ogromny ciężki miecz, i to między 36 a 37 jest dziwne. Dodatkowo do poprawy nowe modele i zapytaj się (grill me), co jeszcze.”

1. Zbliżenie na gracza na początku (zawis 3,8–6,9 s) za długie.
2. Efekt w okolicy 18 s wygląda tandetnie (do ustalenia z Agorem, który dokładnie).
3. 18–22 s: miecze deszczu bez ciężaru i dynamiki, „patyczki”.
4. Pojawienie się kolosa do poprawy: nie chodzi o szybsze spadanie, tylko o poczucie ogromu i ciężaru.
5. 36–37 s (zbliżenie na jelec z klejnotem, iskry, przejście w zjazd po ostrzu) jest dziwne.
6. Nowe modele (punkt 4 „Do zrobienia”).
7. Dopytać Agora o resztę (wywiad pytanie po pytaniu).

### Odpowiedzi Agora (wywiad, 2026-12-01) i plan v5

| Temat | Decyzja Agora |
|---|---|
| Zbliżenie przed T/Y | ok. **1 s** i **aura**: złote płaskie płomienie (komiksowe, na dwójki) |
| „Efekt na 18 s” | to nie efekt, tylko **dziwne przejście**: nie wiadomo, co się dzieje, kamera nieregularnie przeskakuje |
| 17–19 s | **przebudować**: szeroko gracz w niebie przed kopułą wskazuje w dół → cięcie na gest → miecze wystrzeliwują z portali → kamera leci za jednym mieczem aż do manekina |
| Deszcz 18–22 s („patyczki”) | **przestudiować, jak robi to anime**; do tego **uderzenie przy wbiciu** (pył, pęknięcia, odłamki, wstrząs) i **smuga z przyspieszeniem** (wystrzał z portalu z błyskiem, gruba komiksowa smuga) |
| Kolos | **lepszy efekt pojawienia się**: wysuwa się z **wielkiego portalu** (gigantyczny krąg runiczny otwiera się w chmurach, ostrze powoli z niego wychodzi, potem spada); **chmury rozrywa fala** |
| 36–37 s | zjazd w dół po ostrzu wygląda, jakby miecz dopiero spadał, choć już tkwi w ziemi → **odjazd od jelca**: kamera cofa się i pokazuje cały miecz sterczący nad miastem, potem spokojne przejście w skutek |
| Modele | **wszystko naraz**; brief na wzór promptu Agora do modeli (spychacz) przerobiony pod finisher: [[Finisher - deszcz mieczy - brief modeli]] |
| Nauka | pobrać 3 ujęcia z Fate (Sakugabooru) i uczyć się, **jak anime ogarnia ciężar, scenografię i inscenizację**, nie kopiować |

#### Plan v5 (kolejność)

1. **Modele wszystkiego** według [[Finisher - deszcz mieczy - brief modeli]] (miecze, kolos z klejnotem i wstęgą, wielki portal kolosa, małe portale, krąg, chmury z pierścieniem, gruz, bruk, krater, domy z pękniętymi oknami, plac). `sword_rain.py` dołącza je z `assets/finisher/models/sword_rain_models.blend`.
2. **Początek:** zbliżenie przed T/Y skrócone do ok. 1 s, złota aura z płaskich płomieni na dwójki, złote światło z dołu, drobinki w górę.
3. **17–19 s od nowa:** szeroko gracz w niebie przed kopułą wskazuje w dół → cięcie na gest → miecze wystrzeliwują z portali (błysk u wylotu) → kamera leci za jednym mieczem aż do manekina.
4. **Deszcz (zasady z [[Ciężar i skala w anime - deszcz broni (Fate)]]):** salwy z oddechami, gruba smuga i przyspieszenie, kilka mieczy w zbliżeniu (przelot przy kamerze, od błysku do pełnego kadru), każde bliskie wbicie z rozbłyskiem, łukami iskier, kłębem pyłu, odłamkami bruku i krótkim wstrząsem, wbite miecze zostają w kadrze, manekin jako sylwetka na tle rozbłysków.
5. **Kolos:** w chmurach otwiera się wielki portal (pierścienie obracają się, szprychy się rozsuwają), ostrze powoli się wysuwa, fala rozrywa chmury (pierścień chmur), potem spadanie; ujęcie z placu, gdzie manekin i domy są maleńkie.
6. **Wbicie:** przed serią czarna i biała klatka, krater z pęknięciami, przerywnik z pękającymi szybami w domach.
7. **36–37 s:** zamiast zjazdu po ostrzu odjazd od jelca, cały miecz stercząc nad miastem, spokojne przejście w skutek.
8. Render, przegląd klatka po klatce, film dla Agora.

## Podgląd v5 (2026-12-01): modele, portal kolosa, lot za mieczem

Zrobione według planu v5 po „lecisz” Agora. Ok. 39,4 s.

| Czas filmu (s) | Co się dzieje | Zmiana względem v4 |
|---|---|---|
| 0–2,2 | podejście do manekina, wybicie | modele domów, placu, bruku |
| 3,8–4,9 | **zbliżenie na gracza (ok. 1 s)**, od 4,2 s złota aura: płaskie płomienie na dwójki, światło od dołu, drobinki w górę | było 3,2 s; aura nowa, trwa do wskazania |
| 4,9 | T→Y, czarna klatka i sylwetka | bez zmian |
| 5,3–13,5 | noc, kopuła portali, krąg runiczny, odsłonięcie kopuły z placu | koniec ujęcia bez zjazdu na plac |
| 13,5–15,1 | **szeroko: mały gracz na tle kopuły wskazuje w dół** | nowe |
| 15,1 | **cięcie na gest**: biała klatka, portale strzelają, błysk u wylotu każdego, linie mangowe | nowe |
| 15,1–16,0 | z bliska przy portalu: miecz bohatera wychodzi i leci obok kamery | nowe |
| 16,0–17,5 | **kamera leci obok jednego miecza** aż do manekina; miecz przyspiesza za grubą smugą, wbija się obok manekina (sylwetka, pył, iskry, fala, pęknięcia, odłamki, kopnięcie kamery) | zamiast dziwnego przejścia 17–19 s |
| 17,5–19,5 | z placu w górę na kopułę: salwa 1 ląduje; 18,1 jeden miecz rośnie od błysku do pełnego kadru i mija obiektyw; 18,2 salwa 2 (biała, progowanie, negatyw) | deszcz salwami z oddechami |
| 19,5–22,9 | 12 bliskich wbić przy manekinie z kopnięciami kamery, ostatnie z hit-stopem | miecze z modelu, smugi, pęknięcia, odłamki zostają |
| 23,8–25,8 | pole mieczy, wir w górę w chmury | – |
| 25,8–28,8 | **wielki portal w chmurach**: pojawia się, pierścienie kręcą się w różne strony, 27,0 szprychy się rozsuwają, rdzeń rozbłyska (biała i negatyw), **fala rozrywa pierścień chmur i rozpycha chmury**, ostrze powoli wychodzi z rdzenia (części nad portalem nie widać) | nowe |
| 28,8–30,0 | **daleko z dołu: maleńkie miasto, nad nim portal i wysuwający się kolos** | nowe ujęcie skali |
| 30,0–31,9 | spadanie, zatrzymanie czubka nad placem, wbicie (czarna i biała klatka, 17 klatek serii), krater z pęknięciami | krater z modelu |
| 33,6–34,2 | **przerywnik: pękają szyby w domu przy placu** | nowe |
| 34,2–35,0 | jelec, klejnot, iskry | – |
| 35,0–36,2 | **odjazd od jelca**: cały miecz stoi nad miastem | zamiast zjazdu po ostrzu i białego wybielenia z liniami spadania |
| 36,2–39,4 | skutek, lądowanie gracza, przejście w pierwszą osobę | – |

### Uwagi Agora w trakcie przeglądu v5 (2026-12-01)

- **„O wiele za dużo jest tych portali na niebie małych. Nic nie widać w ogóle.”** Przyczyna: model portalu jest w metrach, a skrypt skaluje modele ×3,57 na studs, więc każdy portal wyszedł 3,6 raza większy niż w v4. 470 takich portali zlało się w biało-żółty dywan, na którym nie było widać ani gracza, ani mieczy. Poprawka:
  - promień portalu wrócił do 1 studa (`Matrix.Scale(1 / M2S)` w `portal_me`), rozmiar 3,0–4,4;
  - zostało **140 portali** zamiast 470, między nimi widać nocne niebo;
  - portal ma **ciemny środek** (`PortalVoid`, granat), złote pierścienie czytają się na nim, a rozżarzony środek jest mniejszy.
- **„Troszkę bardziej świecą.”** Obręcze świecą mocniej (emisja 2,2 zamiast 1,5, wewnętrzny pierścień 1,8 zamiast 1,25), środek większy, a wokół każdego portalu jest płaska, półprzezroczysta złota poświata (`PortalHalo`, 40%). W grze to może być Beam albo decal z poświatą.
- Ujęcie skali (28,8–30 s): kamera dalej (z 120, 2, 320), żeby cała brama zmieściła się nad maleńkim miastem; wcześniej była ucięta u góry kadru.
- Szerokie ujęcie wskazania (13,5–15,1 s): kamera bliżej (ok. 22 studów zamiast 37), gracz zajmuje ok. jednej trzeciej wysokości kadru i widać gest.

## Uwagi Agora do podglądu v5 (2026-12-02)

1. **„Te ujęcia od momentu, jak spada wielki miecz, są zbyt gwałtowne: kamera zmienia się często i nie zawsze wiadomo, z jakiego powodu.”** Między ujęciem skali a wbiciem było pięć cięć w niecałe 2 s (ujęcia po 0,15–0,6 s).
2. **„Ujęcie z domem usuń, jest trochę znikąd.”** Chodzi o przerywnik z pękającymi szybami (33,6–34,2 s).
3. **„Aura średnio wygląda.”**
4. **Styl efektów:** przysłał filmik z pokazem VFX do Robloxa i powiedział, że **dokładnie o taki styl chodziło mu od początku**, mamy go odwzorować. Rozbiór klatka po klatce i przepis: [[VFX w stylu battlegrounds - refka Haymaker (2026-12-02)]]. Z pytań: **złoto** w budowie refki i ten styl **wszędzie**.

## Podgląd v6 (2026-12-02): styl efektów z refki Agora, spokojniejszy montaż

- **Jedno ujęcie od spadania do skutku:** kamera stoi na placu, prowadzi spadające ostrze z bramy w dół (`fall_keys()`), zatrzymuje się z nim nad manekinem, bierze wbicie bez cięcia i po wbiciu powoli odjeżdża w górę i w tył. Zamiast 5 cięć w 2 s nie ma żadnego aż do jelca.
- **Bez przerywnika z domem.**
- **Nowa biblioteka efektów `assets/vfx/anime_fx.py`** w stylu refki (biały rdzeń, złoto, cienki czarny brzeg, poświata Bloom w kompozytorze):
  - wiry z sierpów;
  - czarne odłamki;
  - kopuła fali;
  - linie energii na ziemi, które potem zostają ciemną bruzdą;
  - płynna fala;
  - pół-pierścienie;
  - fontanny z ciemnymi bliźniakami;
  - płaski szary dym;
  - kropki i gwiazdki;
  - impact frame z rastrem i rombem;
  - aura.

  Galeria testowa: `Blender -b -P assets/vfx/anime_fx.py -- --frames DIR`, porównana obok refki klatka w klatkę.
- Gdzie są efekty:
  - **aura:** pionowe sierpy wokół gracza, kropki i gwiazdki w górę;
  - **wyloty z portali:** wir wokół wylotu;
  - **wbicia mieczy:** płaski wir, ciasny pionowy wir, odłamki, kopuła, dym, kropki;
  - **trafienia manekina:** pionowe sierpy;
  - **mocniejsze trafienia:** odłamki i kopuła;
  - **miecz-bohater:** linie energii pełzną do miejsca wbicia, impact frame z rastrem na 2 klatki;
  - **fala z bramy:** wir, płaska kopuła, pół-pierścienie;
  - **kolos:** w czasie zawieszenia linie energii pełzną przez plac. Przy wbiciu: czarna i biała klatka, impact frame z rastrem (3 klatki), negatyw, sylwetka, potem w kolorze: wiry, odłamki, dwie kopuły, trzy chromowe fale, pół-pierścienie, 8 fontann z bliźniakami, dym, kropki, a na końcu bruzdy.
- Po wbiciu scena zostaje w złotej tonacji (z v4), ale **efekty ją omijają** (`afx.keep_colour()`), żeby zachowały biel, złoto i czerń.
- Seria kart przy wbiciu skrócona z 17 do 8 klatek, bo refka ma jeden krótki impact frame.

### Przegląd v6 klatka po klatce (2026-12-02)

Poprawione po przeglądzie:
- **Linie energii były pod posadzką placu.** Płyty leżą na 0,11–0,12 studa, a linie na 0,04, więc było widać tylko kreski w fugach. Teraz domyślnie `z=0.2` w `afx.ground_lines`. Dotyczy też linii przy mieczu-bohaterze.
- **Kamera zawieszenia była za nisko** (1,2 studa): posadzka zajmowała cienki pasek kadru. Teraz stoi na 2,6 studa i patrzy poziomo, posadzka zajmuje dolną połowę. Linie przy kolosie biegną z boków placu i zza ostrza w polu widzenia, a nie zza kamery, i pełzną równo (`ease=1.0`).
- **Bez kart błyskawic w czasie spadania** (30,17 i 31,30 s): w jednym ujęciu od bramy do wbicia rwały obraz. Pioruny zostają, ale bez sylwetek.
- **Poświata zalewała niebo brązową mgłą.** Przy progu 0,95 setki portali (emisja do 2,2) sumowały się w poświatę na całym kadrze: najciemniejsze 10% nieba miało jasność 56/255, a w v5 tylko 2. Teraz próg 2,6, siła 0,8, rozmiar 0,45 (`afx.bloom`). Przez próg przechodzą tylko białe rdzenie efektów (emisja 3,5), portale są znów ostre, a niebo ciemne (22/255). Cały film przerenderowany.

Nauka:
- poświatę ustawiać progiem powyżej emisji świata (portale, okna, klejnot), tak żeby przechodziły tylko rdzenie efektów, i sprawdzać ciemne tło na liczbach, nie tylko na oko;
- efekt kładziony na ziemi trzeba sprawdzić względem wysokości posadzki i kąta kamery. Przy kamerze tuż nad ziemią płaskie linie znikają, chyba że biegną w stronę kamery albo są w kadrze przez cały ruch.

## Podgląd v7 (2026-12-02): nauka z refek domeny ognia i czerwonej kuli

Wszystkie 9 propozycji z [[Refki VFX - domena ognia i czerwona kula (2026-12-02)]] (sekcja „Przepis pod nasz finisher”). Zbudowane i wyrenderowane przez Blender MCP w Blenderze Agora (nie w tle), scena zapisana jako `assets/finisher/sword_rain.blend`. Długość 40,7 s (1223 klatki), o 1,3 s dłużej przez słup światła.

- **Ładowanie mocy w zbliżeniu** (`afx.gather`, 3,9–4,9 s): szary wiatr wciągany do środka, złote drobiny lecą do piersi, rdzeń na piersi rośnie, na końcu błysk gwiazdki, a potem czarna klatka i karty.
- **Cięcia przez efekt** (`afx.wipe`) w 4 miejscach: gest (7,20), przed deszczem (9,93), przed wirem (13,00), przed jelcem (16,90). Każde: klatka smug, klatka kremowa ze złotymi smugami, klatka czarna z kremowymi smugami, klatka smug na nowym ujęciu. Kąt smug inny w każdym cięciu.
- **Czarny kolczasty wybuch** (`afx.black_burst`) na pierwszym mocnym trafieniu, w miejscu sylwetki.
- **Przed wbiciem kolosa** (zawieszenie):
  - złoty okrąg rysowany na placu (`afx.ring_draw`, gwiazdka na czele), pięć linii energii;
  - implozja: okrąg rozbłyska, linie i okrąg zwijają się w 4 klatki, smugi zbiegają się do punktu pod ostrzem (`afx.converge`);
  - 3 puste klatki (sam plac i ostrze), potem czarna, biała i karta z rastrem.
- **Karty z gwiazdami po wbiciu** (`afx.star_card`, 6 klatek): biała z czarnymi gwiazdkami, czarna z białymi, biała ze złotymi, na końcu same drobinki.
- **Akcent karmazynu i fioletu** (`afx.mat_accent`) i czarne wstęgi w wirach przy bramie i przy kolosie.
- **Poszarpane końce wstęg:** czoło odsłaniania i znikania falowane szumem, a nie prostą kreską.
- **Słup światła na ostrzu** (`afx.pillar`), który cienieje do linii przed cięciem na jelec.
- Efekty nie rzucają cieni (`visible_shadow=False`), bo rdzeń ładowania kładł cień na postać.

Gdzie w filmie (sekundy filmu): ładowanie 3,9–4,9; cięcia 15,1 / 19,5 / 24,4 / 35,5; czarny wybuch 20,6; okrąg i implozja 31,5–32,1, puste klatki 32,07–32,13, karty z gwiazdami 32,33–32,50; słup 33,9–35,0.

### Przegląd v7 klatka po klatce (2026-12-02)

Przejrzane wszystkie 1223 klatki na ponumerowanych arkuszach. Poprawione:
- **Przez karty cięcia przebijała się rękojeść miecza** lecącego tuż przy kamerze (cięcie 19,5 s). Karty wisiały 1 stud przed kamerą. Teraz `_card_root` stawia je tuż za bliską płaszczyzną cięcia (1,5 × `clip_start`) i zmniejsza w tej samej skali, więc wyglądają tak samo, a nic ze sceny nie wejdzie przed nie. 22 klatki z kartami przerenderowane w Blenderze Agora.

Bez zmian, do oceny Agora: biała kreska (krawędź fali startu widziana z boku) wisi w kadrze przez ok. 1,5 s po wystrzale (5,2–6,6 s); była już w v6.

Nauka: wszystko, co przyczepione do kamery (karty, plansze), stawiać tuż za `clip_start`, a nie na sztywnej odległości, bo w ujęciach lotu obiekty bywają bliżej obiektywu niż karta.

## Uwagi Agora do podglądu v7 (2026-12-02)

> „Zajebiście, jest bardzo duża poprawa.”

Co to potwierdza (trzymać się tego dalej):
- Kierunek z refek battlegrounds jest właściwy: cięcia przez efekt zamiast zwykłych cięć, ładowanie z ruchem do środka, okrąg i implozja z pustymi klatkami przed huknięciem, karty z gwiazdami, akcent karmazynu, skutek, który cienieje. Przepisy: [[VFX w Blenderze - styl komiksowy (do opracowania)]], sekcja „Dodatki v7”.
- Sposób pracy, który dał tę poprawę:
  1. Refka klatka po klatce, przy natywnym fps.
  2. Ponumerowane propozycje spisane pod nasz finisher.
  3. Każda propozycja jako osobna funkcja w `anime_fx.py`, sprawdzona na klatkach testowych.
  4. Render przez Blender MCP u Agora.
  5. Przegląd wszystkich klatek, poprawki i dopiero wtedy wysyłka.
- Biała kreska fali startu (5,2–6,6 s) nie przeszkadzała na tyle, żeby ją wymienić; zostaje, dopóki Agor nie powie inaczej.

## Przejście do gry: decyzje Agora (wywiad, 2026-12-02)

Po v7 Agor wybrał „wywiad i do gry”. Odpowiedzi z czterech rund:

| Sprawa | Decyzja |
|---|---|
| Nazwa | **HEAVEN'S ARMORY** (plansza tytułowa i HUD) |
| Jak się odpala | **Ult ładowany paskiem** (nie moc w ekwipunku, nie podmiana CATACLYSM) |
| Co ładuje pasek | trafienia manekinów (po trochu) i KO (dużo więcej); pasek rośnie, gdy się gra |
| Tempo | pełny pasek po ok. 3 min normalnej gry (ok. 15 KO) |
| Klawisz | **U** na komputerze + duży przycisk ULT na ekranie (telefon, pad), świeci przy pełnym pasku |
| Dostęp | **pierwsze użycie za darmo, raz na konto** (zapis w danych gracza); potem **nowy osobny pass**. Pass zakłada Agor w panelu Roblox i podaje ID; do tego czasu w kodzie jest miejsce na ID. Bez passa pełny pasek po darmowym użyciu pokazuje zachętę do kupna |
| Cel | manekin, na którego gracz patrzy; jeśli żaden, najbliższy w promieniu ok. 60 studów; jeśli nie ma żadnego, ult się nie odpala, a pasek zostaje pełny |
| Długość | **pełny film (ok. 40 s) + przycisk POMIŃ**; pominięcie skacze do wbicia kolosa i KO |
| Miejsce | **osobna, ukryta scena** z placem i domami z podglądu, poza mapą; gracz i cel trafiają tam na czas filmu i wracają |
| Skutek | cel dostaje **KO** (ragdoll, kasa jak za zwykłe KO); po powrocie na mapie zostaje na chwilę **pole mieczy**, które potem znika |
| W trakcie | gracz nietykalny, świat na mapie działa dalej; po powrocie stoi tam, skąd odpalił |
| Dźwięk | **SFX i epicka muzyka** z Creator Store, sprawdzone w Studio (skill `roblox-sfx`) |
| Wydanie | **najpierw tylko build dev** (`src/`); do publicznego (`live/`) po teście i akceptacji Agora |
| Wydajność | na komputerze pełne efekty; na telefonie i w PerfMode mniej portali, mieczy i cząstek, ale ten sam montaż i karty |

### Plan przejścia do gry (etapy)

1. **Pętla rozgrywki**, na razie bez filmu z efektami:
   - pasek ulta na serwerze (ładowanie z trafień i KO), HUD z paskiem, przycisk ULT i klawisz U;
   - darmowe pierwsze użycie zapisane w danych gracza, sprawdzanie passa (miejsce na ID);
   - wybór celu na serwerze, nietykalność, przeniesienie na ukrytą scenę i powrót;
   - POMIŃ, KO celu z kasą, pole mieczy po powrocie;
   - test w Studio.
2. **Scena i kamera:**
   - plac i domy w Roblox z modeli finishera (import siatek: przez Studio albo upload za zgodą Agora);
   - ruch kamery, postaci i kluczowych obiektów zapisany z Blendera do modułu Luau (`--bake`, jak `assets/menu/play_intro.py`);
   - odtwarzacz filmu na jednym zegarze, z trzymaniem sekundy do zrzutów.
3. **Efekty:** przeniesienie elementów `anime_fx` do Roblox (wstęgi jako MeshParty lub Beamy z teksturą, karty i cięcia w ScreenGui, Bloom w Lighting), portale i deszcz mieczy.
4. **Dźwięk:** SFX i muzyka przez skill `roblox-sfx`.
5. **Wydajność i telefon:** lżejsza wersja w PerfMode, pomiary, test Agora, potem `tools/promote.py` do `live/`.

#### Etap 1 zrobiony (2026-12-02, build dev)

Pliki:
- `src/shared/HeavensArmory.luau`: zasady i liczby (pasek 100, KO +5, trafienie +0,5 najwyżej co 0,5 s, zasięg 60, długość 40,8 s, POMIŃ do 31,4 s);
- `src/server/HeavensArmory.luau`: ładowanie paska, wybór celu, darmowe użycie i pass, nietykalność (atrybut `God`), KO z kasą jak za atak anime;
- `src/client/HeavensArmory.luau`: pasek z przyciskiem ULT nad paskiem broni, klawisz U, film na jednym zegarze z POMIŃ i trzymaniem sekundy do zrzutów (`workspace` atrybut `UltHold`, tylko w Studio), pole mieczy po powrocie;
- podpięcia: `init.server` (trafienie, KO, start), `init.client` (start, główny HUD gaśnie w czasie filmu), `Progress` (zapis `ultFree`), `Shop` (pass HEAVEN'S ARMORY z ID 0 i ceną zastępczą 199).

Jak działa scena: film gra na kliencie, na placu zbudowanym 2600 studów nad mapą, z kopiami gracza i celu. Prawdziwa postać czeka w miejscu, zakotwiczona i nietykalna, a prawdziwy manekin dostaje KO na mapie po filmie. Dla gracza wygląda to jak przeniesienie na scenę, a nie rusza fizyki ani AI manekinów.

Na razie film to **animatik z Partów**, nie ostateczny film:
- ładowanie przy postaci, start w górę, noc;
- kopuła 80 złotych dysków, deszcz 120 mieczy;
- kolos z zawieszeniem i okręgiem, czarna i biała klatka, plansza HEAVEN'S ARMORY, odjazd.

Etapy 2–3 podmienią to na bake z Blendera i prawdziwe efekty.

Test w Studio przez MCP (mapa ARENA i FACTORY), z prawdziwym wejściem: PLAY, U i klik w POMIŃ.
- Działa:
  - pasek, PRESS U! przy pełnym, start filmu;
  - HUD gry schowany w czasie filmu;
  - POMIŃ skacze do zawieszenia;
  - powrót kamery do pierwszej osoby;
  - KO zaliczone (kasa +10 za każdym razem);
  - darmowe użycie zapisane;
  - pole mieczy na mapie.
- Konsola bez błędów z nowych modułów.
- Niesprawdzone:
  - zapis w DataStore (Studio nie ma dostępu do API);
  - zakup passa (ID 0);
  - telefon i przycisk na ekranie dotykowym;
  - dwóch graczy.
- Uwaga do testów: asystent Studio cofa typ kamery, jeśli wywołanie `execute_luau` trafi na koniec filmu, więc koniec filmu sprawdzać bez wywołań kodu w tym czasie.
- Panel ADMIN, sekcja You: przycisk „Ult ready (HEAVEN'S ARMORY)” (pasek pełny od razu, darmowe użycie wraca). Agor potwierdził: „działa”.

#### Etap 2 zrobiony (2026-12-02): scena i ruch z Blendera

Decyzja Agora: modele sceny **wgrać jako siatki** (a nie EditableMesh, który zmieściłby w filmie najwyżej 4 siatki naraz).
- `assets/finisher/export_game.py` (przez Blender MCP):
  - 29 unikalnych siatek sceny (plac, 3 domy, miecz, średni miecz, portal, obręcz, krąg, 4 części kolosa, brama z 8 szprychami, chmury, krater, 6 kamieni) jako 60 kawałków w `assets/finisher/upload/HeavensArmory.fbx`;
  - kolory z palety `Tex_HA_Palette.png` (siatki w scenie nie mają UV, kolor jest z materiału ściany);
  - materiały z emisją od 1,5 jako osobne kawałki „Neon”;
  - manifest `src/client/HeavensArmoryFilm/Meshes.luau`.
- `assets/finisher/bake_film.py` (przez Blender MCP, 28 s):
  - każda klatka filmu: kamera z FOV, 632 obiekty sceny (miejsce, obrót, skala, widoczność), gracz i manekin jako ruch stawów R15 (Transform stawu) plus położenie LowerTorso;
  - ścieżki uproszczone metodą Douglasa–Peuckera;
  - dane w `src/client/HeavensArmoryFilm/` (Camera, Figures, Actors1–3, moduły do 300 KB).
- Osie: świat Blender→Roblox `(x, z, −y)`; rig w Blenderze patrzy w −Y, lewa ręka na +X.
- `src/client/HeavensArmoryFilm/init.luau` odtwarza zapis, a gdy w ReplicatedStorage nie ma modelu `HeavensArmory`, gra animatik z etapu 1.
- `Fx.luau` nie ustawia FOV w czasie filmu, bo nadpisywał FOV kamery filmu.
- Test w Studio z blokami zamiast siatek: scena się zbudowała (1930 części, obie postacie). Klatka 146 ma ten sam układ co v7: gracz w powietrzu, domy w tle. FOV był nadpisany przez `Fx.luau`, po poprawce sprawdzone (film ustawia swój FOV).
- Agor zaimportował `HeavensArmory.fbx` (60 MeshPartów, nazwy i rozmiary zgodne). Model jest w ReplicatedStorage jako `HeavensArmory`, a drugi, podwójny import usunąłem.

Porównanie z renderem v7 (klatki 146, 230, 455, 600, 800, 950, 1000 i cały film puszczony bez zatrzymywania) znalazło 5 błędów, wszystkie poprawione:
1. **Luźne wierzchołki.** Siatki sceny mają wierzchołki bez ścian (miecz 84, brama 192), które importer Robloxa wyrzuca, więc pudełka kawałków w manifeście były złe. `export_game.py` je teraz usuwa i wszystkie 60 rozmiarów zgadza się z importem.
2. **FOV.** Kamera w Blenderze dopasowuje sensor w pionie (44° w pionie), a bake brał ten kąt za poziomy i dawał 25,6°, więc kadr był 1,8 raza za ciasny. `bake_film.py` liczy FOV według sensor fit (`vertical_fov`).
3. **Stawy awatara.** Nowe awatary mają AnimationConstraint zamiast Motor6D (te same C0, C1, Transform). Odtwarzacz obsługuje oba rodzaje i ustawia `IsKinematic`, bez tego ręce wisiały na fizyce.
4. **Obrót z importu.** 3D Importer obraca siatki o pół obrotu wokół Y (x i z odwrócone). Przy okrągłych portalach tego nie widać, ale domy stały tyłem, a krater był obrócony. Film obraca każdy kawałek z powrotem (`IMPORT_TURN`).
5. **Płaskie siatki.** Roblox nie rysuje tyłu siatek, a tarcze bramy i warstwy portalu są płaskie. Ustawiłem `DoubleSided` 14 płaskim kawałkom zaimportowanego modelu. Da się to zrobić tylko w trybie edycji, w grze ta właściwość nie działa. **Agor musi zapisać miejsce.**

Po poprawkach kadry, postacie, domy (drzwi i okna), krater i kolos zgadzają się z renderem (po obrocie siatek sprawdzone ponownie klatki 600, 800 i 1000; 146, 230 i 950 tylko przed nim). Cały film działa: scena stoi po 0,1 s, film trwa 41 s, potem kamera wraca do gry i jest KO z kasą. Studio w tle ma 15 fps także bez filmu, więc pomiar wydajności zostaje na etap 5.

Różnice na etap 3 (wygląd, nie ruch):
- portale całe żółte od Neonu: brak ciemnych pierścieni i pomarańczowej, przezroczystej poświaty z shadera komiksowego;
- środek bramy ciemny (w renderze świeci światło i shader);
- noc w grze ciemnoszara: plac i chmury bez ciepłego blasku, niebo przed nocą niebieskie zamiast zachodu;
- wstęgi, cięcia, iskry, kurz, karty komiksowe.

#### Uwagi Agora po etapie 2 (2026-12-02)

1. **Usunąć kadr z napisem.** Plansza „HEAVEN'S ARMORY” po uderzeniu kolosa (klatki 967–975) wyleciała z filmu i z zapasowego animatiku. Zrobione w kodzie, film po tej zmianie nie był jeszcze puszczony w Studio.
2. **Neony są za mocne i wyglądają jak flary.** Do zrobienia w etapie 3: portale, okna, klejnoty mieczy i brama mają nie rozlewać się w żółte plamy. Mają mieć kształt i kolor jak w renderze v7 (pomarańczowa obwódka, ciemne pierścienie, biały środek). Kierunek: mniej kawałków z materiałem Neon, ciemniejsze kolory neonu, słabszy Bloom.

Uwagi do testów: trzymanie klatki (`UltHold`) dłużej niż 45,8 s kończy ult na serwerze, więc wraca HUD i FOV 70. Na czas testu trzeba z serwera ustawić `UltActive` z powrotem na true.

#### Etap 3 zrobiony (2026-12-02): wygląd i efekty

Film w grze wygląda jak v7: światło, niebo, wszystkie efekty, karty komiksowe i kadry uderzeń. Sprawdzony w Studio: każda z 1223 klatek na arkuszach obok v7, potem cały film w normalnym tempie od zera. Nagranie wysłane Agorowi, jego ocena jeszcze nie zapisana.

**Gdzie co jest**
- `src/client/HeavensArmoryFilm/`: `Look.luau` (światło, niebo, kadry uderzeń, krzywa neonu), `Fx.luau` (odtwarzacz efektów), `Cards.luau` (karty i cięcia), `init.luau` (scena, postacie, kamera).
- Dane z Blendera: `FxShapes`, `FxTracks1–5`, `FxCards`. Robi je `assets/finisher/bake_fx.py` (Blender MCP, scena `sword_rain.blend`, ok. 31 s).
- Kształty efektów: 166 siatek (od v8 196) w `ReplicatedStorage.HeavensArmoryFx`, import Agora z `assets/finisher/upload/HeavensArmoryFx.fbx`. Po imporcie ustawić w Edit `DoubleSided = true` i `RenderFidelity = Precise`. **Kolory są w wierzchołkach, więc zmiana koloru wstęgi, dymu albo nieba wymaga nowego importu.** Kolory mieczy i trawy są w `Look.luau` i importu nie wymagają (portali też, ale tylko do v7).

**Skąd brały się „flary”**
- Mapa ma własny kontrast, nasycenie, Bloomy, Atmosfery i mgłę. Film je na swój czas wyłącza i oddaje (`Look.enter`, `leave`).
- Obraz filmu to sam `ColorGradingEffect` z `TonemapperPreset = Retro`. Neon ma stromą krzywą: 0,25 → 58, 0,36 → 117, 0,43 → 171, 0,5 → 234, 0,53 → 255 (`Look.neon(r, g, b)`). Poświata zaczyna się powyżej ok. 0,6, więc tylko rdzenie trochę świecą.

**Czego się nauczyłem (przyda się przy każdej cutscence)**
- **`Camera.Focus`:** silnik liczy cienie i lampy wokół tego punktu, nie wokół kamery. Przy kamerze Scriptable trzeba go ustawić samemu. Nowe miejsce dochodzi dopiero po 1–2 s, więc stoi w jednym punkcie przez cały film (od v8: 0, 78, −4). W pionie sięga ok. 65 studów, dlatego brama na 178 studach świeci światłem otoczenia.
- **Siatki się spóźniają:** `PreloadAsync` pobiera plik, ale siatka jest gotowa dopiero, gdy silnik ją pierwszy raz narysuje (do 0,3 s). Film ładuje siatki, gdy pasek ulta minie połowę, a przed startem rysuje każdy kształt raz pod czarnym ekranem (0,8 s). ViewportFrame potrzebuje osobnej rozgrzewki.
- **Sylwetki:** postacie czarne na białej planszy z neonu plus próg czerń–biel w ColorCorrection, bo lampy gasną z opóźnieniem. Negatyw to `Contrast = -2`.
- **Niebo i trawa z Neonu:** pokazują dokładnie ustawiony kolor i nie błyszczą w niskim słońcu.
- **Pogoda mapy** (deszcz, śnieg) leci za kamerą także w filmie, więc film ją chowa.
- **Rojo w Team Create potrafi zdublować skrypty** (`WhichBuild`, `ServerLive`, `ClientLive`, `SharedLive`, nowe moduły). Objaw: menu się nie ładuje, bo klient czeka na złą kopię. Sprawdzić duplikaty i usunąć jedną z pary.
- **Przegląd każdej klatki z gry:** `UltHold` przesuwany o klatkę co klatkę obrazu i `video_capture` w Studio (limit 30 s na nagranie), potem arkusze z ffmpeg.

**Zmienione przy okazji**
- KO celu zawsze idzie na konto gracza, nawet gdy w trakcie filmu dobije go ktoś inny (`d.ultBy`). Taki przypadek trafił się dopiero w teście v8 i zadziałał.
- W filmie kursor jest wolny, żeby dało się kliknąć SKIP. Po filmie kamera wraca tam, gdzie patrzył gracz.

**Świadome różnice od v7**
- Sylwetki manekina są bez gąszczu mieczy, bo w nim nie było go widać.
- Nie ma rozmycia ruchu.
- Brama po otwarciu świeci spokojniej (bez rozlanego blasku), żeby nie wróciły flary.

**Na etap 5 (wydajność):** sama funkcja filmu zajmuje na Macu średnio 4,5 ms na klatkę, najwięcej 10 ms (20.–24. sekunda), na telefonie będzie kilka razy więcej. Najwięcej widocznych naraz: 436 części efektów i 55 tys. trójkątów. `FxTracks` mają ok. 1,3 MB, kropki i gwiazdki to ponad ćwierć próbek. W Studio w tle mierzyło się tylko 15 kl./s, więc płynności na żywo jeszcze nie znam.

**Dalej:** uwagi Agora do etapu 3 (niżej).

#### v8 w grze (2026-12-02): uwagi Agora do etapu 3 i co z nich wyszło

**Uwagi Agora**
1. Miecze uderzają lekko po prawej od manekina, a duży miecz lekko po lewej, a nie w niego, więc wygląda to dziwnie. Małe miecze mają się w niego wbijać (przynajmniej niektóre), a po uderzeniu wielkiego miecza ma odskakiwać już bez nich.
2. W pierwszej scenie za bardzo widać pustkę za domkami.
3. Kręgi wiszą w powietrzu „jak doklejone kółko na niebie”. Przysłał refkę: krąg z cienkich świecących linii i run, przez który widać niebo, białe jądro z długimi promieniami, wstęgi energii obok, fioletowa mgławica i drobinki.
4. Zapytał, co ze światłem.

**Co zmienione (źródło: `sword_rain.py` i nowa biblioteka `assets/vfx/sky_fx.py`)**
- **Ciosy:** lista `BLOWS` mówi, w którą część ciała i skąd leci każdy z 12 mieczy, nigdy od strony kamery. Pięć zostaje w ciele (`SR_StuckHero`, `SR_Stuck01/03/08/11`, funkcja `stand_in`: miecz rusza się z kością), reszta rozbłyskuje na nim (`SR_Burst*`). Miecz, za którym leci kamera, przebija manekina od tyłu. Wszystkie wbite znikają w białej klatce uderzenia kolosa.
- **Kolos** spada na środek placu (`COLOSSUS_AT` = 0), czyli prosto na manekina. Czubek zawisa nad jego głową, kamera jest niżej i patrzy na wprost. Końcowe ujęcia, lądowanie gracza i średnie miecze są przesunięte razem z nim.
- **Portale:** 94 zamiast 140, w trzech wielkościach i na różnych głębokościach. Krąg to same linie i runy, do tego błysk zawsze przodem do kamery i półprzezroczysta szyba pod obręczą. Otwierają się z pionowej kreski światła, od kręgu za plecami gracza na zewnątrz, i rozpalają się, gdy wylatuje z nich miecz. Druty i obręcz kopuły wyleciały.
- **Niebo:** fioletowa mgławica skręcona wokół zenitu wchodzi ze słupem światła i zostaje (przygaszona) aż do ciosu kolosa. Do tego 4 wstęgi i 64 drobinki.
- **Brama** stoi pod wieżą burzowych chmur (`SR_CloudTower*`), która zakrywa kolosa, zanim przejdzie przez bramę.
- **Za domkami:** góry, zalesione wzgórza, zamek, 46 dalekich domów ze światłami, drzewa, krzaki, droga z płotem i 8 nowych domów w drugim rzędzie. Cztery zestawy kolorów (zachód, noc, kopuła, bordo), funkcja `sky_fx.land`.
- **Światło w grze (`Look.luau`):** złoto i fioletowe cienie zamiast szarej nocy, słońce podświetla brzegi chmur przy bramie, fioletowa lampa konturowa za manekinem, lampa na każdy cios (`PULSES`), doświetlona twarz gracza, coraz mocniejsze złoto, gdy kolos zawisa.

**Dla następnej sesji**
- Kształtów efektów jest teraz 196 (Agor zaimportował nowy `HeavensArmoryFx.fbx`). Kolory portali, nieba i krajobrazu też są w wierzchołkach, więc ich zmiana wymaga importu. Cały kształt można przyciemnić bez importu w `Look.tint`.
- Lampa, która szybko jedzie, świeci z opóźnieniem. Lampa ma stać tam, gdzie będzie potrzebna, i zapalać się kilka klatek wcześniej. Przez pierwsze ok. 3 s w nowym miejscu nie działa żadna, więc pierwsze ujęcie świeci samym światłem otoczenia.
- Postacie w czarnych sylwetkach robi `Highlight` (czarny, bez obrysu), bo światło lamp zostaje na nich jeszcze przez kilka klatek.
- `UltHold` trzymany dłużej niż film kończy ult na serwerze: wraca HUD i FOV 70, kadr robi się za szeroki. Długie przeglądy dzielić na odcinki po ok. 27 s i odpalać ult od nowa.
- `Meshes.luau` i `HeavensArmory.fbx` są przepisane bez starych portali. Zaimportowany model sceny (60 części) nadal pasuje, stare kawałki portali są w nim nieużywane.

**Sprawdzone:** każda klatka filmu na arkuszach z gry, potem po ostatnich poprawkach światła cały film w normalnym tempie od zera (15 kl./s, czyli co druga klatka), bez błędów. Mapa, HUD, kamera, KO i kasa wracają. W jednym przebiegu cel zginął w trakcie filmu, a KO poszło na konto gracza, czyli `ultBy` działa.

**Niesprawdzone:** telefon, płynność na żywo i koszt klatki po tych zmianach (etap 5). Podgląd `sword_rain_preview.mp4` to nadal v7.

**Dalej:** ocena v8 przez Agora, potem etap 4 (dźwięk).

#### Etap 4 zrobiony (2026-12-02): muzyka i dźwięk

Wszystko jest w `src/client/HeavensArmoryFilm/Score.luau`: tabela `CLIPS` (id, sekunda uderzenia w klipie, szczyt w dB) i tabela `CUES` (klatka filmu, klip, głośność, dodatki). Żeby coś zmienić, wystarczy linia w tabeli. Dźwięk liczy się z sekundy filmu, tak jak obraz, więc SKIP, późno wczytany klip i `UltHold` same wychodzą dobrze.

**Muzyka:** jeden utwór, „Battle Divine” (biblioteka APM w Creator Store, orkiestra z chórem, 75 uderzeń na minutę), w trzech kawałkach. Jego akcenty bez zmiany tempa trafiają w film:

| Film | Utwór od | Co się zgadza |
|---|---|---|
| 0,0–22,7 s | 22,5 s | wejście = wystrzał w górę (2,3 s), cisza i drop = opuszczenie ręki (15,1 s) |
| 24,4–31,4 s | 81,4 s | narasta z wirem, pełna od otwarcia bramy |
| 32,2 s do końca | 97,6 s | finał utworu na wbicie kolosa, wybrzmiewa do końca |

**Cięcia do ciszy** (`CUTS`): na klatce 681 (ostatni cios deszczu) i 943 (kolos zawisa) urywa się wszystko, co grało. Dzięki temu cios i wbicie wychodzą z ciszy. SKIP też ląduje na 943.

**Efekty:** ok. 150 uderzeń na klatkach filmu, każdy z 12 ciosów ma ostrze, stal i głuche uderzenie w ciało. Miecze wbijające się w plac grają w 3D tam, gdzie wbijają się naprawdę (moduł czyta to z wypieku; najbliższy kamerze na każde 8 klatek). Klipy to biblioteki Pro Sound Effects, APM i Roblox oraz nasze `Sfx`, bez dźwięków z anime i gier.

**Miks:** dwie grupy w SoundService. `FilmEffects` ma limiter, `FilmMusic` ścisza się sama pod efektami. Słuchają suwaków i wyłącznika muzyki z ustawień. Na czas filmu muzyka i odgłosy gry cichną (`Music.film`) i wracają po nim.

**Czego się nauczyłem:**
- Nagranie ze Studia (`video_capture`) **ma ścieżkę audio**, więc miks da się zmierzyć: głośność co 50 ms, cisze, narost przy każdym ciosie. (Notatka w `docs/audyt-pierwsze-5-minut.md`, że nagrania nie mają dźwięku, jest nieaktualna.)
- Pojedynczy klip mierzy `AudioPlayer` → `Wire` → `AudioAnalyzer` w trybie Edit. Potrzebna jest sekunda uderzenia, bo klipy mają od 0 do 5 s rozbiegu.
- Klip spóźniony o klatkę trzeba puścić **od początku**, a nie przewijać o spóźnienie. Atak ciosu to pierwsze 10 ms i przewinięcie go ucina. Za pierwszym razem połowa kroków i część ciosów znikała losowo.
- Równanie klipów do wspólnego szczytu nie równa ich głośności: gongi, braamy i grzmoty są dużo głośniejsze od ciosów o tym samym szczycie. Pierwszy miks był płaski (wszystko tak samo głośno). Pomogło ściszenie tła o 3–10 dB i skrócenie ogonów.

**Sprawdzone:** w osobnej kopii gry, bez Rojo i bez wspólnego miejsca (kolega tam pracował). Dwa pełne przebiegi po ostatniej poprawce, SKIP, `UltHold`, wyłączona muzyka, powrót dźwięków gry. Zmierzone: -16,5 LUFS, ciosy w deszczu z odstępem wychodzą 4–8 dB nad tło, te najgęstsze (co 0,2 s) tylko 0–3 dB, wbicie kolosa najgłośniejsze w filmie po 0,1 s ciszy.

**Niesprawdzone:** słuchem (ja widzę tylko wykresy, ocenia Agor), telefon, pamięć i koszt ponad 200 obiektów Sound (etap 5).

**Uwaga, wersja publiczna:** kolega ustawił publiczne wydanie na **2026-12-04 16:00**. W `live/` jest ult v8 **bez dźwięku**. Dźwięk trafi do graczy dopiero po `tools/promote.py`, a to tylko na wyraźną prośbę.

**Ocena Agora (2026-12-02): „Zajebiście”**, z jedną uwagą: miecze wbijające się w podłogę brzmią jak wykałaczki i są trochę za głośne. Poprawione tego samego dnia:
- **Przyczyna:** to były nagrania strzał wbijających się w drewno. Cztery z sześciu oddawały 90% energii w 8–19 ms, czyli były tyknięciami, i padały co 0,1 s. Dwa były o 5–7 dB głośniejsze, niż miały być, bo `AudioAnalyzer` próbkowany co klatkę nie łapie szczytu krótszego od klatki.
- **Teraz:** każde wbicie ma dwie warstwy, głuche łupnięcie o ziemię (`ThudA–C`) i zwolnione pęknięcie betonu pod siekierą (`StoneA–D`). Obie są krótkie, najwyżej jedno wbicie na 8 klatek (30 zamiast 69). W głównym deszczu ta warstwa jest o ok. 2,5 dB cichsza, a jej szczyty w całym filmie niższe o kilka dB.
- **Pierwsza próba** (samo pęknięcie, 0,4 s, co 6 klatek) zlewała się w jeden chrobot. Ciężar słychać dopiero, gdy każde uderzenie ma mocny początek i ciszę po sobie.
- **Krótkie klipy mierzyć z nagrania** (`video_capture`, potem WAV i widmo), nie samym `AudioAnalyzer`.

**Agor na nowe wbicia: „Dźwięki OK”.** Dźwięku już nie ruszać.

#### Nowa aura gracza (2026-12-03)

Agor po dźwięku: „jedyne co odstaje teraz jakością, to ta aura”. Przysłał kadr z anime i dodał, że chodzi o **styl, nie o kolor**. W trakcie pracy kazał usunąć świecące oczy, bo każdy gracz ma inny awatar i nie będą pasować. Rozbiór kadru i przepis: [[Aura w stylu anime - rozbiór i przepis]].

- **Wyleciało:** złote sierpy, szare smugi, kropki i żółta kula na brzuchu. To 222 efekty z wypieku (`FxTracks1–3`), wycięte skryptem. `bake_fx.py` pomija je od teraz (`OWN_AURA`). W podglądzie z Blendera (`sword_rain.py`) stara aura dalej jest.
- **Weszło:** `src/client/HeavensArmoryFilm/Aura.luau`, robione od razu w grze. Obrazki maluje `assets/finisher/aura_images.py` do `assets/finisher/upload/aura/` (8 plików: 4 arkusze tuszu, mgła, smugi, tło, poświata).
- **Światło** w zbliżeniu ciemnieje razem z tłem (`Look.luau`, wpis `at = 127`), a na klatce 150 wraca zmierzch.
- **Przebieg:** klatka 116 zapala się kontur, 117–126 dym zasłania niebo, 142–146 narasta do cięcia, 150 wybuch razem z pierścieniem, potem płomień z daleka aż do wskazania ręką (455), gaśnie na 493.

**Ocena Agora (2026-12-03): „zajebiście ci wyszła ta aura”.** Obrazki są wgrane na Roblox (za jego zgodą, na konto pingwin233, tak jak inne obrazki gry), a ID wpisane do `Aura.IMAGES`:

| Obrazek | ID |
|---|---|
| ink0–ink3 | 76059493220494, 106500268676517, 125431802386737, 91775434114935 |
| fog, wisp | 100356449893869, 105805104966580 |
| veil, glow | 135717942194382, 119569121623775 |

**Sprawdzone:** nagranie całego odcinka z aurą w ruchu, klatka po klatce zbliżenie i ujęcia z daleka, sylwetki (aura znika), potem wszystko jeszcze raz z wgranymi obrazkami. **Niesprawdzone:** awatary z dużymi dodatkami (skrzydła i peleryny są pomijane przy poświacie).

#### Etap 5 zrobiony (2026-12-03): wydajność i telefon

**Koszt filmu** (sam skrypt, bez rysowania, na Macu Agora):

| Wersja | Średnio | 99% klatek poniżej | Najgorsza klatka |
|---|---|---|---|
| przed | 0,88 ms | ok. 2 ms | 4–8 ms (klatki 514, 651, 684) |
| pełna teraz | 0,29 ms | 0,96 ms | 2,4 ms |
| lżejsza | 0,21 ms | 0,64 ms | 1,8 ms |

Budowa sceny pod czarnym ekranem spadła z 72 do 28 ms. Na komputerze obraz wygląda tak samo: porównałem starą i nową wersję w 2446 punktach filmu, każdą część osobno, przy wyłączonym odświeżaniu na zmianę (niżej). Zostały różnice wielkości zaokrągleń w 36 klatkach. Po włączeniu odświeżania obejrzałem cały film na nagraniu.

**Co to dało:**
- Z 533 aktorów sceny naraz rusza się najwyżej ok. 90. Reszta jest pomijana, dopóki jej ścieżka stoi (`still()` w `init.luau`).
- Części efektów są klonowane przed filmem, w ciemności, i czekają **rozstawione na siatce** (`berth`). Gdy tysiąc stał w jednym punkcie, wyjęcie jednej kosztowało ok. 10 µs. To były te skoki do 8 ms.
- Wolne części nieba odświeżają się na zmianę (`LAZY`), a na cięciu wszystkie naraz.

**Lżejsza wersja** włącza się, gdy tryb wydajności jest na poziomie 2 lub wyżej w chwili startu filmu (na telefonie „ON”, które gra poleca, to poziom 3). Montaż, karty i dźwięk są te same. Znikają pyłki, co druga iskra i odłamek, co drugi miecz wbity dalej niż 11 studów od środka placu, co drugi kamyk i 40% dymu aury. **Portali jest tyle samo**, inaczej niż w wywiadzie: trzymają kompozycję nieba, więc zamiast je wycinać, rzadziej je odświeżam.

**Telefon, tablet i pad:**
- Duży złoty przycisk ULT przy kciuku. Pokazuje się dopiero przy pełnym pasku i pulsuje razem z nim. Na padzie ult to strzałka w dół, a SKIP to B.
- Film i karty sięgają krawędzi ekranu także przy wcięciu. SKIP stoi poza wcięciem.
- Na ekranach węższych niż 16:9 (tablet) kamera ma szerszy kąt, żeby boki kadru się nie ucinały.

**Błąd znaleziony po drodze:** tryb wydajności kolegi gasił lampy filmu od poziomu 1 i mógł w trakcie przestawić Bloom. Teraz film zgłasza się przez `PerfMode.film(true/false)`, poziom stoi w miejscu, a lampy filmu są nietykalne.

**Sprawdzone:** w osobnej kopii gry. Symulowany iPhone 14 (start przyciskiem, SKIP, powrót interfejsu, kluczowe kadry), iPad 9 (4:3, cztery kadry), iPhone 7 (przyciski i start). Na komputerze całe nagranie klatka po klatce, bez błędów w konsoli.

**Niesprawdzone:** prawdziwy telefon. Symulator pokazuje układ ekranu, ale liczy na Macu, więc płynność i pamięć na słabym telefonie pozostają nieznane. Pada też nie miałem w ręku.

**Do zgłoszenia koledze (nie ruszałem):** na telefonie i tablecie panel zdrowia manekina zasłania AIM, skok i kawałek ULT, gdy manekin jest blisko.

**Dalej:** test na telefonie, ID passa i cena, potem `tools/promote.py` na prośbę Agora. Publiczne wydanie kolegi (2026-12-04 16:00) ma w `live/` ult bez dźwięku, ze starą aurą i bez tych poprawek.

#### Przegląd po etapie 5 (2026-12-03): pole mieczy, klawisze, lampy

Agor poprosił o sprawdzenie, czy coś przy ulcie jeszcze zostało, i po raporcie o poprawki.

- **Pole mieczy na mapie** (`field()` w `src/client/HeavensArmory.luau`) jest z modeli filmu, a nie z desek z etapu 1. Stoi 26 małych mieczy (w lżejszej wersji 13) i do 3 dużych.
  - Każdy miecz szuka podłogi na piętrze celu i sprawdza miejsce nad sobą, więc nic nie przebija pomostów ani sufitów. Pod niskim stropem duże nie stają.
  - W promieniu 4 studów od gracza nie ma żadnego.
  - Pole staje jeszcze pod czarnym ekranem, więc jest na miejscu, gdy wraca mapa.
- **Znikanie po 20 s:** w sześciu grupach. Miecz rozbłyska na złoto, zwęża się do kreski światła i gaśnie. Dwie pułapki po drodze:
  - zmiana materiału na Neon daje czarną klatkę i limonkowy kolor zamiast złota, więc świeci `Highlight`;
  - półprzezroczysty miecz czernieje, bo prześwituje jego obrys, a przy przezroczystości 0,97 `Highlight` w ogóle gaśnie.
- **Klawisze w filmie nic nie robią.** Wcześniej M otwierało menu, przytrzymane R resetowało mapę, a Z włączało zwolnione tempo. Przechwytuje je `ContextActionService` na czas filmu, a puszczenie klawisza trzymanego sprzed filmu przechodzi. SKIP na padzie (B) działa dalej.
- **Lampy w hali po filmie:** silnik liczy światło wokół `Camera.Focus` i po przeskoku potrzebuje ok. 130 klatek, więc hala FACTORY wracała ciemna na kilka sekund. Teraz od cięcia w klatce 1065 (35,5 s) punkt ostrości jest już przy graczu. W ostatnich ujęciach nie widać różnicy, a lampy blisko gracza świecą od razu po filmie. Poniżej ok. 25 kl./s może zabraknąć chwili. **Poprawka z nagrania finalnego:** dalsze części hali dochodzą później. Gdy gracz patrzy w głąb FACTORY, sufit i dalekie ściany były czarne jeszcze 1-6 s, zależnie od widoku. **Naprawione 2026-12-03:** silnik liczy lampy miejsca dopiero, gdy kamera na nie patrzy. W FACTORY czerń z końca filmu trwa więc o 45 klatek dłużej (najwyżej 1,2 s), z kamerą już na miejscu, potem odsłania się w 0,5 s. Przez 8 s jasne `Ambient` zastępuje brakujące lampy i gaśnie do zwykłego. Zostaje tylko ciemny kawałek dachu, który dochodzi przez kilka sekund. Test rób z `PerfMode` na OFF i oknem na wierzchu: tryb AUTO przy wolnym oknie gasi wszystkie lampy hali i wynik nic nie mówi.
- **Nie błąd:** „NO TARGET IN RANGE” przy manekinie z samouczka. Ult celowo go pomija.

**Sprawdzone:** w osobnej kopii gry, na ARENIE i w FACTORY, na nagraniach klatka po klatce. Wszystkie obrazki aury mają w Roblox stan Completed. **Niesprawdzone:** prawdziwy telefon i pad.

#### Wydanie dla graczy (2026-12-03)

- Nowy ult jest w `live/` (premiera 2026-12-04, 16:00), bez niewydanych rzeczy z builda dev (Times Square, jetpack).
- **Zasada (decyzja Agora):** pierwsze użycie darmowe, każde następne tylko z passem HEAVEN'S ARMORY. To osobny pass na ten jeden ult, 149 Robux; pakiet na wszystkie ulty dopiero, gdy będą 2-3. Bez ID passa (`Shop.PASSES`) po darmowym użyciu ult jest zamknięty.
- Pass założony 2026-12-03: ID **2108760108**, 149 Robux, w sprzedaży; wpisany w `src/` i `live/`. Ikona: `assets/finisher/upload/heavens_armory_pass_icon.png`.

#### Nowy wygląd paska ULT (2026-12-04, build dev)

Pasek (na telefonie sam przycisk ULT) i SKIP są w spokojnym komiksowym stylu gry, wspólnym z atakami SIGNATURE (`src/client/ComicBar.luau`). Opis i zrzuty: [[Mini finisher - rękawice bokserskie - analiza referencji#Wygląd pasków (2026-12-04)]]. Gracze zobaczą go dopiero po wydaniu (`promote.py`).

## Otwarte pytania (do Agora)

- Test na prawdziwym telefonie i prawdziwy zakup na koncie, które nie ma jeszcze passa.

## Powiązane

- [[Anime - spis]]
- [[Referencje anime - analiza 5 TikTokow]]
- [[VFX - jak robic efekty zeby pasowaly]]
- Grow an Egg (inny vault): „Animacja wyklucia zacmienie - reka boga”, „Animacja wyklucia rakieta na Jowisza”, „Animacja wyklucia z noobem - referencja”.
