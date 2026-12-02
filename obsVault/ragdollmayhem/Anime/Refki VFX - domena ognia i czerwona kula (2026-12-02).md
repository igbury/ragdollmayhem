---
title: "Refki VFX - domena ognia i czerwona kula (2026-12-02)"
aliases:
  - Domena ognia
  - Czerwona kula i czarna dziura
type: analiza
project: Ragdoll Mayhem
created: 2026-12-02
status: obejrzane klatka po klatce (A 301 klatek efektu, B 261), wnioski spisane; wszystkie 9 propozycji wdrożone w v7 finishera (2026-12-02), funkcje w `assets/vfx/anime_fx.py`
tags:
  - vfx
  - roblox
  - anime
  - finisher
  - impact-frame
---

# Refki VFX: domena ognia i czerwona kula (2026-12-02)

> [!important] Polecenie Agora (2026-12-02, po wysłaniu v6)
> „Przeanalizuj teraz te refki i naucz się z nich jeszcze więcej.”
> Trzy pliki, w tym dwa identyczne (ta sama suma MD5), więc są **dwie refki**: A (ogień) i B (czerwona kula). To ten sam styl co [[VFX w stylu battlegrounds - refka Haymaker (2026-12-02)]], ale pokazują rzeczy, których Haymaker nie ma: **ładowanie mocy, przejścia przez efekt, karty z gwiazdami, implozję z pustą klatką, długi skutek**.

> [!summary] Co nowego, w 10 zdaniach
> 1. **Ładowanie przed wyzwoleniem (A, 2,8 s):** dym i wiatr są **wciągane do środka** spiralą, wokół postaci smagają cienkie, świecące smugi, rdzeń na piersi rośnie i jaśnieje, a na koniec nad głową błyska gwiazdka (2 klatki).
> 2. **Przejęcie świata (A):** czarna półkula („domena”) nagle zamyka miejsce akcji. W środku ziemia robi się lawą, a po ziemi kręcą się czerwone pierścienie.
> 3. **Zapowiedź przez rysowanie (B):** cienki laser z punktu w powietrzu dotyka ziemi i jego koniec **rysuje okrąg** pola rażenia (0,8 s), zanim cokolwiek wybuchnie.
> 4. **Cięcie przez efekt, nie zwykłe cięcie (A):** między ujęciami jest 11 klatek kart z **ukośnymi smugami** w kierunku ruchu, potem kamera „wpada” w ogień (cały kadr to faktura płomienia), potem ukośne cięcie płomieniem na czarnym tle odsłania nowe ujęcie. Każda zmiana kamery ma powód widoczny w obrazie.
> 5. **Karty z czterokątnymi gwiazdami (A, 9 klatek):** biel z wielkimi czarnymi gwiazdami, czerń z białą gwiazdą, biel z czerwonymi. Na końcu serii kart zostają coraz drobniejsze okruchy, więc seria **gaśnie**, a nie urywa się.
> 6. **Kolor-akcent w gorącej palecie:** ogień jest czerwono-pomarańczowo-żółto-biały, ale w środku wiru są **pasy różu i magenty** oraz **czarne wstęgi**. W B w czerwieni są fioletowe iskry.
> 7. **Płaski cel-shading:** płomienie i wstęgi mają 2–3 płaskie tony bez gradientu, z poszarpanymi końcami. Biały rdzeń, potem żółty, pomarańcz, czerwień.
> 8. **Czysta czerń jako kształt:** idealnie czarne koło (czarna dziura) i **czarny, kolczasty wybuch** z kolorowymi cięciami (3 klatki, w kolorze, nie karta). Czerń obok gorącej magenty czyta się najmocniej.
> 9. **Implozja, pusta klatka, wybuch (B):** czarna dziura zapada się w punkt w 4 klatkach, przez 3 klatki **nie ma nic**, potem 1 klatka ciemnego kształtu z białym cięciem, 1 klatka kolczastej gwiazdy i dopiero kula eksplozji.
> 10. **Długi, cichy skutek (A, 2,6 s + 1 s pustki):** słup ognia w półprzezroczystej kopule powoli **cienieje do cienkiej linii**, kamienie unoszą się i opadają, kopuła znika, a na końcu przez sekundę jest sam krajobraz.

