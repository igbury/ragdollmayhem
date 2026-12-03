---
tags: [anime, vfx, aura]
---
# Aura w stylu anime: rozbiór i przepis

Kadr od Agora z 2026-12-03 (postać od piersi w górę, niebieska aura). Jego słowa: „nie chodzi mi o kolor, tylko o styl … jeśli mówię aura, to właśnie mam coś takiego na myśli”. **To jest wzór każdej aury w grze.** Pierwsze użycie: ult HEAVEN'S ARMORY, [[Finisher - deszcz mieczy - analiza referencji]].

**Ocena Agora: „zajebiście ci wyszła ta aura”** (2026-12-03). Moduł i obrazki z ID: `src/client/HeavensArmoryFilm/Aura.luau`. Następną aurę robić tak samo, ze zmienionym kolorem.

## Z czego jest zrobiona

1. **Cienka, jasna linia dokładnie na obrysie postaci.** Najjaśniejsze miejsce w kadrze.
2. **Poświata tylko przy linii:** prawie biała, potem nasycony kolor, potem szybko ciemno. Reszta kadru jest ciemna.
3. **Postać sama w cieniu**, kolory ubrania przygaszone.
4. **Tło zastąpione ciemnym, rozmytym dymem** w pionowych smugach. Świat znika.
5. **Czarny tusz:** cienkie, krzywe grzbiety i łaty, które rozsypują się w drobne kropki. Z jednej strony palą się jasnym brzegiem.
6. **Cienkie smugi dymu**, ledwo widoczne.
7. Świecące oczy. **U nas ich nie ma**: każdy gracz ma inny awatar, twarzy nie ruszamy (decyzja Agora).

Czego w niej nie ma: sierpów, gwiazdek, kropek, kul, płaskich kolorowych kształtów z twardą krawędzią.

## Jak to zrobić w Robloxie

- **Obrazki, nie siatki.** Mgły, poświaty i rozsypki nie da się zrobić siatką z Neonu, bo ma twardą krawędź i jeden kolor. Dlatego tej aury nie ma sensu wypiekać z Blendera. Blender przyda się, gdy dym będzie za statyczny (symulacja jako klatki obrazka).
- **Linia:** `Highlight` (wypełnienie ciemne, przezroczystość 0,5–0,7, obrys jasny). Uwaga: wypełnienie kładzie się też na obrazkach stojących przed postacią.
- **Jedno płótno za plecami:** `BillboardGui` na torsie, `StudsOffset` z = -1,6, a na nim wszystko jako `ImageLabel`. Miejsca liczone w układzie kamery i rzutowane na to płótno.
- **Poświata:** trzy obrazki na każdą część ciała (i na włosy): szeroki ciemny, średni w kolorze, mały prawie biały. Kształt to prostokąt z mocno zaokrąglonymi rogami, pełny do połowy. Rozciąganie w 9 częściach (`Slice`) daje widoczne prostokąty. Szeroka warstwa musi być słaba (0,2), bo na głowie i torsie nakłada się kilka naraz.
- **Mgła i tusz:** drobinki wyliczane z klatki (bez losowania w trakcie), zmiana co 2 klatki, ciemne kłęby **nad** światłem. Tusz mały (1,7–3,2 studa), bo duży wygląda jak robaki.
- **Z daleka** wszystko 1,4 raza większe, wyżej i jaśniejsze, zwężone ku górze jak płomień.
- **Światło sceny przygasa razem z tłem.** Bez tego postać wygląda jak wycięta.

## Co poszło nie tak po drodze

- Tło rozświetlone kolorem na całej szerokości: robi się pomarańczowa zupa. Kontrast „jasna linia, ciemna reszta” to połowa tego stylu.
- Szary, chłodny cień na twarzy przy złotym świetle: wygląda jak trup. Cień w odcieniu aury.
- Zrobienie porównania obok siebie (refka po lewej, gra po prawej) od razu pokazało oba błędy.
- Obrazki trzeba wczytać przed filmem przez `ImageLabel` podany do `PreloadAsync`. Samo ID jako tekst zwraca błąd nawet dla dobrych obrazków.
