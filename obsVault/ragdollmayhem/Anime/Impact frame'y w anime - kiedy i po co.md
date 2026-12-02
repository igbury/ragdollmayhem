---
title: "Impact frame'y w anime - kiedy i po co"
aliases:
  - Impact frame'y w anime
  - Kiedy dawać impact frame
type: analiza
project: Ragdoll Mayhem
created: 2026-12-01
status: analiza 7 ujęć zrobiona (5155 klatek, każda), zasady spisane, finisher oceniony; plan v4 czeka na Agora
tags:
  - anime
  - vfx
  - impact-frame
  - ciezar-ruchu
  - finisher
---

# Impact frame'y w anime: kiedy, po co i co dają ciężar

> [!todo] Zadanie od Agora (2026-12-01, po podglądzie v3 finishera)
> „To jest już nieźle, jeśli chodzi o Frame Impact, ale nie do końca są one przemyślane, mam wrażenie. Musiałbyś jakoś przestudiować, na przykład jak One Piece używa Frame'ów i inne studia animacyjne do anime głównie, jak oni tego używają, w jakich momentach, żeby miały jakby impact frame odpowiadały jakby akcji na ekranie, a nie po prostu były, żeby były i dodatkowo poza nimi musi być jakiś ciężar tych ruchów i tak dalej.”

> [!summary] Najważniejsze w 10 zdaniach
> 1. **Impact frame stoi w jednej chwili:** zetknięcie dwóch sił albo wyzwolenie mocy (cios rusza, cios trafia, moc się budzi). Nigdy w locie, nigdy w spokoju.
> 2. **Pokazuje tę samą akcję co kadr obok:** ten sam układ, te same sylwetki w pozie zetknięcia, kształt siły (wybuch promienisty z punktu trafienia, linie wzdłuż kierunku ciosu). To ten sam moment „przepalony”, a nie nowa plansza.
> 3. **Wielkość serii = wielkość ciosu.** Drobne trafienie: 1–2 klatki iskier albo jedna podświetlona klatka. Zwykły cios: jedna klatka. Duży cios: 3–6 klatek. Kulminacja (raz na scenę): od 6 do 27 klatek.
> 4. **W 20–55 s walki serie kart są 1–3 razy.** Pojedyncze białe lub czarne klatki mogą być częściej, ale tylko przy wyzwoleniu mocy. Reszta to przygotowanie, lot, skutek, reakcje i cisza.
> 5. **Przed ciosem bezruch:** długie trzymanie kadru (2–5 s), krzyk, ładowanie, ściskanie się energii; tuż przed trafieniem często **jedna czarna klatka** albo **zatrzymanie na pięści przez 17 klatek**.
> 6. **Po ciosie skutek:** kształt wybuchu trzymany 0,5–1 s, potem szeroki plan (fala po ziemi, słup, kopuła daleko), potem twarze świadków i sekundy ciszy.
> 7. **Po kulminacji świat zmienia kolor** (nowa tonacja zamiast powrotu do starej).
> 8. **Długie wyglądy to co innego niż impact frame:** sylwetka złoczyńcy trzymana 4 s, dwa tony bohatera przy szarży, szarość przy szoku, cykl palet przy pochłonięciu. Mają powód w nastroju i trwają sekundy.
> 9. **Ciężar daje ruch, nie karty:** wielkie masy ruszają się wolno i „na dwójki” z długimi trzymaniami, gruz i odkształcenie, ciało trafionego leci, turla się, ląduje, skutek widać z daleka (pęka szyba w oknie budynku obok).
> 10. **Błyski z otoczenia** (pioruny) budują napięcie przed starciem, ale nie zastępują impactu.

## Materiał

