# Estyma – odczyt dla Home Assistant (0.1.0, pilot)

Nieoficjalna integracja dla kotła z kontem obserwatora na **https://net.estyma.pl**. Nie jest oficjalnym komponentem producenta. Nie zawiera sterowania, przełączników, usług zapisu, połączeń po CAN ani zmian nastaw. Dane logowania wpisujesz dopiero w ustawieniach Home Assistant. Kod nie wyłącza weryfikacji certyfikatów TLS i nie przesyła danych do żadnej innej domeny. Nie publikuj kopii konfiguracji HA zawierającej hasło.

## Instalacja z Marketplace (zalecana)

1. W Home Assistant otwórz Marketplace (lub HACS w starszej wersji). Wybierz menu z trzema kropkami → Dodaj niestandardowe repozytorium.
2. Podaj `https://github.com/cwtai402/estyma-ha-readonly` i wybierz kategorię Integracja.
3. Zainstaluj Estyma (tylko odczyt), zrestartuj HA i dodaj integrację w Ustawienia → Urządzenia i usługi. Użyj konta obserwatora.

## Instalacja ręczna (HA OS)

1. W HA utwórz kopię zapasową konfiguracji (Ustawienia → System → Kopie zapasowe).
2. Pobierz ZIP oraz rozpakuj. W katalogu konfiguracji HA, obok `configuration.yaml`, skopiuj katalog `custom_components/estyma` do `custom_components/estyma`. Jeżeli katalog `custom_components` już istnieje, **nie zastępuj go**. Skopiuj tylko podkatalog `estyma`. Możesz użyć Samba Share, Studio Code Server albo innej metody dostępu do plików HA. Na komputerze przez Sambę będzie to zwykle udział `config`.
3. W HA przejdź do Narzędzia deweloperskie → YAML → Sprawdź konfigurację. Jeżeli jest błąd, nie restartuj. W razie braku błędów uruchom ponownie HA (nie kocioł).
4. Ustawienia → Urządzenia i usługi → Dodaj integrację → **Estyma (tylko odczyt)**. Wpisz login i hasło do konta obserwatora portalu net.estyma.pl (nie główne hasło administratora). W przypadku wielu urządzeń wybierz kocioł. Nie zmieniaj uprawnień kotła.
5. Porównaj stan i przynajmniej trzy temperatury z aktualnym panelem net.estyma.pl, oraz licznik pelletu i dzisiejsze zużycie. Jeśli nie zgadzają się lub sensory nie działają, odinstaluj integrację i skontaktuj się ze mną, nie podłączaj żadnej automatyki do tych sensorów.

## Parametry

Odczyt co 120 s: temperatura kotła, powrotu, zadana, spalin i zewnętrzna, moc palnika (procent, nie kW), stan palnika i pompy, temperatura bufora góra/dół ze sterownika kotła (jeżeli dostępne), liczniki pelletu (szacunki sterownika, nie fizyczny pomiar), stan zasobnika i liczba alarmów. Nieobecny/nierozpoznany parametr jest niedostępny, również gdy ostatnia telemetria liczy 5 minut lub więcej. Nie doliczać tych wartości do licznika prądu. Sposób historycznego rozliczenia pelletu wymaga potwierdzenia wartości liczników z portalem.

## Status testów i ograniczenia

Testowano składnię Python oraz 7 lokalnych testów jednostkowych klienta z symulowanymi odpowiedziami: login, odczyt, uprawnienia, wygaśnięcie sesji, błędne wartości i stare próbki. Rzeczywiste logowanie kotła, działanie integracji na konkretnej wersji HA OS i zgodność formatu danych tego konta nie były jeszcze przetestowane. To jest pilot, nie gotowa certyfikowana integracja. Nie używać jako zabezpieczenia kotłowni. Nie zmieniać nastaw ani zezwalać na sterowanie. W przypadku innego formatu telemetrii integracja celowo nie pokaże niepewnej wartości.

## Odinstalowanie

Ustawienia → Urządzenia i usługi → Estyma → Usuń. Następnie usuń tylko katalog `custom_components/estyma` i zrestartuj HA. Nie usuwaj pozostałych integracji.

Źródła interfejsu: [Tabisch/EstymaApi](https://github.com/Tabisch/EstymaApi) (MIT, znane publicznie opisane ścieżki formularza logowania i odczytu), [Tabisch/Estyma_ha_integration](https://github.com/Tabisch/Estyma_ha_integration). Ten pakiet jest nową, odrębną implementacją tylko do odczytu, bez zależności od EstymaApiWrapper. [Oficjalna dokumentacja HA o niestandardowych integracjach](https://contributors.home-assistant.io/marketplace/guides/integrations/).
