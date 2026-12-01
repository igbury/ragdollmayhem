---
title: "VFX - jak robic efekty zeby pasowaly"
aliases:
  - Zasady efektów
  - VFX zasady
type: style-guide
project: Throw Lasso
created: 2026-11-13
source:
  - "5 TikToków z [[Referencje anime - analiza 5 TikTokow]]"
  - "6 darmowych paczek VFX z Creator Store wziętych przez Agora, rozebranych w Studio 2026-11-13 (1535 emiterów, 439 beamów, 200 brył): Euphoric Games „VFX PACK”, synmade „VFX Pack”, „Yona VFX Pack”, „Anime VFX Pack”, „Massive Meshes/VFX Pack”, „Anime Fire Effects”. Tylko do nauki: niczego z nich nie kopiujemy do gry."
tags:
  - vfx
  - efekty
  - zasady
  - throw-lasso
---

# VFX: jak robić efekty, żeby pasowały

> [!summary] Esencja
> Efekt wygląda na doklejony, gdy nie ma **przyczyny** (nic go nie wywołało), **kierunku** (nie idzie za ruchem) ani **motywu** (nie łączy się z resztą animacji). Dobre efekty z referencji i paczek mają wszystkie trzy, a do tego krótkie życie (większość poniżej 0,7 s), 2–4 warstwy o jasnych rolach i ostry początek (błysk) z długim wygaszeniem. Efekty robimy sami ([[Throw Lasso - zasady]]). Ta notatka mówi, jak.

## Co pokazała analiza paczek (liczby)

Rozebrane w Studio 1535 emiterów z sześciu paczek:

| Cecha | Wynik | Co z tego wynika |
|---|---|---|
| Czas życia | 59% ≤ 0,7 s, tylko 4% > 2 s | efekt ma być krótki; długo żyją tylko dym i aury |
| Przezroczystość | 45%: szybko się pojawia, potem gaśnie | ostry start, miękki koniec |
| Rozmiar | najczęściej rośnie i maleje albo rośnie i hamuje (krzywa z wieloma punktami: szybko, potem wolno) | wybuch „wystrzeliwuje” i wyhamowuje, nie rośnie liniowo |
| Kierunek | 33% rozciągniętych wzdłuż ruchu (smugi, iskry) albo płasko do ruchu (fale) | iskry to kreski w kierunku lotu, nie kropki |
| Prędkość i opór | wybuchy: prędkość 150–700, opór 10–25 | strzał i nagłe zatrzymanie, typowe „anime snap” |
| Światło własne | 74% nie reaguje na oświetlenie mapy, większość dodaje światło | **uwaga: na naszej jasnej mapie dodawanie światła wybiela** |
| Warstwy | na jeden punkt zwykle 1–4 emitery, duże efekty rozłożone na kilka punktów | nie wrzucać wszystkiego w jedno miejsce |
| Kolejność | 70% ma ustawioną kolejność rysowania | błysk zawsze z przodu |
| Bryły | 131 z 200 brył z Neonu | u nas bez Neonu: kolor, przezroczystość, czarny obrys |

**Najważniejsze odkrycie: para kolor + czerń.** W najlepszym wybuchu z paczek każdy element jest dwa razy: świecący w kolorze i taki sam czarny pod spodem (odłamki, iskry, dym). Czarna warstwa działa jak tusz w mandze, a na jasnym tle utrzymuje kształt, gdy kolor się wybiela. Sprawdzone na naszym wąwozie: fioletowy wybuch z czarną warstwą czyta się na jasnej trawie.

## Zasady

1. **Każdy efekt ma przyczynę.** Coś go wywołuje w tej klatce: poza (ręka w górze), kontakt (pętla dotyka ziemi), dźwięk (uderzenie) albo cięcie kamery. Efekt bez przyczyny wycinamy.
2. **Efekt idzie za ruchem.** Smugi wzdłuż toru, odłamki w kierunku uderzenia, kurz po ziemi od miejsca kontaktu, fala płasko na powierzchni, w którą coś uderzyło.
3. **Jeden motyw na całą animację.** W v5 różowy pierścień przechodzi od dłoni przez portal i pocisk aż do wybuchu. W v4 aureola, w v2 oko. U nas motyw daje lasso: **pętla (pierścień), lina (smuga), węzeł (punkt błysku)**. Wybuch w kształcie zaciskającej się pętli pasuje bardziej niż ogólny wybuch.
4. **Obwiednia w czasie:** błysk w pierwszych 0,03–0,1 s (biały, mały, z przodu), potem szczyt, potem dłuższe wygaszenie. Rozmiar rośnie szybko i hamuje. Nic nie rośnie liniowo.
5. **2–4 warstwy z rolami na jeden punkt:**
   - rdzeń: jasny, mały, bardzo krótki;
   - ciało: w kolorze, średnie;
   - detale: iskry albo odłamki, szybkie, z oporem;
   - ślad: dym albo kurz, wolny, najdłuższy;
   - do tego najwyżej jedno krótkie światło (≤ 0,3 s, jasność ≤ 4).
