---
title: "Finisher - deszcz mieczy - analiza referencji"
aliases:
  - Deszcz mieczy
  - Finisher z kopułą portali
type: animation-reference
project: Ragdoll Mayhem
created: 2026-12-01
status: podgląd v2 oceniony przez Agora; z jego uwag zrobione kopnięcia kamery na trafieniach, reszta i komiksowe VFX w Blenderze do zrobienia; w grze nic jeszcze nie ma
tags:
  - animacja
  - finisher
  - anime
  - vfx
  - roblox
---

# Finisher: deszcz mieczy z kopuły portali

> [!todo] Stan prac i od czego zacząć (koniec sesji 2026-12-01)
> **Zrobione:**
> - Analiza refki klatka po klatce (tabela niżej) i storyboard v1 (~20 s).
> - Scena budowana kodem w Blenderze: `assets/finisher/sword_rain.py` (zapis: `sword_rain.blend`), podgląd v2: `assets/finisher/sword_rain_preview.mp4`, przejrzany i poprawiony (sekcja „Przegląd podglądu klatka po klatce”).
> - Uwagi Agora do v2 zapisane (sekcja „Uwagi Agora do podglądu v2”). Z punktu 3 zrobiony pierwszy krok: kamera reaguje na każde z 12 trafień w 9,9–12,3 s (szarpnięcie zoomu o 10%, wstrząs, przechył 5°, wygasa w 6 klatek), widok w górę 8,4–9,9 s obraca się o 14°, ulewa ma mocniejszy najazd. Sprawdzone renderem samego fragmentu; **pełny MP4 w repo to jeszcze v2 bez tego**.
>   - **Agor o tym fragmencie (2026-12-01):** „Jest minimalna przesada, ale o to mi chodziło.” Kierunek dobry, siłę lekko zmniejszyć (propozycja: zoom 10% → 7%, wstrząs 0,3 → 0,2 studa, przechył 5° → 3,5°; liczby w `sword_rain.py`, blok „the hits”).
> - Skrypt umie wyrenderować sam fragment: `-- --frames DIR --from 8.4 --to 12.3`.
>
> **Do zrobienia (kolejność):**
> 1. Komiksowe VFX w Blenderze: [[VFX w Blenderze - styl komiksowy (do opracowania)]]. Nic jeszcze nie zrobione, to duże zadanie na początek.
> 2. Ustalić z Agorem nową długość, potem rozciągnąć oś czasu (`MARKS`, `SHOTS`, klucze gracza i manekina, `HITS`, czasy deszczu).
> 3. Przejście ok. 6 s: wolniejszy zjazd z kopuły i biały rozbłysk przed profilem gracza.
> 4. Lekko ściszyć kopnięcia kamery (uwaga Agora wyżej). Reszta ciężaru 8–12 s: hit-stop, przerzuty kamery w rytmie trafień, kurz i odłamki przy wbiciach, mocniejsze reakcje manekina.
> 5. Całość dopracować i zrobić bardziej epicko, potem przejść do gry (bake do Luau, efekty na znacznikach, wyzwalanie na najbliższym manekinie).
>
> **Start następnej sesji:** przeczytać ten blok i sekcję „Uwagi Agora do podglądu v2”, w Blenderze odpalić skrypt (komendy w sekcji „Blender v1”), zacząć od punktu 1.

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

## Otwarte pytania (do Agora)

- Nowa długość całości (v2 ma 20 s i jest za szybki).
- Nazwa ruchu na planszy tytułowej (propozycja robocza: SKY ARSENAL).
- Później: jak ładuje się ult, czy inni gracze to widzą (na razie gra jest jednoosobowa), pomijanie.

## Powiązane

- [[Anime - spis]]
- [[Referencje anime - analiza 5 TikTokow]]
- [[VFX - jak robic efekty zeby pasowaly]]
- Grow an Egg (inny vault): „Animacja wyklucia zacmienie - reka boga”, „Animacja wyklucia rakieta na Jowisza”, „Animacja wyklucia z noobem - referencja”.