## Materiał

Dwa filmiki od Agora (TikTok, pokazy VFX do Robloxa od tego samego twórcy), 1024×576, 30 kl./s. **Obejrzane wszystkie klatki** (arkusze numerowane, potem powiększone wycinki każdej klatki efektu i pełne klatki w kluczowych momentach). Pliki i klatki leżą tylko w folderze roboczym sesji, nie w repo. Bierzemy budowę i rytm, nie projekty, logo ani nazwy autora.

- **A**: 14,07 s, 421 klatek. Efekt 0–10,0 s, dalej plansza TikToka. Dźwięk to cicha muzyka (bez wyraźnych uderzeń), więc rytm dźwięku nic tu nie mówi.
- **B**: 12,7 s, 381 klatek. Efekt 0–8,67 s, dalej plansza. Dźwięk głośny przez cały efekt, z wyraźnymi uderzeniami na każdym takcie obrazu (tabela niżej).

## Refka A: domena ognia, klatka po klatce

| Klatki (s) | Co widać | Jak to jest zbudowane |
|---|---|---|
| 0–6 (0–0,20) | dwie grube, świecące, pomarańczowe smugi jak bicze okręcają się wokół postaci | wygięte wstęgi z jasnym rdzeniem, gasną od ogona |
| 7–66 (0,23–2,20) | cienkie smugi krążą coraz bliżej, **szary, przezroczysty wir dymu wciągany do środka**, iskry przy ziemi, pomarańczowy rdzeń na piersi rośnie | ładowanie: ruch dośrodkowy, rdzeń jako świecąca kula przyklejona do postaci |
| 60–83 (2,00–2,77) | kamera powoli najeżdża | najazd w trakcie ładowania buduje napięcie |
| 68–78 (2,27–2,60) | mała czerwona kropka nad głową | zapowiedź punktu, z którego coś wyjdzie |
| 79–81 (2,63–2,70) | **biała czterokątna gwiazdka-błysk** i czerwona „szczelina oka” nad głową | 2–3 klatki, ostatni sygnał przed wybuchem |
| 82–83 (2,73–2,77) | mały płomień strzela w górę z rdzenia | pierwszy ruch wyzwolenia |
| 84 (2,80) | cięcie na szerzej: **czarna półkula** zamknęła postać, czerwony pierścień na ziemi, lawa w środku | „domena”: nieprzezroczysta czarna kopuła z jasnym brzegiem przy ziemi |
| 85–89 (2,83–2,97) | wnętrze kopuły: ziemia czerwona jak lawa, **wielka biała gwiazda z promieniami** w środku, różowy sierp | gwiazda to płaski billboard z promieniami, 4–5 klatek |
| 90–115 (3,00–3,83) | **pole płaskich płomieni** wybucha po całej ziemi w kopule, czerwone pierścienie kręcą się po ziemi, szare kolce skał, białe błyskawiczki, kamera nisko i blisko | płomienie jako cel-shaded karty (biel, żółć, pomarańcz, czerwień, bez konturu), pierścienie jako płaskie łuki na ziemi |
| 116 (3,87) | kremowa biel na cały kadr | karta 1 |
| 117 (3,90) | ukośne smugi pomarańczu i bieli | karta z liniami ruchu |
| 118 (3,93) | biel z delikatnymi smugami | |
| 119–120 (3,97–4,00) | **czerń z kremowymi, ukośnymi pasmami ognia** | ukośny „wipe”, 2 klatki |
| 121–122 (4,03–4,07) | różowo-biała i żółto-biała karta ze smugami | |
| 123 (4,10) | czerń z białym ukośnym cięciem | |
| 124 (4,13) | czerwień z **sylwetką płomienia wypełnioną rastrem z kropek** | karta-grafika |
| 125–126 (4,17–4,20) | **jednolity karmazyn** na cały kadr, 2 klatki | czysty kolor jako pauza między taktami |
| 127–139 (4,23–4,63) | **kamera w środku ognia:** cały kadr to czerwono-pomarańczowa faktura z ukośnymi liniami przepływu, płaski żółty kształt płomienia | ogień jako tło całego kadru, przewijana tekstura |
| 140–146 (4,67–4,87) | **ściana ognia** wypełnia kadr: kremowa góra, pomarańcz, czerwony dół, ciemne krawędzie jak tunel | wielki kształt z płaskimi tonami |
| 147–150 (4,90–5,00) | ukośne cięcie pomarańczowym płomieniem na czarnym tle | „wipe” do nowego ujęcia |
| 151–159 (5,03–5,30) | szersze ujęcie przez szarą, półprzezroczystą zasłonę dymu, płaska masa ognia w dwóch pomarańczach rośnie | dwa tony pomarańczu, cieniowanie płaskimi plamami |
| 160–179 (5,33–5,97) | **wir ognia**: ogromna, obracająca się masa szerokich, płaskich wstęg w pomarańczu, jasnym pomarańczu, **różu/magencie i czerni**, poszarpane końce, słupy ognia z ziemi, czerwony pierścień | szerokie wstęgi wokół osi, każda w jednym płaskim tonie |
| 180–181 (6,00–6,03) | magenta z przodu wiru dominuje przez 2 klatki | kolor-akcent jako „mignięcie” |
| 182–183 (6,07–6,10) | pomarańczowy wybuch wewnątrz wiru | |
| 184–185 (6,13–6,17) | **biel z wielkimi czarnymi, postrzępionymi gwiazdami czterokątnymi** i pomarańczowymi resztkami | karta: gwiazdy jako główny motyw |
| 186 (6,20) | czerń z białą gwiazdą (negatyw) | |
| 187–189 (6,23–6,30) | biel z czerwono-czarnymi gwiazdami i pomarańczowymi płatami | 3 klatki |
| 190 (6,33) | czerń z kremowymi okruchami i białą gwiazdą | |
| 191–192 (6,37–6,40) | biel z **drobnymi czarnymi okruchami** i małą gwiazdką | seria gaśnie: coraz mniej kształtów |
| 193–207 (6,43–6,90) | szeroko: czerwony **słup ognia** wychodzi ze środka, ciemne skały i kolce, wir ciemnego dymu | |
| 208–231 (6,93–7,70) | półprzezroczysta **fioletowa kopuła** wokół, czerwony pierścień na ziemi rośnie, promienie, fioletowe gwiazdki | kopuła teraz przezroczysta (fresnel), słup w środku |
| 232–251 (7,73–8,37) | słup pulsuje, kamienie unoszą się, iskry | |
| 252–257 (8,40–8,57) | słup **cienieje do cienkiej, jasnej linii** | koniec jako zwężanie, nie wygaszanie |
| 258–270 (8,60–9,00) | wszystko się rozpada, kopuła znika, kamienie i drobne ognie opadają, wraca niebo | |
| 271–300 (9,03–10,00) | **sam krajobraz, nic się nie dzieje** | sekunda ciszy po efekcie |

