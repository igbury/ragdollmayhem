---
title: "VFX w Blenderze - styl komiksowy (do opracowania)"
type: plan
project: Ragdoll Mayhem
created: 2026-12-01
status: do zrobienia, nic jeszcze nie sprawdzone
tags:
  - vfx
  - blender
  - komiks
  - do-zrobienia
---

# VFX w Blenderze w stylu komiksowym: do opracowania

> [!todo] Zadanie od Agora (2026-12-01)
> Trzeba poświęcić dużo czasu, żeby opracować, jak tworzyć VFX w Blenderze w pasującym stylu (tym razem **komiksowym**, styl Ragdoll Mayhem), i ogólnie jak sprawić, żeby Claude był w stanie takie rzeczy w Blenderze tworzyć. Agor zlecił to po obejrzeniu podglądu v2 finishera [[Finisher - deszcz mieczy - analiza referencji]].

## Skąd to zadanie

W podglądzie v2 z Blendera był sam ruch i kamera. Wszystkie efekty (impact frame'y, rozbita szyba, sepia, kurz, iskry, smugi) odłożyliśmy do gry, więc film wyglądał płasko i „nic się nie działo”. Żeby podgląd był epicki i dało się go ocenić, efekty muszą powstawać już w Blenderze, w tym samym komiksowym stylu co gra.

## Co trzeba opracować

1. **Wygląd bazowy:** toon shading (cień na 2–3 progi), czarne kontury (odwrócona powłoka działa, sprawdzić też Line Art lub Freestyle), paleta kolor + czerń.
2. **Biblioteka efektów jako kod:** skrypt Pythona z gotowymi efektami (fala-pierścień, iskry, kurz, gruz, smugi prędkości, błysk, rozbłysk trafienia, ślad cięcia, dym komiksowy), każdy z parametrami czasu, skali i koloru. Podglądy finisherów korzystają z niej, zamiast budować efekty od zera.
3. **Impact frame'y i przejścia w Blenderze:** czarno-białe sylwetki z odwracaniem, białe i sepiowe klatki, szkic konturowy, rozbita szyba. Do sprawdzenia: compositor, osobne warstwy renderu, materiały przełączane kluczami.
4. **Ruch kamery dający ciężar:** wstrząsy, szarpnięcia zoomu, zatrzymanie akcji na kilka klatek (hit-stop), przerzuty kamery. Gotowe funkcje do wywołania na znaczniku trafienia.
5. **Scena-galeria do testów:** każdy efekt osobno na tle, renderowany przez `look` i porównywany z referencjami (zasady z [[VFX - jak robic efekty zeby pasowaly]]).
6. **Przejście do Roblox:** przy każdym efekcie zapisać, jak zrobi go gra (części, ViewportFrame, Beam, ParticleEmitter, tekstury), żeby podgląd nie obiecywał rzeczy, których Roblox nie pokaże.
7. **Utrwalenie wiedzy:** zasady i przepisy w tym vaulcie, a powtarzalny sposób pracy jako skill w `.claude/skills/`, żeby każda następna sesja umiała to od razu.

## Pomysły do sprawdzenia (niezweryfikowane)

- Toon: `Shader to RGB` → `ColorRamp` (Constant) w EEVEE.
- Kontury: modyfikator Line Art albo Grease Pencil (Blender 5.x) do kresek, smug i linii prędkości rysowanych kodem.
- Efekty jako płaskie siatki z teksturą lub maską i kluczami kształtu (anime-style mesh VFX), animowane progiem przezroczystości.
- Iskry, gruz i pierścienie przez Geometry Nodes albo instancje kluczowane z Pythona (tak jak teraz w `sword_rain.py`).
- Rastrowanie komiksowe (halftone) w shaderze albo w compositorze.

## Powiązane

- [[Finisher - deszcz mieczy - analiza referencji]]: pierwszy klient tej biblioteki.
- [[VFX - jak robic efekty zeby pasowaly]], [[Referencje anime - analiza 5 TikTokow]].
- `assets/finisher/sword_rain.py`: obecny sposób budowania sceny i efektów kodem.