6. **Kontrast kształtów:** ostre (kolce, smugi, odłamki, gwiazda) zawsze razem z miękkimi (poświata, dym). Same ostre wyglądają jak wycinanki, a same miękkie jak mgła.
7. **Na jasnej mapie:** światło własne 0,3–0,6 zamiast 1, a przy dużych efektach para kolor + czerń. Nie oceniamy efektu na ciemnym tle, tylko na naszym wąwozie.
8. **Kolor:** jedna rodzina na animację (kolor przewodni, biel, czerń). Specjalny wariant (PERFECT, rzadkie złapanie) ma inny kolor tej samej receptury, a nie nowy efekt.
9. **Siła = skala, nie nowe efekty.** Ta sama receptura w kilku rozmiarach i liczbach (w paczce BasicHit ma wersję zwykłą i dużą). Słaby rzut to mniejszy i krótszy ten sam efekt.
10. **Oszczędność i pauzy.** Najmocniej tylko w szczycie. Między szczytami kadr ma odpocząć. Gdy coś się dzieje, reszta milknie.
11. **Efekt i kamera razem.** Efekt na cały kadr tylko w zbliżeniu. W planie z daleka ten sam efekt pokazuje skalę.

12. **Impact frame ma treść, nie kolor.** Każda klatka pokazuje sylwetkę albo odwróconą scenę z kształtami. Rytm nieregularny (szczegóły: [[Analiza STAR LOOP v2 - porownanie z referencjami]]).
13. **Wybuch duży i z ciągiem dalszym:** 30–60% kadru w szczycie, nowe fale co 0,2–0,5 s przez 1,5–3 s, bez martwych sekund. Na koniec postać w pozie.
14. **Oceniać w pełnym tempie** (nagranie), a nie tylko na zatrzymanych kadrach.

## Receptury pod lasso (z czego składać)

| Moment | Przyczyna | Warstwy (kształt z Blendera + cząsteczki) |
|---|---|---|
| **Ładowanie** | ręka z lassem w górze, kręcenie | pętla świeci obrysem w kolorze; łuki wiatru (`WindArc`) krążą w rytm obrotów; linie zbiegają się do pętli; miękka poświata rośnie; pierścień kurzu przy stopach; aura: krótkie wrzeciona do góry |
| **Wypuszczenie** | ręka puszcza linę | błysk na węźle; półksiężyc (`Crescent` z czarnym obrysem) wzdłuż ruchu ręki; płaska fala (`Ring`) pod stopami; iskry z oporem w kierunku rzutu; kurz po ziemi |
| **Lot** | pętla leci | ślad liny w kolorze z białym środkiem; iskierki w śladzie; linie prędkości tylko w ujęciu za lassem |
| **Trafienie** | pętla dotyka ziemi | błysk; **pierścień, który się zaciska** (zamiast rosnąć); gwiazda (`Burst` + obrys) w chwili zaciśnięcia; korona kolców (`Crown`) chwilę później; odłamki (`Shards`) i iskry, kolor + czerń; kurz; krótkie światło |
| **Złapanie / pokazanie** | lina się napina | szarpnięcie: krótki błysk na węźle, linie od zwierzęcia do gracza, potem spokój i pokazanie |

## Czego unikać (było w pierwszym STAR LOOP)

- Efekty z ramek UI (paski, prostokąty) zamiast kształtów i cząsteczek.
- Gwiazda i koła bez związku z lassem i bez kierunku.
- Samo lasso na pustym tle przy ładowaniu (brak energii wokół źródła).
- Jeden płaski element jako cały wybuch (brak warstw: błysk, ciało, detale, ślad).
- Bury kolor przewodni (Rope brąz) bez podbicia jasności.

## Powiązane

- [[Animacja rzutu - kierunek anime]]
- [[Referencje anime - analiza 5 TikTokow]]
- [[Throw Lasso - zasady]]