## Refka B: czerwona kula i czarna dziura, klatka po klatce

| Klatki (s) | Co widać | Jak to jest zbudowane |
|---|---|---|
| 0–9 (0–0,30) | ciemna scena, mała postać i niebieski kryształ | spokój |
| 10–33 (0,33–1,10) | z czerwonego punktu w powietrzu **laser schodzi do ziemi, jego koniec jedzie po ziemi i rysuje elipsę**, na końcu iskry | zapowiedź pola rażenia: punkt, linia, ślad na ziemi |
| 34–47 (1,13–1,57) | z ziemi wyrasta **czerwona półkula** z białymi i czarnymi plamami w środku, szary dym w górę, cienkie białe pierścienie wiatru wokół; zaokrągla się w kulę z ciemnym środkiem i jasnoczerwonym brzegiem, czerwone romby po bokach | kopuła z burzliwą teksturą, potem kula z fresnelem |
| 48–49 (1,60–1,63) | ciemna kula, poświata | oddech przed taktem |
| 50–55 (1,67–1,83) | **neonowy znak**: grube, czerwone linie z białym rdzeniem i **rombami na końcach** rozkładają się pod kulą (V i pozioma kreska), rosną od środka | geometryczne, „techniczne” linie zamiast run |
| 56 (1,87) | wybuch: duże płaskie czerwone koło za kulą i biały słup-gwiazda w górę | 1 klatka |
| 57–65 (1,90–2,17) | czerwony rozbryzg z łukami pierścieni, podkowa u dołu, kontur kuli z pierścieniem w środku | |
| 66–74 (2,20–2,47) | **kula z magmy**: czarna, z jarzącymi się pomarańczowymi pęknięciami, kolce promieni i szare odłamki dookoła | czarna kula + emisyjne pęknięcia |
| 75–77 (2,50–2,57) | pęknięcia wybuchają bielą | 3 klatki błysku |
| 78–101 (2,60–3,37) | kula odlatuje i maleje do jasnej kropki, potem kropka z pierścieniem wraca i rośnie | pocisk w głąb kadru i z powrotem: zapowiedź przez zbliżanie |
| 102 (3,40) | **pomarańczowo-biała kolczasta gwiazda** (płaskie „słońce” z wieloma ostrymi promieniami) | 1 klatka, billboard |
| 103–111 (3,43–3,70) | białe, komiksowe kłęby szybko różowieją i czerwienieją, **czerwone narożniki celownika** dookoła | wybuch: kłęby cel-shaded, celownik jak HUD |
| 112–125 (3,73–4,17) | czerwony rdzeń z pionowym białym strumieniem, brązowy dym, odłamki | |
| 126–129 (4,20–4,30) | **czarny, kolczasty wybuch** z czerwonymi i żółtymi cięciami | negatyw kształtu, ale w kolorze sceny, 3–4 klatki |
| 130–135 (4,33–4,50) | wybuch zwija się w czarne smugi z różowym, potem prawie nic | |
| 136 (4,53) | czarna kropka z fioletową poświatą | narodziny czarnej dziury |
| 137–138 (4,57–4,60) | **świecący romb („oko”) z czarnym kołem w środku** | romb jak w impact framie Haymakera, tu jako kształt w scenie |
| 139 (4,63) | jedna klatka dużego, brązowego, płaskiego stożka | siatka fali widziana pod złym kątem: wygląda na błąd, **tego nie bierzemy** |
| 140–150 (4,67–5,00) | magenta, róż i biel spłaszczone w kształt oka wokół czarnego koła, brązowe zamiatania po ziemi | płaska energia wokół idealnie czarnego dysku |
| 151–225 (5,03–7,50) | **czarna dziura trwa**: czarny dysk, wokół kotłuje się czerwono-różowa mgławica, co 0,3–1 s cienki czerwono-biały piorun-łuk, brązowe pasy na ziemi | długie trwanie z drobnymi zdarzeniami, żeby nie stało |
| 226–229 (7,53–7,63) | dziura **zapada się w punkt** | 4 klatki implozji |
| 230–232 (7,67–7,73) | **nic** | 3 puste klatki: próżnia przed hukiem |
| 233 (7,77) | ciemny kształt z białym cięciem i czerwonymi zawijasami | 1 klatka |
| 234 (7,80) | **wielka czerwono-biała kolczasta gwiazda** | 1 klatka |
| 235–236 (7,83–7,87) | czerwony wybuch z pierścieniem i czarnymi odłamkami | |
| 237–242 (7,90–8,07) | **czerwona kula z białymi, zawiniętymi kłębami o jasnych brzegach**, pioruny, w środku fioletowa mgławica z gwiazdkami | kłęby cel-shaded z obrysem światła |
| 243–260 (8,10–8,67) | rozpad: czerwone kłęby gasną, zostają tylko jasne sierpy brzegów, fiolet, potem nic | rozpad od środka, brzegi znikają ostatnie |

