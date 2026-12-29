# Estyma – odczyt dla Home Assistant (0.1.2, pilot)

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

## Aktualizacja 0.1.2

- Automatyczne odnowienie sesji po błędach odczytu, bez ręcznego przeładowywania.
- Niepowodzenia przejściowe: ponowienia co 2, 4, 8, 16 i do 30 minut (lub później, zgodnie z Retry-After serwera); po sukcesie powrót do 120 s. Jawne HTTP 401 podczas logowania wymaga ponownego uwierzytelnienia.
- Dziennik rozróżnia status HTTP, nieprawidłowy format danych, przeterminowaną próbkę i błędy transportu; nie zapisuje haseł ani surowych danych.
- Przywrócono potwierdzony na instalacji testowej przelicznik pelletu: liczniki portalu dzielone przez 10, bez zmieniania pozostałych pomiarów. Na innych sterownikach należy sprawdzić jednostkę z panelem.
- Nazwy, unikalne identyfikatory i konfiguracja istniejących encji pozostają bez zmian.

Zaktualizuj istniejącą integrację z Marketplace/HACS, zrestartuj HA i nie usuwaj konfiguracji urządzenia. Przy instalacji ręcznej zrób kopię konfiguracji i podmień tylko katalog integracji. Dane historyczne HA pozostają w Recorder; stare zawyżone próbki nie są automatycznie przeliczane.

## Parametry

Odczyt co 120 s: temperatura kotła, powrotu, zadana, spalin i zewnętrzna, moc palnika (procent, nie kW), stan palnika i pompy, temperatura bufora góra/dół ze sterownika kotła (jeżeli dostępne), liczniki pelletu (szacunki sterownika, nie fizyczny pomiar), stan zasobnika i liczba alarmów. Nieobecny/nierozpoznany parametr jest niedostępny, również gdy ostatnia telemetria liczy 5 minut lub więcej. Nie doliczać tych wartości do licznika prądu. Sposób historycznego rozliczenia pelletu wymaga potwierdzenia wartości liczników z portalem.

## Status testów i ograniczenia

Testy offline obejmują wygaśnięcie sesji, błędy HTTP, timeout, błędny JSON, ograniczenie liczby prób logowania, powrót odczytów, przelicznik pelletu i stare próbki. Aktualizacja wymaga próby na działającej instalacji HA; testy z symulowanymi odpowiedziami nie zastępują testu serwera. To jest pilot, nie gotowa certyfikowana integracja. Nie używać jako zabezpieczenia kotłowni. Nie zmieniać nastaw ani zezwalać na sterowanie. W przypadku innego formatu telemetrii integracja celowo nie pokaże niepewnej wartości.

## Odinstalowanie

Ustawienia → Urządzenia i usługi → Estyma → Usuń. Następnie usuń tylko katalog `custom_components/estyma` i zrestartuj HA. Nie usuwaj pozostałych integracji.

Źródła interfejsu: [Tabisch/EstymaApi](https://github.com/Tabisch/EstymaApi) (MIT, znane publicznie opisane ścieżki formularza logowania i odczytu), [Tabisch/Estyma_ha_integration](https://github.com/Tabisch/Estyma_ha_integration). Ten pakiet jest nową, odrębną implementacją tylko do odczytu, bez zależności od EstymaApiWrapper. [Oficjalna dokumentacja HA o niestandardowych integracjach](https://contributors.home-assistant.io/marketplace/guides/integrations/).