Siedem ujęć z [sakugabooru.com](https://www.sakugabooru.com) (480p, 23,976 kl./s), pobranych za zgodą Agora tylko do folderu roboczego (nie są w repo). **Obejrzane wszystkie klatki** na ponumerowanych arkuszach. Klatki identyczne z poprzednią (rysunek trzymany „na dwójki/trójki”) mają jeden kafelek z zakresem, więc widać też rytm rysunków. Numery klatek liczone od 0.

| Ujęcie | Serial, odcinek | Animatorzy (wg Sakugabooru) | Klatki | O czym |
|---|---|---|---|---|
| 188360 | One Piece 1015 (Toei) | Takashi Kojima | 1291 | Luffy kontra Kaido na dachu, przebudzenie haki, starcie, cios |
| 204501 | One Piece 1033 (Toei) | Akihiro Ota | 497 | Luffy leci i wbija pięść w Kaido, starcie haki |
| 216609 | One Piece 1048 (Toei) | Vincent Chansard i inni | 996 | Yamato kontra Kaido, kulminacja odcinka |
| 234966 | One Piece 1072 (Toei) | Akihiro Ota, Shinya Ohira | 806 | Gear 5: aktorstwo, ogień Kaido, cios z daleka |
| 208545 | My Hero Academia S3 #23 (Bones) | Yutaka Nakamura | 650 | Deku kontra Bakugo nocą |
| 252560 | Jujutsu Kaisen S2 #17 (MAPPA) | Hakuyu Go i inni | 543 | walka w walącej się estakadzie |
| 293698 | FLCL #05 (Gainax) | Yoh Yoshinari, Shinji Otsuka | 372 | Haruko na lufie wielkiego działa |

Źródła tekstowe (słabe, ogólne): eseje [Animétudes o stylu Kanady](https://animetudes.com/2021/07/09/the-kanada-style-now/) (impact frame'y prawie znikły na początku lat 90., wróciły z falą sakugi; u Nakamury figuratywne i animowane, u Yoshiyamy kilka nieruchomych, abstrakcyjnych klatek, które „wygaszają” akcję), [80.lv o impact frame'ach w Blenderze](https://80.lv/articles/learn-how-to-add-accents-to-your-animations-with-impact-frames) (kontrast, kierunek, ekspresja) i [re:frame](https://buttondown.com/reframe/archive/the-impact-of-a-frame/) (kontrastowe klatki z sylwetkami, też w grach: kontra w Prince of Persia: The Lost Crown). Żadne nie mówi, **kiedy** ich używać, więc zasady niżej są z klatek.

## Zasady

### 1. Kiedy: trzy powody, nic więcej

| Powód | Przykład (klatki) | Jak wygląda |
|---|---|---|
| **Zetknięcie** (cios trafia, dwie siły się spotykają) | OP1015 138–146 i 451–454; OP1033 238–241; MHA 203–206; OP1048 580–583 | biel → odwrócona sylwetka albo sama kreska → kolor |
| **Wyzwolenie** (cios rusza, moc się budzi, wybuch startuje) | OP1015 94–101 (przebudzenie haki: te same oczy w czerni i bieli, potem w czerwieni); OP1033 207–208; MHA 136, 175, 368, 487–490; OP1072 755 | biały błysk, czasem cały ten sam kadr w B/W |
| **Kulminacja starcia** (raz na scenę) | OP1048 759–785; MHA 291–303; JJK 483–488 | długa seria różnych kart |

Nie ma kart w locie (OP1015 291–391: dwie sekundy smug i ognia, zero kart), w ładowaniu ani w spokoju. Błyski piorunów w OP1048 213, 234, 239–240 są **przed** starciem i grają napięcie, nie trafienie.

### 2. Co pokazuje: tę samą akcję

- Ten sam kadr co ujęcie obok, tylko „przepalony”: OP1015 94–99 to dokładnie te same oczy co 89–93, w szarościach, potem 100–101 w czerwieni.
- Sylwetki obu stron w pozie zetknięcia (OP1015 140–143: dwie czarne kule aur i białe pioruny między nimi; OP1072 755: biała sylwetka w czarnym polu z rozbłyskiem).
- Kształt siły: wybuch promienisty z punktu trafienia (MHA 204–205, 309), linie w kierunku ciosu (MHA 291: zielone linie promieniste od pięści; JJK 242: białe linie przy kopnięciu), gwiazda w miejscu zetknięcia (OP1033 438).
- Sama kreska (szkic) przy najmocniejszym kontakcie: OP1033 238–241 i 477–482, MHA 640.

### 3. Hierarchia: wielkość serii rośnie z ciosem

| Siła | Ile klatek | Przykład |
|---|---|---|
| drobne trafienie, seria strzałów | 1–2 kl. iskier albo jedna klatka podświetlona błyskiem, **w stałym rytmie** | FLCL 139–140 (żółte kreski), FLCL 340/347/354/361/368 (co 7 klatek jedna klatka z twarzą w błysku wystrzału) |
| zwykły cios | 1 klatka | FLCL 141 (czarna z białą sylwetką), JJK 242, OP1033 438 |
| duży cios | 3–6 klatek: biel, odwrócenie albo kreska, przejście w kolor | OP1015 139–146, 451–454; MHA 203–206 |
| kulminacja | 13–27 klatek różnych kart | OP1048 759–785 (27 kl.: twarz Yamato jako kreska, co klatkę inna paleta), MHA 291–303 (13 kl.: biel, czerń, turkus na zmianę), JJK 483–488 (6 kl., jedyne w ujęciu) |

Przez 54 s ujęcia OP1015 karty są w czterech miejscach. W MHA (27 s) są dwie serie (203–206, 291–303) i ok. ośmiu pojedynczych klatek czerni lub bieli, każda przy wyzwoleniu mocy. W JJK (23 s) jest jedna seria. W Gear 5 (34 s) jedna klatka i dwie karty.

### 4. Rytm wokół ciosu

**Przed:**
- Długi bezruch: OP1015 0–88 (oczy Luffy'ego 3,7 s, rysunki na trójki), MHA 0–130 (Bakugo ze skrzyżowanymi rękami, trzymania po 20, 34 i 24 klatki).
- Przygotowanie głosem i ciałem: OP1033 134–191 (krzyk 2,4 s, rysunki po 4 klatki), OP1015 236–273 (wolne cofnięcie ręki 1,5 s).
- Ściskanie energii: OP1048 731–756 (kula światła maleje przez 26 klatek), MHA 449–486 (żar w dłoni rośnie).
- **Jedna czarna klatka tuż przed wyzwoleniem:** MHA 162, 178, 365, 525; OP1048 646 i 757 („mrugnięcie” przed hukiem).
- **Zatrzymanie tuż przed trafieniem:** OP1033 221–237, czarna pięść haki stoi 17 klatek przed księżycem, dopiero potem kontakt.

**Po:**
- Kształt skutku trzymany w kolorze 0,5–1 s: OP1015 147–172 (czerwona gwiazda starcia), OP1033 242–260.
- Szeroki plan skutku: fala-pierścień po ziemi i słup ognia (OP1015 467–507), kopuła wybuchu daleko za wzgórzem (OP1072 768–795).
- Kolor wraca w **nowej tonacji**: OP1033 485–496 (fiolet), OP1072 758 (błękit).
- Reakcje świadków i cisza: OP1015 747–1290 (kilka sekund twarzy i trzymanych kadrów), JJK 498–542 (ostatni rysunek wybuchu trzymany 45 klatek).

### 5. Długie wyglądy z powodem (to nie impact frame'y)

| Wygląd | Powód | Przykład |
|---|---|---|
| czarna sylwetka z białymi zębami i świecącymi oczami, trzymana ~4 s | groza, ciemność złoczyńcy | OP1048 336–436 |
| bohater w dwóch tonach (biel i ciemny fiolet) przez całą szarżę | szarża, moc | OP1048 263–312 |
| twarz przechodzi w szarość i zostaje szara | szok, strach | OP1015 412–431 |
| powolny cykl palet przez ~65 klatek, twarz spokojna | pochłonięcie przez ogień, któremu nic nie robi | OP1072 547–612 |
| tło gaśnie do czerni na czas ładowania | skupienie na mocy | MHA 349–364 |
| zmiana tonacji całej sceny | inny etap walki | OP1048 203 (fiolet), OP1033 485 |

### 6. Ciężar bez kart

- **Wolne wielkie masy:** zginana estakada w JJK 297–398 rusza się na dwójki z trzymaniami po 8–14 klatek, łuska pocisku w FLCL 263–273 koziołkuje powoli.
- **Gruz i odkształcenie:** OP1072 91–228, prawie 6 s ziemi płynącej jak guma wokół pięści, bez jednej karty.
- **Płaskie chmury pyłu i wybuchy w dwóch tonach:** JJK, FLCL 48–79.
- **Reakcja ciała:** MHA 526–601 (Bakugo wyrzucony, turla się, ląduje, siada, trzymanie 18 klatek).
- **Zasięg skutku pokazany przerywnikiem:** MHA 509–520 (wybuch widziany przez okno budynku, szyba pęka).
- **Skala przez odległość:** OP1072 768–795 (cios trafia daleko, widać kopułę nad wzgórzem).
- **Szarpnięcie kamery:** MHA 548–562.
- **Linie zamiast kart:** JJK 399–410 (promieniste smugi pyłu wokół trafionego).

### 7. Rzemiosło

- Trafienie i smugi rysowane co klatkę („na jedynki”), trzymania i aktorstwo „na dwójki/trójki”.
- Stroboskop (biel, czerń, kolor na zmianę) tylko w kulminacji wymiany ciosów (MHA 291–303).
- Wybuchy jako płaskie kształty w dwóch tonach, rosnące i zjadane przez ciemne dziury (FLCL 48–79).
- Karta „sama kreska” (białe tło, czarny szkic linii) przy najmocniejszym kontakcie (OP1033).

## Klatka po klatce: skrót każdego ujęcia

**One Piece 1015 (188360).** 0–88 oczy trzymane 3,7 s. 89–93 oczy się rozszerzają. **94–101** te same oczy: szarości, potem czerwień (przebudzenie). 110–124 czerwone smugi szarży. 138 kontakt, **139** biel, **140–143** odwrócone czarne kule i białe pioruny, 144–146 przejście, 147–172 czerwona gwiazda starcia trzymana. 173–198 reakcja Kaido. 236–273 cofnięcie ręki. 291–391 lot pięści w smugach i ogniu (bez kart). 412–431 twarz Kaido szarzeje i zostaje szara. 432–448 krzyk Luffy'ego. **451** biel, **452–454** kreska i odwrócenie, 455–464 pięść w twarzy w kolorze, 467–507 fala po ziemi i słup ognia. **527–529** progowanie gruzu (drugie uderzenie). 676–743 postać bieleje i rozpada się jak szkło przez 30 klatek. 747–1290 cisza: sylwetki, reakcje, lądowanie.

**One Piece 1033 (204501).** 17–26 smuga i pierścienie fali. 134–191 krzyk. 192–206 ręka twardnieje. **207–208** biel (cios rusza). 214–237 pięść stoi przed księżycem 17 klatek. **238–241** sama kreska (kontakt). 242–260 czerwono-żółty wybuch. 261–301 Kaido jako czarna sylwetka. **438** jedna gwiazda na czerni (pierwszy styk starcia). 439–473 fioletowe pioruny między nimi (przepychanie). **474–484** biel, czarno-biały krzyż, 6 klatek kreski, fioletowy błysk. 485–496 wszystko w nowym, fioletowym kolorze.

**One Piece 1048 (216609).** 0–111 pysk smoka na dwójki. 203 scena przechodzi w fiolet. 213, 234, 239–240 białe błyski piorunów (napięcie). 263–312 Yamato w dwóch tonach przez całą szarżę. 336–436 Kaido jako czarna sylwetka z zębami i świecącymi oczami. **580–583** cztery pojedyncze karty w różnych kolorach (pierwszy styk). 584–603 biała gwiazda starcia trzymana z piorunami. **646** czerń, **647–666** czarne pioruny haki na żółtej kuli, 667–702 czerwono-czarne pęknięcia w kolorze. 731–756 kula światła maleje (ściskanie). **757** czerń, **758** kreska, **759–785** kulminacja: twarz Yamato co klatkę w innej palecie, rozpad w płomienie, czarne cięcie. 786–803 cichy skutek.

**One Piece 1072, Gear 5 (234966).** 0–90 spokojne przygotowanie. 91–228 pięść w ziemi płynącej jak guma (bez kart). 353–542 aktorstwo, śmiech. 547–612 cykl palet w ogniu Kaido. 733–748 żar w piersi rośnie. **755** jedna klatka: czarne pole, rozbłysk, biała sylwetka; **756–757** dwie odwrócone. 758 nowy, niebieski kolor. 768–795 cios trafia daleko, kopuła nad wzgórzem.

**My Hero Academia S3 #23 (208545).** 0–130 trzymania po 20–34 klatki. 134–136 wybuch startu i biała klatka. **162** czerń przed włączeniem mocy, **175** biel, **178** czerń. 181–202 obaj pędzą na siebie. **203–206** biel z liniami, czarne krawędzie, wir (kontakt), 207–215 turkusowy rozbłysk z sylwetkami. **291–303** stroboskop wymiany ciosów. 349–364 czarna pustka przy ładowaniu, **365** czerń, **366–368** biel (start). 449–486 żar w dłoni rośnie, **487–490** biały wybuch. 509–520 przerywnik: wybuch za oknem, szyba pęka. **525** czerń. 526–601 Bakugo wyrzucony, ląduje, siada.

**Jujutsu Kaisen S2 #17 (252560).** Prawie wszystko na dwójki z długimi trzymaniami, płaski pył. 242 jedna klatka linii przy kopnięciu. 297–398 zginana estakada, trzymania do 14 klatek. 399–410 promieniste smugi wokół trafionego. **483–488** jedyna seria: promienisty wybuch, odwrócona biel z plamami, szarość. 489–542 czerwony wybuch, ostatni rysunek trzymany 45 klatek.

**FLCL #05 (293698).** 42–79 płaski wybuch w dwóch tonach. 139–140 żółte kreski (drobne trafienie). **141** czarna klatka z białą sylwetką (mocne trafienie), 142 szara. 340–371 seria strzałów: co 7 klatek jedna klatka z postacią w błysku wystrzału.

## Co to znaczy dla finishera „deszcz mieczy” (ocena v3)

| W v3 | Co mówią zasady | Zmiana na v4 |
|---|---|---|
| Serie kart na prawie każdym z 12 trafień w 9,9–12,3 s (co druga klatka to karta) | deszcz mieczy to seria drobnych trafień, jak strzały w FLCL | na wbicia: iskry 1–2 kl. albo jedna klatka podświetlona, w stałym rytmie; seria 3–6 kl. tylko na najmocniejszym trafieniu |
| Karty z losowymi wyglądami (pustka, szkic, negatyw) | karta pokazuje tę samą akcję | sylwetka miecza i manekina w chwili wbicia, wybuch promienisty z punktu trafienia, linie wzdłuż spadania |
| Szkic kopuły 12,3 s, plansza 14,9 s, sepia 15,3 i 16,2 s | długie wyglądy muszą mieć powód | zejście kolosa przez burzę jako sylwetka grozy (jak Kaido w OP1048), pioruny jako błyski napięcia, sepię usunąć albo dać jej powód |
| Wbicie kolosa: 5 kart, potem kolor jak przed | kulminacja: najdłuższa seria i zmiana świata | ściskanie (błysk na czubku maleje) → zatrzymanie czubka nad ziemią 10–17 kl. → jedna czarna → 15–25 kl. kulminacji z kreski kolosa i manekina → kolor w nowej, złotej tonacji |
| Skutek wbicia krótki | skutek trzymany, szeroko, z reakcjami | fala po placu, domy drżą, przerywnik z pękającą szybą w oknie, manekin wylatuje, turla się i ląduje, długie trzymanie na polu mieczy |
| Ciężar tylko z kopnięć kamery | ciężar z ruchu | wolny, ciężki zjazd kolosa na dwójki, trzymania, gruz, manekin reaguje na każde bliskie wbicie |
| T→Y (2,93 s) i szyba (9,1 s) | to wyzwolenia mocy, karty pasują | zostawić, ale zrobić z tego samego kadru (te same sylwetki), krótko |

Plan v4 trzeba dopasować do nowej długości, której Agor jeszcze nie ustalił (karta finishera, „Do zrobienia” punkt 2).

## Powiązane

- [[Finisher - deszcz mieczy - analiza referencji]]: uwagi Agora do v3.
- [[Referencje VFX Roblox - 3 TikToki (2026-12-01)]]: serie kart w Roblox. Tam karty są częstsze, bo to pokazy efektów, nie walki.
- [[VFX w Blenderze - styl komiksowy (do opracowania)]]: biblioteka `comic_fx.py`, w której te zasady trzeba zrobić (np. karta z sylwetki w punkcie trafienia, „mrugnięcie” czernią, zmiana tonacji).
- [[Referencje anime - analiza 5 TikTokow]].