**Dźwięk w B** (głośność co klatkę, wyraźne wejścia): 0,43 s (laser), 1,27 s (kopuła), 2,00 s (znak i wybuch), 3,40 s (gwiazda), 4,43 s (czarny wybuch), 6,17 s (piorun). **Każdy takt obrazu ma swoje uderzenie dźwięku**, a między nimi gra ciągłe tło. Zgadza się to z zasadą z [[Dzwieki - wlasne z ElevenLabs]]: każdy efekt ma własny dźwięk.

## Rytm (ile trwa każda faza)

| Faza | A | B | Uwagi |
|---|---|---|---|
| zapowiedź / ładowanie | 2,8 s | 0,8 s (rysowanie okręgu) + 0,5 s (kopuła) | zapowiedź jest długa i spokojna, ruch do środka |
| sygnał tuż przed | gwiazdka 2–3 kl. | neonowy znak 6 kl. | ostatni, czysty kształt przed wybuchem |
| wyzwolenie | 1 s pola ognia | 1 kl. + 0,3 s | |
| przejście / karty | 11 kl. kart + 0,7 s w ogniu + 4 kl. cięcia | brak | karty prowadzą do nowego ujęcia |
| szczyt | 1 s wiru | 3 s czarnej dziury | szczyt trwa, ma drobne zdarzenia |
| karty kulminacji | 9 kl., gasnące | implozja 4 kl. + pustka 3 kl. + 2 kl. | |
| skutek | 2,6 s słupa + 1 s pustki | 0,8 s rozpadu | długo i cicho |

