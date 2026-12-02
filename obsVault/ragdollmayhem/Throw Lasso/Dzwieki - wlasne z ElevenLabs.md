---
title: "Dzwieki - wlasne z ElevenLabs"
aliases:
  - Dźwięki Throw Lasso
  - Sound effects
type: process
project: Throw Lasso
created: 2026-11-13
tags:
  - dzwieki
  - proces
  - throw-lasso
---

# Dźwięki: własne z ElevenLabs

> [!summary] Zasada
> Każda nowa funkcja, animacja i efekt dostaje własny dźwięk z ElevenLabs Sound Effects. Dźwięki z Grow an Egg zostają tylko w UI (kliknięcia, „pop” okien). Długie albo wyjątkowe momenty (dalekie rzuty, rzadkie złapania) dostają osobne dźwięki, a wszystko, co trwa, dostaje pętlę.

## Klimat

- **Rzut i krowa:** western, lina, skóra, kurz.
- **Reszta:** miękko i kreskówkowo, nic ostrego.
- Krótkie, bez ciszy na początku. Ważne momenty (PERFECT, pokazanie peta, jackpot) mają mieć „kopa”, ale bez przesady.

## Proces

1. **Claude** dopisuje prompt do `docs/SOUND_PROMPTS.md`: nazwa, kiedy gra, długość, czy pętla.
2. **Agor** generuje na elevenlabs.io → Sound Effects: ustawia długość zamiast „Auto” (Auto daje ~3 s), przy pętli włącza przełącznik ∞, pobiera najlepszą wersję jako **MP3 44.1 kHz** i wrzuca do `assets/sounds/sound effects/eleven`.
3. **Agor** w Studio: Asset Manager → Import (Bulk Import), potem zaznacza dźwięki → prawy przycisk → **Insert Selection → Insert at Camera**.
4. **Claude** odczytuje ID z wstawionych `Sound`, wpisuje je do `LassoSounds.NEW_SOUNDS`, ustawia głośność z pomiaru pliku (`ffmpeg -af volumedetect`, średnia), pomija ciszę na początku (`skip`), usuwa wstawione `Sound` z Workspace i sprawdza w Studio `IsLoaded` i `TimeLength`.
5. Nowe dźwięki przechodzą moderację Roblox (od kilku do kilkunastu minut); do tego czasu nie grają.

## Technicznie

- `LassoSounds` rejestruje dźwięki w `SoundFX.Sounds` po nazwie i od razu wczytuje je w tle, żeby za pierwszym razem nie grały z opóźnieniem.
- `ids` = losowa wersja (np. dwa zamachy lassem), `skip` = sekundy ciszy do pominięcia dla danego ID, `looped` = pętla zwracana do kodu, który sam ją wycisza i usuwa.
- Narastanie: przed rzutem trzy coraz szybsze i głośniejsze zamachy, w locie pętla `LassoFlightLoop`, która narasta i cichnie przed lądowaniem.
- Grow an Egg dla porównania: dźwięki z banku `SfxIds` grupy, bez narastania i bez pętli lotu.

## Powiązane

- [[Throw Lasso - zasady]]
- `docs/SOUND_PROMPTS.md` w repo: wszystkie prompty
