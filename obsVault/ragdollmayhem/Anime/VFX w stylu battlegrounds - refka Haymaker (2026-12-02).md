---
title: "VFX w stylu battlegrounds - refka Haymaker (2026-12-02)"
aliases:
  - Refka Haymaker
  - Styl efektów battlegrounds
type: analiza
project: Ragdoll Mayhem
created: 2026-12-02
status: obejrzana klatka po klatce (511 klatek), przepis wdrożony w finisherze v6 (assets/vfx/anime_fx.py), czeka na ocenę Agora
tags:
  - vfx
  - roblox
  - anime
  - finisher
---

# VFX w stylu battlegrounds: refka „Haymaker” (2026-12-02)

> [!important] Polecenie Agora (2026-12-02, po podglądzie v5)
> „To, co wysłałem, kiedy mówiłem o efektach VFX, to chodziło mi **dokładnie** o coś takiego. Musisz to odwzorować (...) dokładnie tak. O taki styl efektów.”
> Decyzje z pytań: **kolor złoty** w budowie refki (biały rdzeń, złoto i pomarańcz, czarne odłamki i kontury, poświata) i ten styl **wszędzie**: aura, wyloty z portali, wbicia mieczy, fala z bramy, wbicie kolosa.

> [!summary] Styl w 8 zdaniach
> 1. **Trzy tony na każdym kształcie:** biały, rozżarzony rdzeń, nasycony kolor na brzegach i cienki **czarny kontur**. Do tego mocna **poświata (bloom)** na bieli.
> 2. **Czerń jako akcent:** czarne, ostre odłamki wyrzucane w górę, czarne kleksy i kropki, ciemne „bliźniaki” jasnych łuków.
> 3. Kształty są **półprzezroczyste i nakładają się warstwami**: dużo cienkich wstęg zamiast jednej bryły.
> 4. **Ruch: szybki start, długie rozpadanie.** Błysk trwa 1–3 klatki, kształty żyją 0,3–1 s, a znikają przez rozpad na strzępy, dym i kropki, nie przez zwykłe wygaszenie.
> 5. **Linie energii na ziemi** prowadzą do uderzenia, potem bieleją, a na końcu zostają ciemną bruzdą.
> 6. **Impact frame na 2–3 klatki:** poziome smugi, rastry z dużych kropek w perspektywie, świecący pusty romb, cienka igła światła w górę, czarne kolce dookoła.
> 7. **Wielka „płynna” fala** po impact frame: kształt jak rozbryzg wody, cieniowany jak chrom (biel, ciemne plamy, ostre błyski, czarne krawędzie).
> 8. **Rząd fontann (łuków) z ciemnymi bliźniakami**, które rozpadają się na czarne, poszarpane strzępy, a pod spodem płaski, szary, komiksowy dym.

## Materiał

Filmik od Agora (TikTok, pokaz VFX do Robloxa zrobiony w Roblox Studio, After Effects i Blenderze), 576×1024, 30 kl./s, 511 klatek. Efekt jest w kadrze 0–13 s (dwa ujęcia tego samego ciosu), dalej jest tylko outro. **Obejrzane wszystkie klatki.** Plik leży tylko w folderze roboczym sesji, nie w repo. Bierzemy budowę i rytm efektów, nie projekty, logo ani nazwy autora.

## Klatka po klatce

Ujęcie 1 (z boku, kamera stoi):

| Klatki (s) | Co widać | Jak to jest zbudowane |
|---|---|---|
| 0–14 (0–0,47) | spokój: niebo z promieniami słońca, płaska woda, mała postać | tło anime, płaskie chmury |
| 15–23 (0,50–0,77) | **dwie równoległe linie energii** pełzną po ziemi w stronę postaci, fioletowe z ciemnym konturem | wstęgi na ziemi z przewijaną teksturą, rosnące od końca |
| 24–28 (0,80–0,93) | trafienie: wiązka wąskich, białych wstęg okręca się wokół celu, iskry | kilkanaście cienkich sierpów na różnych osiach |
| 29–47 (0,97–1,57) | **wir wstęg płasko przy ziemi** (biały środek, niebieski brzeg), **czarne odłamki** strzelają w górę i koziołkują, 39–40: przezroczysta **kopuła fali** rośnie przez 2 klatki | spłaszczony wir z sierpów, odłamki jako czarne trójkąty, kopuła jako sfera z jasnym brzegiem (fresnel) |
| 48–73 (1,60–2,43) | wir mieli dalej i powoli słabnie, nowe odłamki, linie na ziemi świecą jaśniej | to samo w pętli, z wolniejszym obrotem |
| 74–76 (2,47–2,53) | **impact frame:** poziome smugi przez cały kadr, rastry z dużych kropek w perspektywie, świecący pusty romb w środku, igła światła w górę, czarne kolce | 3 klatki „na jedynki”, kamera drga |
| 77–81 (2,57–2,70) | **wielka płynna fala** sunie w bok, cieniowana jak chrom; szare, przezroczyste płyty jak lód wyskakują z ziemi | jeden duży kształt z teksturą plam i ostrym konturem; płyty jako wąskie słupy |
| 82–89 (2,73–2,97) | wielki przezroczysty **łuk (pół-pierścień)** z ciemną krawędzią przetacza się nad uderzeniem; płaski szary dym przy ziemi | pół-torus z przewijaną teksturą, dym jako płaskie, szare kłęby z ciemniejszymi plamami |
| 90–103 (3,00–3,43) | **rząd fontann**: jasne łuki energii wyskakują i opadają, każdy ma **ciemnego bliźniaka**, bliźniaki rozpadają się na poszarpane czarne strzępy | łuk = wygięta wstęga; rozpad = próg szumu przesuwany w czasie |
| 104–127 (3,47–4,23) | wszystko rozpada się na niebieskie smugi, czarne kropki, drobne białe gwiazdki; dym rzednie | cząsteczki: kropki, gwiazdki, smużki |
| 128–175 (4,27–5,83) | zostaje **ciemna bruzda** na ziemi z kropkami, powoli gaśnie | jedna ciemna wstęga, wygaszanie ok. 1,5 s |