## Czego uczą względem Haymakera i naszego v6

| Co | Haymaker | Te refki | Nasze v6 |
|---|---|---|---|
| zapowiedź | linie po ziemi (0,3 s) | **ładowanie z ruchem do środka** (A), **rysowanie okręgu** laserem (B) | linie po ziemi przy mieczu-bohaterze i kolosie, aura tylko na zewnątrz |
| zmiany ujęć | jedno ujęcie, potem drugie z innej strony | **cięcie przez efekt**: karty z ukośnymi smugami, kamera wpada w ogień, ukośny „wipe” | cięcia zwykłe albo na białej klatce; Agor: cięcia „nie zawsze wiadomo z jakiego powodu” |
| karty | 3 kl.: smugi, raster, romb, igła | **gwiazdy czterokątne**, ukośne smugi, czysty kolor, seria gasnąca okruchami | czerń, biel, karta z rastrem i rombem, negatyw, sylwetki |
| paleta | biel, kolor, czarny kontur | biel, ciepłe tony, **akcent różu/fioletu**, czarne wstęgi, bez konturu na ogniu | biel, złoto, pomarańcz, czarny brzeg |
| cieniowanie | gradient wstęgi, chrom | **płaskie 2–3 tony**, poszarpane końce | gradient pasami, gładkie brzegi |
| czerń | odłamki, bliźniaki | **czarne koło**, **czarny kolczasty wybuch** w kolorze | odłamki, bliźniaki, czarne kropki |
| przed hukiem | czarna klatka | **implozja i 3 puste klatki** | czarna i biała klatka |
| skutek | bruzda 1,5 s | **słup cienieje do linii**, sekunda pustki | wiry, fale, fontanny, potem cięcie na jelec |

## Przepis pod nasz finisher (złoto): propozycje do v7

Nic z tego nie jest jeszcze wdrożone. To lista do decyzji Agora, w kolejności od największego zysku.

1. **Cięcia przez efekt (odpowiedź na uwagę o cięciach bez powodu).** Każde cięcie między ujęciami w pierwszej połowie (kopuła portali, salwy) robić przez efekt w kierunku ruchu:
   - 2–4 klatki kart z **ukośnymi, złotymi smugami** w stronę lotu mieczy;
   - albo miecz albo smuga przelatuje przez cały kadr i zasłania go na 2–3 klatki (kamera „wpada” w złoto);
   - albo ukośne cięcie złotą smugą na czarnym tle.

   Narzędzie: nowa funkcja `afx.wipe_card(t, kierunek, ton)` (pasy ribbonów przez cały kadr przy kamerze).
2. **Ładowanie przed wyzwoleniem mocy (T→Y, ok. 4,9 s filmu).** W zbliżeniu na gracza:
   - jasne smugi krążą coraz ciaśniej;
   - **złoty pył i szary wiatr są wciągane do środka** (odwrócony `smoke` / `dots` z ruchem do środka);
   - rdzeń na piersi jaśnieje;
   - na końcu **gwiazdka czterokątna** na 2 klatki.

   Dopiero potem karty. Teraz aura tylko wypuszcza sierpy na zewnątrz.
3. **Okrąg rysowany na placu (zapowiedź kolosa).** W czasie spadania złoty punkt na ziemi pod ostrzem **rysuje okrąg** wokół miejsca wbicia (B 0,33–1,10). Z niskiej kamery okrąg czyta się lepiej niż proste linie. Linie mogą zostać jako promienie do środka.
4. **Gwiazdy czterokątne w kartach kulminacji.** Po karcie z rastrem przy wbiciu kolosa zrobić serię jak A 6,13–6,40:
   - biel z czarnymi gwiazdami;
   - czerń z białą gwiazdą;
   - biel ze złotymi gwiazdami;
   - na koniec drobne okruchy (seria gaśnie).

   Gwiazda jako nowy kształt w `afx` (postrzępiona, czterokątna).
5. **Implozja i pusta klatka przed hukiem.** Przed czarną klatką wbicia kolosa:
   - złote linie i pył **zapadają się do punktu** pod czubkiem (4 klatki);
   - potem 2–3 klatki bez efektów;
   - potem czarna, biała, karta.
6. **Akcent koloru.** W złotych wirach przy kolosie 1–2 wstęgi w **głębokiej czerwieni albo fiolecie** oraz kilka **czarnych wstęg** (A ma róż i czerń w ogniu). Złoto zostaje główne. Do decyzji Agora, bo zmienia paletę.
7. **Płaskie tony i poszarpane końce wstęg.** Pasy w materiale energii zostawić, ale z twardymi przejściami (już są stałe), a końce wstęg rwać szumem jak w A (teraz rozpad jest, ale końce są gładkie przed rozpadem).
8. **Długi skutek, który cienieje.** Po wbiciu kolosa zamiast od razu ciąć na jelec:
   - złoty słup światła nad ostrzem **zwęża się do cienkiej linii** przez ok. 1,5 s;
   - pył opada;
   - dopiero potem cięcie.

   Uwaga: wydłuża film o ok. 1 s, chyba że skrócimy coś innego.
9. **Czarny kolczasty wybuch w kolorze (3 klatki)** zamiast jednej z kart przy mocnym trafieniu w deszczu: czarna gwiazda z kolcami i złotymi cięciami, bez zmiany reszty kadru. To nowy kształt kulminacji średniej siły.

Czego **nie** bierzemy:
- brązowego stożka z B 4,63 (wygląda na błąd siatki);
- czarnej domeny zamiast kopuły portali (nasza kopuła to złote portale, zostaje);
- czerwieni jako głównego koloru (Agor wybrał złoto).

## W Roblox

- **Wciąganie do środka:** `ParticleEmitter` z ujemną prędkością albo z atraktorem (`Acceleration` do środka), szare smugi z `LightEmission` 0. Rdzeń to kula `Neon` z rosnącym `Size` i `PointLight`.
- **Rysowany okrąg:** `Beam` z przesuwanym końcem (`Attachment` na torze) albo pierścień z `Texture` i odsłanianiem przez gradient przezroczystości.
- **Cięcia przez efekt:** pełnoekranowe `ImageLabel` w `ScreenGui` (karty ze smugami i gwiazdami, flipbook), sterowane z kamery cutscenki.
- **Implozja i pusta klatka:** `TweenService` skaluje efekty do zera w 4 klatkach, potem 2–3 klatki bez niczego (efekty schowane), dopiero potem karta.
- **Słup, który cienieje:** `Beam` albo cylinder `Neon` z `Size` X/Z zwężanym tweenem do 0.

## Powiązane

- [[VFX w stylu battlegrounds - refka Haymaker (2026-12-02)]]: pierwsza refka tego stylu.
- [[Finisher - deszcz mieczy - analiza referencji]]: gdzie te efekty mogą iść (v7).
- [[VFX w Blenderze - styl komiksowy (do opracowania)]]: biblioteka `anime_fx.py`.
- [[Impact frame'y w anime - kiedy i po co]] i [[Referencje VFX Roblox - 3 TikToki (2026-12-01)]]: karty i ich rytm.