Ujęcie 2 (7,0–13,0 s, z góry i z tyłu, ten sam cios): potwierdza to samo z innej strony:
- linie na ziemi zbiegają się w uderzeniu i bieleją (8,0 s);
- kopuła błyska dwa razy (8,83 i 9,33 s);
- impact frame 9,47–9,53 s, z drugiej strony widać, że rastry to pasy dużych kropek na płaszczyznach;
- fala i pół-pierścienie wyglądają jak tunel przewijanych wstęg wokół osi ciosu (9,6–10,2 s);
- długa, jasna smuga zostaje na ziemi i ciemnieje do 12,3 s.

## Rytm (ile trwa każda faza)

| Faza | Czas | Uwagi |
|---|---|---|
| zapowiedź (linie na ziemi) | ok. 0,3 s | ruch w stronę uderzenia, jeszcze bez bieli |
| uderzenie i wir | 1,6 s | wir słabnie, odłamki co kilka klatek |
| impact frame | 3 klatki | jedyne „karty” w całym efekcie |
| fala, łuki, fontanny | ok. 1 s | każdy kształt żyje 0,2–0,5 s, następny wchodzi zanim poprzedni zniknie |
| rozpad | ok. 0,8 s | strzępy, kropki, gwiazdki, dym |
| ślad | ok. 1,5 s | ciemna bruzda |

## Przepis pod nasz finisher (złoto)

Paleta: **biel → jasne złoto (255, 220, 120) → pomarańcz (255, 140, 30) → czarny kontur (14, 10, 8)**, poświata na bieli. Czarne odłamki i kleksy bez zmian.

| Element refki | U nas | Gdzie |
|---|---|---|
| wstęgi-sierpy z białym rdzeniem i czarnym konturem | `ribbon`: wygięta, zwężana wstęga, gradient biel → złoto → pomarańcz w poprzek, cienki czarny brzeg, przezroczystość na końcach | wir przy wbiciach, aura, wyloty portali |
| wir przy ziemi | 8–14 sierpów obracających się płasko, zwalniających | każde wbicie miecza, wbicie kolosa (duży) |
| czarne odłamki | czarne trójkąty z małym złotym brzegiem, wylot w górę, koziołkowanie, grawitacja | wbicia, kolos |
| kopuła fali | sfera z jasnym brzegiem (fresnel), 2–3 klatki | mocniejsze wbicia, kolos, fala z bramy |
| impact frame z rastrem i rombem | nowa karta: poziome smugi, pasy dużych kropek, świecący pusty romb, igła światła | wbicie miecza-bohatera, wbicie kolosa |
| płynna fala | duży kształt „chrom” w złocie: biel z ciemnozłotymi plamami i czarnym brzegiem | po impact framie kolosa |
| pół-pierścienie | pół-torusy przetaczające się nad miejscem wbicia | kolos, fala z bramy |
| fontanny z ciemnymi bliźniakami | łuki złotej energii + czarne bliźniaki rozpadające się szumem | kolos |
| płaski szary dym | kłęby w dwóch szarościach, półprzezroczyste | wbicia, kolos |
| rozpad | próg szumu przesuwany w czasie na każdym kształcie, do tego kropki i gwiazdki | wszystkie kształty |
| linie energii na ziemi | dwie, trzy złote linie z czarnym konturem pełzną do celu, bieleją, zostają ciemną bruzdą | lot miecza-bohatera, kolos (od placu do miejsca wbicia) |
| aura | pionowe sierpy wirujące wokół postaci (biel, złoto, czarny brzeg), kropki i gwiazdki w górę, poświata | gracz od zbliżenia do wskazania |

W grze (Roblox) to będzie: siatki z Blendera (sierpy, pół-torusy, fala, kopuła) z teksturami przewijanymi przez `Beam`/`Texture` i zmianą `Transparency`, czarne odłamki i kropki jako `ParticleEmitter` z flipbookiem, poświata przez `Bloom` w `Lighting` i jasne, przezroczyste `Neon`/`Highlight`.

## Powiązane

- [[Refki VFX - domena ognia i czerwona kula (2026-12-02)]]: dwie kolejne refki tego stylu (ładowanie, cięcia przez efekt, gwiazdy, implozja).
- [[Finisher - deszcz mieczy - analiza referencji]]: gdzie te efekty idą.
- [[VFX w Blenderze - styl komiksowy (do opracowania)]]: biblioteka efektów w Blenderze.
- [[Referencje VFX Roblox - 3 TikToki (2026-12-01)]] i [[Impact frame'y w anime - kiedy i po co]].
